# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Choose which items fit a limited capacity, exactly, with must-dos and dependencies."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

from fractions import Fraction
import itertools
import math

from comparelib.reading import (InputError, is_number, one_line, parse_unit, read_value, reject_unknown, section, show,
                                unit_text)

MAX_ITEMS = 40
MAX_NODES = 200_000
MAX_ORDERED = 12
MAX_SHARED = 6


# ---------- reading ----------

def read_capacity(data):
    found = {}
    for name, raw in section(data, "capacity").items():
        spec = raw if isinstance(raw, dict) else {"have": raw}
        reject_unknown(spec, {"have", "unit", "keep_back"}, f"capacity.{name}")
        have, back = spec.get("have"), spec.get("keep_back") or Fraction(0)
        if not is_number(have) or have < 0:
            raise InputError(f"capacity.{name}: have is a number, 0 or more")
        if not is_number(back) or not 0 <= back < 1:
            raise InputError(f"capacity.{name}: keep_back is a share, such as 0.2")
        unit = unit_text(parse_unit(spec["unit"], name)) if spec.get("unit") else ""
        found[name] = {"have": have * (1 - back), "all": have, "unit": unit}
    return found


def read_item(name, raw, capacity):
    where = f"items.{name}"
    if not isinstance(raw, dict):
        raise InputError(f"{where}: expected an object")
    raw = {key: value for key, value in raw.items() if not key.startswith("_")}  # notes that start.py leaves for the reader
    reject_unknown(raw, set(capacity) | {"value", "must", "needs", "not_with", "delay_cost"}, where)
    if "value" not in raw:
        raise InputError(f"{where}: missing 'value'. Write null when nobody knows it")
    item = {"value": read_value(raw["value"], f"{where}.value", False), "use": {}}
    for resource in capacity:
        if resource not in raw:
            raise InputError(f"{where}: missing '{resource}'. Write 0 when it uses none")
        use = read_value(raw[resource], f"{where}.{resource}", False)
        if use.base is None or use.base < 0:
            raise InputError(f"{where}.{resource}: give an estimate of 0 or more, with low and high when unsure")
        item["use"][resource] = use
    if item["value"].base is not None and item["value"].base < 0:
        raise InputError(f"{where}.value: 0 or more. Drop an item that does harm")
    if not isinstance(raw.get("must", False), bool):
        raise InputError(f"{where}.must: true or false")
    item["must"] = raw.get("must", False)
    for field in ("needs", "not_with"):
        given = raw.get(field) or []
        given = [given] if isinstance(given, str) else given
        if not isinstance(given, list) or not all(isinstance(other, str) for other in given):
            raise InputError(f"{where}.{field}: a list of item names")
        item[field] = [one_line(other) for other in given]
    delay = raw.get("delay_cost")
    if delay is not None and (not is_number(delay) or delay < 0):
        raise InputError(f"{where}.delay_cost: what one {next(iter(capacity))} of waiting costs, 0 or more")
    item["delay"] = delay
    return item


def read_items(data, capacity):
    items = {}
    for raw_name, raw in section(data, "items").items():
        name = one_line(raw_name)
        if not name or name in items:
            raise InputError(f"items: '{name}' is empty or used twice")
        items[name] = read_item(name, raw, capacity)
    if len(items) > MAX_ITEMS:
        raise InputError(f"At most {MAX_ITEMS} items. Group the small ones")
    for name, item in items.items():
        for field in ("needs", "not_with"):
            for other in item[field]:
                if other not in items or other == name:
                    raise InputError(f"items.{name}.{field}: '{other}' is not another item in this file")
    return items


