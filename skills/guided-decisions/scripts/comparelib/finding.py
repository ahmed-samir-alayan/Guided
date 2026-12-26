# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Rank the options that pass and find where the pick changes."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

import ast
from fractions import Fraction
import itertools
import math

from comparelib.reading import (LIMIT, Key, UndefinedValue, degree, evaluate, is_number, key_name, names,
                                names_in, step_nodes)

MAX_RANGED = 10       # 2**10 low/high combinations
WHOLE_SCAN = 1500     # whole values checked one by one when a formula has steps
COARSE_SCAN = 300
MAX_RESULT = 10 ** 100


# ---------- comparing ----------

def key_for(model, option, name):
    return Key(None if name in model.shared else option, name)


def base_values(model):
    return {key: value.base for key, value in model.values.items()}


def measure_value(model, values, option, measure):
    node = model.formulas.get((option, measure))
    if node is None:
        return values[Key(option, measure)]
    try:
        value = evaluate(node, lambda name: values[key_for(model, option, name)])
        if value is not None and abs(value) > MAX_RESULT:
            raise UndefinedValue("the result is too large. Check the units and the formula")
    except UndefinedValue as exc:
        raise UndefinedValue(f"{option}, {measure}: {exc}") from exc
    return value


def limit_key(model, option, req):
    return Key(LIMIT, req.label) if req.limit is None else key_for(model, option, req.limit)


def requirement_state(model, values, option, req):
    value = measure_value(model, values, option, req.measure)
    if req.kind == "must":
        return "unknown" if value is None else ("pass" if value is req.limit else "fail")
    limit = values[limit_key(model, option, req)]
    if value is None or limit is None:
        return "unknown"
    return "pass" if (value >= limit if req.kind == "min" else value <= limit) else "fail"


def option_state(model, values, option, skip=None):
    states = {requirement_state(model, values, option, req) for req in model.requirements if req.label != skip}
    if "fail" in states:
        return "fail"
    unknown_goal = measure_value(model, values, option, model.goal) is None
    return "unknown" if "unknown" in states or unknown_goal else "pass"


def pick(model, values, skip=None):
    """Return the best passing option, several on a tie, or an empty tuple."""
    scores = {option: measure_value(model, values, option, model.goal) for option in model.options
              if option_state(model, values, option, skip) == "pass"}
    if not scores:
        return ()
    best = (min if model.want == "lowest" else max)(scores.values())
    return tuple(option for option, score in scores.items() if score == best)


def gain(model, values, better, worse):
    """How much better one option is than another on the goal, positive when better."""
    first = measure_value(model, values, better, model.goal)
    second = measure_value(model, values, worse, model.goal)
    if first is None or second is None:
        return None
    return second - first if model.want == "lowest" else first - second


# ---------- where the pick changes ----------

def domain(model, key, base):
    low, high = model.possible.get(key.name, (None, None)) if key.scope != LIMIT else (None, None)
    if low is None and (base is None or base >= 0):
        low = Fraction(0)
    return low, high


def is_linear(model, key):
    return all(degree(node, lambda name: key_for(model, option, name) == key) is not None
               for (option, _), node in model.formulas.items())


def turning_points(model, values, key):
    """Exact values of one linear input where a requirement or the ranking can change."""
    def gaps(number):
        trial = {**values, key: number}
        goals = [measure_value(model, trial, option, model.goal) for option in model.options]
        found = [None if None in pair else pair[0] - pair[1] for pair in itertools.combinations(goals, 2)]
        for option, req in itertools.product(model.options, model.requirements):
            if req.kind == "must":
                continue
            value, limit = measure_value(model, trial, option, req.measure), trial[limit_key(model, option, req)]
            found.append(None if value is None or limit is None else value - limit)
        return found

    points = set()
    for at_zero, at_one in zip(gaps(Fraction(0)), gaps(Fraction(1))):
        if at_zero is not None and at_one is not None and at_zero != at_one:
            points.add(-at_zero / (at_one - at_zero))
    return sorted(points)


def safe_pick(model, values):
    try:
        return pick(model, values)
    except UndefinedValue:
        return None


def flip(model, key, at, inclusive, new, up, exact, tie_at=None):
    value = model.values[key]
    inside = False
    if value.low is not None:
        inside = (value.low < at < value.high) or (inclusive and at in (value.low, value.high))
    return {"key": key, "at": at, "inclusive": inclusive, "to": new, "up": up, "exact": exact,
            "tie_at": tie_at, "inside": inside,
            "distance": abs(at - value.base) / abs(value.base) if value.base else None}


def first_change(model, values, key, before, candidates, up, exact):
    """Walk outward over whole values or samples until the pick changes."""
    base = values[key]
    last, tie_at = base, None
    for number in candidates:
        now = safe_pick(model, {**values, key: number})
        if now is None or now == before:
            last, tie_at = number, None
            continue
        if before[0] in now:
            tie_at, last = number, number
            continue
        if not exact and key.name not in model.whole:
            number, now = bisect(model, values, key, before, last, number)
        elif not exact and abs(number - base) <= WHOLE_SCAN:
            exact = True  # every whole value up to here was checked
        elif not exact:
            number, now = bisect_whole(model, values, key, before, last, number)
        return flip(model, key, number, True, now, up, exact, tie_at)
    return None