def read_shared(data, items, capacity):
    """Savings that count only when some items are done together, such as one scaffold for two jobs."""
    raw = data.get("shared") or []
    if not isinstance(raw, list) or len(raw) > MAX_SHARED:
        raise InputError(f"shared: a list of at most {MAX_SHARED}, such as [{{\"items\": [\"Roof\", \"Windows\"], \"saves\": {{\"days\": 5}}}}]")
    found = []
    for index, rule in enumerate(raw, start=1):
        if not isinstance(rule, dict) or not isinstance(rule.get("items"), list) or not isinstance(rule.get("saves"), dict):
            raise InputError(f"shared[{index}]: give items, and what doing them together saves")
        together, saves = [one_line(str(name)) for name in rule["items"]], rule["saves"]
        if len(set(together)) < 2 or not set(together) <= set(items):
            raise InputError(f"shared[{index}].items: name two or more items of this file")
        if not saves or not set(saves) <= set(capacity) or not all(is_number(v) and v > 0 for v in saves.values()):
            raise InputError(f"shared[{index}].saves: an amount above 0 for {', '.join(capacity)}")
        found.append((frozenset(together), saves))
    return found


def in_order(items):
    """Items with their needs first. Raises when needs go round in a circle."""
    done, path = [], []

    def visit(name):
        if name in done:
            return
        if name in path:
            raise InputError(f"items: {' needs '.join(path[path.index(name):] + [name])}. Break this circle")
        path.append(name)
        for other in items[name]["needs"]:
            visit(other)
        path.pop()
        done.append(name)

    for name in items:
        visit(name)
    return done


def closure(items, names):
    """The items plus everything they need."""
    found, queue = set(), list(names)
    while queue:
        name = queue.pop()
        if name not in found:
            found.add(name)
            queue += items[name]["needs"]
    return found


# ---------- choosing ----------

class Plan:
    """Exact search for the best set of items inside every capacity."""

    def __init__(self, items, capacity, shared=()):
        self.items, self.capacity, self.shared = items, capacity, shared
        self.resources = list(capacity)
        self.order = in_order(items)
        rank = {name: self.density(name) for name in items}
        # dependencies first, and the best value for its size first inside that
        placed, left = [], list(self.order)
        while left:
            ready = [n for n in left if set(items[n]["needs"]) <= set(placed)]
            best = max(ready, key=lambda n: rank[n])
            placed.append(best)
            left.remove(best)
        self.order = placed
        self.exact = self.proven = True

    def density(self, name):
        shares = [self.items[name]["use"][r].base / self.capacity[r]["have"] if self.capacity[r]["have"] else
                  (Fraction(0) if self.items[name]["use"][r].base == 0 else Fraction(10 ** 9)) for r in self.resources]
        return (self.items[name]["value"].base or Fraction(0)) / (max(shares) or Fraction(1, 10 ** 9))

    def used(self, names, end="base"):
        saved = {r: sum((saves.get(r, 0) for together, saves in self.shared if together <= set(names)), Fraction(0)) for r in self.resources}
        return {r: sum((self.number(self.items[n]["use"][r], end) for n in names), Fraction(0)) - saved[r] for r in self.resources}

    @staticmethod
    def number(value, end):
        return value.base if end == "base" or value.low is None else getattr(value, end)

    def total(self, names, skip=None):
        return sum((self.items[n]["value"].base or Fraction(0) for n in names if n != skip), Fraction(0))

    def fits(self, names, have=None):
        used = self.used(names)
        return all(used[r] <= (have or {}).get(r, self.capacity[r]["have"]) for r in self.resources)

    def best(self, force=(), ban=(), free=None, have=None):
        """Return the best set as a frozenset, or None. `free` is an item whose own value is not counted."""
        found = None
        for count in range(len(self.shared) + 1):
            for rules in itertools.combinations(self.shared, count):  # a saving counts only when all its items are in
                room = {r: (have or {}).get(r, self.capacity[r]["have"]) + sum((s.get(r, 0) for _, s in rules), Fraction(0)) for r in self.resources}
                chosen = self.search([*force, *(n for together, _ in rules for n in together)], ban, free, room)
                if chosen is not None and (found is None or self.total(chosen, free) > self.total(found, free)):
                    found = chosen
        return found

    def search(self, force=(), ban=(), free=None, have=None):
        items, order = self.items, self.order
        room = {r: (have or {}).get(r, self.capacity[r]["have"]) for r in self.resources}
        musts = closure(items, [n for n in items if items[n]["must"]] + list(force))
        if musts & set(ban) or any(other in musts for n in musts for other in items[n]["not_with"]):
            return None
        scale = math.lcm(*(v.denominator for n in items for v in [items[n]["value"].base or Fraction(0)]))
        worth = {n: 0 if n == free else int((items[n]["value"].base or 0) * scale) for n in order}
        sizes, limits = {}, {}
        for r in self.resources:
            unit = math.lcm(room[r].denominator, *(items[n]["use"][r].base.denominator for n in items))
            sizes[r] = {n: int(items[n]["use"][r].base * unit) for n in order}
            limits[r] = int(room[r] * unit)
        sorted_by = {r: sorted((n for n in order if worth[n]), reverse=True,
                               key=lambda n, r=r: Fraction(worth[n], sizes[r][n]) if sizes[r][n] else math.inf)
                     for r in self.resources}
        place = {n: i for i, n in enumerate(order)}
        found = {"score": -1, "set": None, "nodes": 0}

        def bound(index, left):
            tops = []
            for r in self.resources:
                space, score = left[r], 0
                for n in sorted_by[r]:
                    if place[n] < index or n in ban:
                        continue
                    if sizes[r][n] <= space:
                        space -= sizes[r][n]
                        score += worth[n]
                    else:
                        score += worth[n] * space / sizes[r][n]
                        break
                tops.append(score)
            return min(tops)

        def walk(index, chosen, left, score):
            found["nodes"] += 1
            if found["nodes"] > MAX_NODES:
                self.exact = False
                return
            if index == len(order):
                if score > found["score"]:
                    found.update(score=score, set=frozenset(chosen))
                return
            if score + bound(index, left) <= found["score"]:
                return
            name = order[index]
            can = (name not in ban and set(items[name]["needs"]) <= chosen
                   and all(sizes[r][name] <= left[r] for r in self.resources)
                   and not any(o in chosen for o in items[name]["not_with"])
                   and not any(name in items[o]["not_with"] for o in chosen))
            if can and (worth[name] or name in musts or self.is_needed(name)):
                walk(index + 1, chosen | {name}, {r: left[r] - sizes[r][name] for r in self.resources},
                     score + worth[name])
            if name not in musts:
                walk(index + 1, chosen, left, score)

        walk(0, frozenset(), limits, 0)
        return self.trimmed(found["set"], musts) if found["set"] is not None else None

    def is_needed(self, name):
        return any(name in item["needs"] for item in self.items.values())

    def trimmed(self, chosen, musts):
        """Drop items worth nothing that nothing chosen needs."""
        while True:
            idle = [n for n in chosen if n not in musts and not self.items[n]["value"].base
                    and not any(n in self.items[o]["needs"] for o in chosen)]
            if not idle:
                return chosen
            chosen = chosen - set(idle)


# ---------- reading the plan ----------

def greedy(plan, key):
    """What people do by hand: take items one by one from a sorted list while they fit."""
    chosen = closure(plan.items, [n for n in plan.items if plan.items[n]["must"]])
    for name in sorted(plan.items, key=key, reverse=True):
        wider = chosen | closure(plan.items, [name])
        if plan.fits(wider) and not any(o in wider for n in wider for o in plan.items[n]["not_with"]):
            chosen = wider
    return chosen


def entry_values(plan, chosen):
    """The value at which each item would enter or leave the plan."""
    found = {}
    best = plan.total(chosen)
    for name, item in plan.items.items():
        if name in chosen:
            if item["must"] or any(name in closure(plan.items, [o]) for o in chosen
                                   if o != name and plan.items[o]["must"]):
                continue
            other = plan.best(ban=[name])
            others = plan.total(other) if other is not None else Fraction(0)
            found[name] = max(others - plan.total(chosen, skip=name), Fraction(0))
        else:
            forced = plan.best(force=[name], free=name)
            found[name] = None if forced is None else best - plan.total(forced, skip=name)
    return found