def bisect(model, values, key, before, inside, outside):
    for _ in range(50):
        middle = (inside + outside) / 2
        same = safe_pick(model, {**values, key: middle}) == before
        inside, outside = (middle, outside) if same else (inside, middle)
    return outside, safe_pick(model, {**values, key: outside}) or ()


def bisect_whole(model, values, key, before, inside, outside):
    while abs(outside - inside) > 1:
        middle = Fraction((inside + outside) // 2)
        same = safe_pick(model, {**values, key: middle}) == before
        inside, outside = (middle, outside) if same else (inside, middle)
    return outside, safe_pick(model, {**values, key: outside}) or ()


def exact_flip(model, values, key, before, up):
    base = values[key]
    low, high = domain(model, key, base)
    points = [p for p in turning_points(model, values, key)
              if (p >= base if up else p <= base) and (low is None or p >= low) and (high is None or p <= high)]
    points = points if up else points[::-1]
    if key.name in model.whole and key.scope != LIMIT:
        near = {Fraction(n) for p in points for n in range(math.floor(p) - 1, math.ceil(p) + 2)}
        near = {n for n in near if (n > base if up else n < base)
                and (low is None or n >= low) and (high is None or n <= high)}
        return first_change(model, values, key, before, sorted(near, reverse=not up), up, True)
    edge = high if up else low
    for index, point in enumerate(points):
        at = pick(model, {**values, key: point})
        if point != base and at != before and before[0] not in at:
            return flip(model, key, point, True, at, up, True)
        if point == edge:
            return None
        following = points[index + 1] if index + 1 < len(points) else edge
        beyond = (point + following) / 2 if following is not None else point + (1 if up else -1)
        after = pick(model, {**values, key: beyond})
        if after != before:
            return flip(model, key, point, False, after, up, True)
    return None


def sampled_flip(model, values, key, before, up):
    base = values[key]
    low, high = domain(model, key, base)
    reach = max(abs(base) * 10, Fraction(10))
    edge = (high if high is not None else base + reach) if up else (low if low is not None else base - reach)
    step = (edge - base) / COARSE_SCAN
    coarse = [base + step * i for i in range(1, COARSE_SCAN + 1)] if step else []
    if key.name in model.whole:
        sign = 1 if up else -1
        near = [base + sign * i for i in range(1, WHOLE_SCAN + 1)]
        far = [Fraction(math.floor(n)) for n in coarse]
        merged = {n for n in near + far if (base < n <= edge if up else edge <= n < base)}
        coarse = sorted(merged, reverse=not up)
    return first_change(model, values, key, before, coarse, up, False)


def used_keys(model):
    """Every value that can influence a measure or a limit."""
    keys = {}
    for option in model.options:
        for measure in model.measures:
            node = model.formulas.get((option, measure))
            for name in (sorted(names_in(node)) if node is not None else [measure]):
                keys[key_for(model, option, name)] = True
        for req in model.requirements:
            if req.kind != "must":
                keys[limit_key(model, option, req)] = True
    return list(keys)


def find_flips(model, values, before):
    flips, steady = [], []
    for key in used_keys(model):
        if not is_number(values[key]):
            continue
        search = exact_flip if is_linear(model, key) else sampled_flip
        found = [hit for hit in (search(model, values, key, before, up) for up in (True, False)) if hit]
        flips.extend(found)
        if not found:
            steady.append(key)
    order = sorted(flips, key=lambda f: (not f["inside"], f["distance"] is None, f["distance"] or 0))
    return order, steady


# ---------- unknowns, requirements, ranges ----------

def winning_ranges(model, values, key, option):
    """Ranges of one unknown linear value in which the option is the single pick."""
    low, high = domain(model, key, None)
    inner = [p for p in turning_points(model, values, key) if (low is None or p > low) and (high is None or p < high)]
    edges = [low] + inner + [high]
    ranges = []
    for start, end in zip(edges, edges[1:]):
        middle = (start + end) / 2 if end is not None else start + 1
        if pick(model, {**values, key: middle}) != (option,):
            continue
        closed = [bound is not None and pick(model, {**values, key: bound}) == (option,) for bound in (start, end)]
        if ranges and closed[0] and ranges[-1][2] == start:
            ranges[-1] = (ranges[-1][0], ranges[-1][1], end, closed[1])
        else:
            ranges.append((start, closed[0], end, closed[1]))
    return ranges


def study_unknown(model, values, option):
    """Say whether settling an option's unknowns could make it the pick."""
    missing = [key for key in used_keys(model) if values[key] is None
               and (key.scope == option or (key.scope is None and key_matters(model, key, option)))]
    musts = {req.measure: req.limit for req in model.requirements if req.kind == "must"}
    settled = {**values, **{key: musts[key.name] for key in missing if key.name in musts}}
    numbers = [key for key in missing if key.name not in musts]
    result = {"option": option, "missing": missing, "ranges": None, "could_win": True, "saves": None}
    if not numbers:
        now = pick(model, settled)
        rivals = [name for name in pick(model, values) if name != option]
        saves = gain(model, settled, option, rivals[0]) if rivals else None
        return {**result, "could_win": option in now, "saves": saves}
    if len(numbers) > 1 or not is_linear(model, numbers[0]):
        return result
    ranges = winning_ranges(model, settled, numbers[0], option)
    return {**result, "ranges": ranges, "could_win": bool(ranges), "key": numbers[0]}


def key_matters(model, key, option):
    in_formula = any(owner == option and key.name in names_in(node) for (owner, _), node in model.formulas.items())
    return in_formula or any(req.limit == key.name for req in model.requirements)


def requirement_costs(model, values, before):
    """What the pick would be, and what it would gain, without each hard requirement."""
    costs = []
    for req in model.requirements:
        after = pick(model, values, skip=req.label)
        if after and after != before:
            saves = gain(model, values, after[0], before[0]) if before else None
            costs.append({"requirement": req, "to": after, "saves": saves})
    return costs


def corner_check(model, values, choice):
    ranged = [key for key in used_keys(model) if model.values[key].low is not None]
    if not ranged or len(ranged) > MAX_RANGED:
        return {"checked": 0, "ranged": len(ranged)}
    leads = fails = 0
    scores = []
    worst = None
    ends = [(model.values[key].low, model.values[key].high) for key in ranged]
    for corner in itertools.product(*ends):
        trial = {**values, **dict(zip(ranged, corner))}
        best = pick(model, trial)
        scores.append(measure_value(model, trial, choice, model.goal))
        if option_state(model, trial, choice) != "pass":
            fails += 1
        elif choice in best:
            leads += 1
        else:
            loss = gain(model, trial, best[0], choice)
            if worst is None or loss > worst["loss"]:
                worst = {"loss": loss, "best": best[0], "at": dict(zip(ranged, corner))}
    return {"checked": 2 ** len(ranged), "ranged": len(ranged), "leads": leads, "fails": fails, "worst": worst,
            "spread": (min(scores), max(scores))}


def rechosen_quantities(model, values):
    """Find stepped quantities that change across the ranges without being declared as adjustable."""
    found = []
    for (option, measure), node in model.formulas.items():
        if option in model.adjusts[measure]:
            continue
        for step in step_nodes(node):
            keys = [key_for(model, option, name) for name in sorted(names_in(step))]
            ranged = [key for key in keys if model.values[key].low is not None]
            groups = [ranged] + [[key] for key in ranged]  # together, then one at a time
            changes = [{}] + [{key: getattr(model.values[key], end) for key in group}
                              for group in groups for end in ("low", "high")]
            sizes = {step_size(model, {**values, **change}, option, step) for change in changes} - {None}
            if len(sizes) > 1:
                found.append({"option": option, "measure": measure, "step": ast.unparse(step),
                              "low": min(sizes), "high": max(sizes)})
    return found


def step_size(model, values, option, step):
    try:
        return evaluate(step, lambda name: values[key_for(model, option, name)])
    except UndefinedValue:
        return None


def analyze(model):
    values = base_values(model)
    before = pick(model, values)
    states = {option: option_state(model, values, option) for option in model.options}
    passing = sorted((o for o in model.options if states[o] == "pass"),
                     key=lambda o: measure_value(model, values, o, model.goal), reverse=model.want == "highest")
    unknowns = [study_unknown(model, values, o) for o in model.options if states[o] == "unknown"]
    flips, steady = find_flips(model, values, before) if len(before) == 1 else ([], [])
    corners = corner_check(model, values, before[0]) if len(before) == 1 else {"checked": 0, "ranged": 0}
    result = {"values": values, "pick": before, "states": states, "passing": passing, "unknowns": unknowns,
              "flips": flips, "steady": steady, "corners": corners,
              "rechosen": rechosen_quantities(model, values),
              "costs": requirement_costs(model, values, before) if len(before) < 2 else []}
    return {**result, "open": open_reasons(model, result)}


def open_reasons(model, result):
    reasons = []
    if not result["pick"]:
        reasons.append("no option is proven to pass every requirement")
    if len(result["pick"]) > 1:
        reasons.append(f"{' and '.join(result['pick'])} tie on {model.goal}")
    for item in result["unknowns"]:
        if item["could_win"]:
            reasons.append(f"{item['option']} could still win: {names(item['missing'])} unknown")
    for item in result["rechosen"]:
        reasons.append(f"{item['measure']} of {item['option']} re-chooses a quantity in each scenario")
    inside = [f for f in result["flips"] if f["inside"]]
    if inside:
        reasons.append(f"{key_name(inside[0]['key'])} can flip the pick inside its own range")
    corners = result["corners"]
    if corners["checked"] and not inside and corners["leads"] < corners["checked"]:
        reasons.append("some low/high combinations flip the pick")
    return reasons