def next_capacity(plan, chosen):
    """The smallest extra capacity, item by item, that makes a better plan."""
    found = []
    used, best = plan.used(chosen), plan.total(chosen)
    for r in plan.resources:
        slack = plan.capacity[r]["have"] - used[r]
        gaps = set()
        for name in plan.items:
            extra = plan.used(closure(plan.items, [name]) - set(chosen))[r] - slack
            if name not in chosen and extra > 0:
                gaps.add(extra)
        for gap in sorted(gaps):
            better = plan.best(have={r: plan.capacity[r]["have"] + gap})
            if better is not None and plan.total(better) > best:
                found.append({"resource": r, "extra": gap, "gain": plan.total(better) - best,
                              "adds": sorted(set(better) - set(chosen))})
                break
    return found


def delay_total(items, order, resource):
    clock = total = Fraction(0)
    for name in order:
        clock += items[name]["use"][resource].base
        total += (items[name]["delay"] or 0) * clock
    return total


def best_order(items, chosen, resource):
    """Exact order with the lowest total cost of waiting, for one team working on one item at a time."""
    names = [n for n in items if n in chosen]
    if len(names) > MAX_ORDERED:
        return None
    index = {n: i for i, n in enumerate(names)}
    states = {0: (Fraction(0), Fraction(0), ())}
    for _ in names:
        following = {}
        for mask, (clock, cost, path) in states.items():
            for name in names:
                bit = 1 << index[name]
                if mask & bit or any(o in index and not mask & (1 << index[o]) for o in items[name]["needs"]):
                    continue
                end = clock + items[name]["use"][resource].base
                total = cost + (items[name]["delay"] or 0) * end
                if mask | bit not in following or total < following[mask | bit][1]:
                    following[mask | bit] = (end, total, path + (name,))
        states = following
    return list(next(iter(states.values()))[2])


def working_order(plan, chosen):
    """Needs first, then must-dos, then the best value for the size."""
    left, placed = [n for n in plan.items if n in chosen], []
    while left:
        ready = [n for n in left if not set(plan.items[n]["needs"]) & set(left)]
        name = max(ready, key=lambda n: (plan.items[n]["must"], plan.density(n)))
        placed.append(name)
        left.remove(name)
    return placed


def solve(data):
    reject_unknown(data, {"kind", "decision", "value", "capacity", "items", "shared", "labels", "brief"}, "The file")
    spec = data.get("value")
    if not isinstance(spec, dict) or not isinstance(spec.get("unit"), str) or not spec["unit"].strip():
        raise InputError('value: give its unit, such as {"unit": "hour saved a month"}. Points are fine if the user gave them')
    unit = one_line(spec["unit"])
    capacity = read_capacity(data)
    items = read_items(data, capacity)
    plan = Plan(items, capacity, read_shared(data, items, capacity))
    title = one_line(str(data.get("decision") or "")) or "Ranking"
    base = {"title": title, "details": [], "notes": [], "chart": None}
    musts = closure(items, [n for n in items if items[n]["must"]])
    chosen = plan.best()
    plan.proven = plan.exact  # later searches only move the turning values
    if chosen is None:
        used = plan.used(musts)
        clash = [f"{n} and {o}" for n in musts for o in items[n]["not_with"] if o in musts]
        over = [f"{show(used[r])} {capacity[r]['unit'] or r} needed, {show(capacity[r]['have'])} free"
                for r in capacity if used[r] > capacity[r]["have"]]
        why = "; ".join(over + [f"{pair} cannot go together" for pair in clash])
        return {**base, "facts": [f"The must-dos alone do not fit: {why}",
                                  "Someone has to drop a must-do, cut its size, or add capacity. Name who"],
                "open": ["the must-dos do not fit"], "json": {"chosen": [], "musts": sorted(musts)}}
    return describe(plan, chosen, unit, base)


def next_best(plan, chosen):
    """The best set that is not the chosen one."""
    sets = [plan.best(ban=[n]) for n in chosen if not plan.items[n]["must"]]
    sets += [plan.best(force=[n]) for n in plan.items if n not in chosen and plan.items[n]["value"].base]
    sets = [s for s in sets if s is not None and s != chosen]
    return max(sets, key=plan.total) if sets else None


def why_out(plan, chosen, order, left, unit):
    """What it would cost to take each item that is left out."""
    lines = []
    for name in left:
        if not plan.items[name]["value"].base:
            continue
        forced = plan.best(force=[name])
        extra = [o for o in closure(plan.items, [name]) if o != name and o not in chosen]
        shown = name + (f" (with {', '.join(extra)})" if extra else "")
        gone = [] if forced is None else [o for o in order if o not in forced]
        lines.append(f"{shown} is out: to fit it in, {', '.join(gone)} would have to go, for {show(plan.total(chosen) - plan.total(forced))} {unit} less"
                     if gone else f"{shown} is out: it cannot fit beside the must-dos")
    return lines


def assumed(plan):
    """What the search took for granted, so that nobody has to guess it."""
    items = plan.items
    musts = [n for n in items if items[n]["must"]]
    needs = [f"{n} needs {', '.join(items[n]['needs'])}" for n in items if items[n]["needs"]]
    shared = [f"{' and '.join(sorted(together))} together save {', '.join(f'{show(v)} {r}' for r, v in saves.items())}" for together, saves in plan.shared]
    return [f"must-dos: {', '.join(musts) or 'none'}", "; ".join(needs) or "no item needs another", "; ".join(shared) or "nothing is shared between items",
            "each item is done whole or not at all"]


def describe(plan, chosen, unit, base):
    items, capacity = plan.items, plan.capacity
    entry, first = entry_values(plan, chosen), plan.resources[0]
    order = working_order(plan, chosen)
    waiting = best_order(items, chosen, first) if any(items[n]["delay"] for n in chosen) else None
    order = waiting or order
    used, late = plan.used(chosen), plan.used(chosen, "high")
    total = plan.total(chosen)
    use_text = ", ".join(f"{show(used[r])} of {show(capacity[r]['have'])} {capacity[r]['unit'] or r}" for r in capacity)
    facts = [f"Do now, in this order: {', '.join(order)}. Together {show(total)} {unit}, using {use_text}"]
    left = [n for n in items if n not in chosen]
    if left:
        facts.append(f"Not now: {', '.join(left)}")
    second = next_best(plan, chosen)
    if second is not None:
        facts.append(f"The next best set: {', '.join(working_order(plan, second))}. It brings {show(plan.total(second))} {unit}, "
                     f"{show(total - plan.total(second))} less")
    facts += why_out(plan, chosen, order, left, unit)
    tight = min(capacity, key=lambda r: (capacity[r]["have"] - used[r]) / (capacity[r]["have"] or 1))
    facts.append(f"Tightest limit: {tight}, {show(capacity[tight]['have'] - used[tight])} left")
    facts += hand_facts(plan, chosen, unit)
    opened = value_reasons(items, chosen, entry, facts, unit)
    for r in capacity:
        if late[r] > capacity[r]["have"]:
            loose = [n for n in chosen if not items[n]["must"] and not any(n in items[o]["needs"] for o in chosen)]
            over = late[r] - capacity[r]["have"]
            enough = [n for n in loose if plan.number(items[n]["use"][r], "high") >= over]  # one of these is enough on its own
            drop = min(enough, key=lambda n: items[n]["value"].base) if enough else (min(loose, key=plan.density) if loose else None)
            facts.append(f"If every estimate runs to its high end, the plan needs {show(late[r])} and is "
                         f"{show(late[r] - capacity[r]['have'])} {capacity[r]['unit'] or r} over"
                         + (f". Drop first: {drop}" if drop else ". Only must-dos are left to cut"))
    for more in next_capacity(plan, chosen):
        facts.append(f"{show(more['extra'])} more {capacity[more['resource']]['unit'] or more['resource']} would add "
                     f"{show(more['gain'])} {unit}" + (f" (brings in {', '.join(more['adds'])})" if more["adds"] else ""))
    facts.append("The search assumed: " + "; ".join(assumed(plan)) + ". Change the file when that is not true")
    if waiting:
        given = [n for n in in_order(items) if n in chosen]
        saved = delay_total(items, given, first) - delay_total(items, waiting, first)
        facts.append(f"This order keeps the cost of waiting lowest, at {show(delay_total(items, waiting, first))}"
                     + (f", {show(saved)} less than the listed order" if saved > 0 else ""))
    if not plan.proven:
        opened.append("too many combinations to prove that this set is the best one")
    elif not plan.exact:
        base["notes"].append("The plan is proven best. Some values in 'Turns at value' are close, not exact.")
    details = item_table(plan, chosen, entry, order, unit)
    marks = [items[n]["value"].evidence for n in items]
    details += ["", f"Evidence for the values: {marks.count('observed')} observed, {marks.count('inferred')} inferred, "
                    f"{marks.count('')} not marked"]
    r = first
    chart = {"type": "stack", "have": capacity[r]["have"], "unit": capacity[r]["unit"] or r,
             "parts": [(n, items[n]["use"][r].base) for n in order]}
    return {**base, "facts": facts, "open": opened, "details": details, "chart": chart,
            "json": {"chosen": order, "left_out": left, "total_value": total, "used": used,
                     "value_needed": entry, "exact": plan.proven}}


def hand_facts(plan, chosen, unit):
    best = plan.total(chosen)
    by_value = plan.total(greedy(plan, lambda n: plan.items[n]["value"].base or Fraction(0)))
    if by_value < best:
        return [f"Taking the most valuable item first gives {show(by_value)} {unit}, "
                f"{show(best - by_value)} less than this plan"]
    return []


def value_reasons(items, chosen, entry, facts, unit):
    opened = []
    for name, point in entry.items():
        value = items[name]["value"]
        if value.base is None:
            if point is None:
                facts.append(f"{name} has no value yet, and it cannot fit anyway")
            else:
                facts.append(f"{name} has no value yet. It earns a place from {show(point)} {unit}")
                opened.append(f"{name} could still get in: value unknown")
        elif value.low is None or point is None:
            continue
        elif name in chosen and value.low < point:
            facts.append(f"{name} stays only while it is worth {show(point)} {unit} or more. Its range starts at {show(value.low)}")
            opened.append(f"{name} may not earn its place inside its own range")
        elif name not in chosen and value.high > point:
            facts.append(f"{name} would get in above {show(point)} {unit}. Its range goes up to {show(value.high)}")
            opened.append(f"{name} could earn a place inside its own range")
    return opened


def item_table(plan, chosen, entry, order, unit):
    items, heads = plan.items, [f"{r} ({plan.capacity[r]['unit']})" if plan.capacity[r]["unit"] else r
                                for r in plan.resources]
    rows = [["Item", f"value ({unit})"] + heads + ["Result", "Turns at value"], ["---"] * (len(heads) + 4)]
    for name in order + [n for n in items if n not in chosen]:
        item, point = items[name], entry.get(name)
        if name in chosen:
            state = "DO (must)" if item["must"] else "DO"
            turn = "" if name not in entry else (f"out below {show(point)}" if point else "stays at any value")
        else:
            state = "not now"
            if item["needs"] and not set(item["needs"]) <= set(chosen):
                state += f", needs {', '.join(n for n in item['needs'] if n not in chosen)}"
            turn = "cannot fit" if point is None else f"in above {show(point)}"
        cells = [name, show(item["value"].base)] + [show(item["use"][r].base) for r in plan.resources] + [state, turn]
        rows.append(cells)
    return ["| " + " | ".join(cell.replace("|", "/") for cell in row) + " |" for row in rows]
