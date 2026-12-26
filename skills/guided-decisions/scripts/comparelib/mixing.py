# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Find a split of one quantity between two options that beats every single option."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

import ast
from fractions import Fraction
import itertools
import math

from comparelib.finding import key_for, limit_key, measure_value, pick, requirement_state
from comparelib.reading import Key, UndefinedValue, degree, evaluate, is_number, names_in

EVEN_POINTS = 20
TURN_STEPS = 40
MAX_RIVALS = 9        # other mixes watched when values change
MAX_STEPS = 400       # breakpoints kept for one option
TIME_UNITS = {"month", "day", "week", "year", "hour", "minute", "quarter"}


def linear_parts(node, is_target):
    """Yield (kind, args) for every ceil, floor, min, and max whose arguments are linear in the target."""
    if isinstance(node, ast.Call):
        if all(degree(arg, is_target) is not None for arg in node.args) and any(
                degree(arg, is_target) for arg in node.args):
            yield node.func.id, node.args
        for arg in node.args:
            yield from linear_parts(arg, is_target)
    elif isinstance(node, ast.BinOp):
        yield from linear_parts(node.left, is_target)
        yield from linear_parts(node.right, is_target)
    elif isinstance(node, ast.UnaryOp):
        yield from linear_parts(node.operand, is_target)


def root(at_zero, at_one):
    return None if at_one == at_zero else -at_zero / (at_one - at_zero)


def breakpoints(model, values, option, key, total):
    """Amounts at which the cost line of one option bends or jumps, or a limit is reached."""
    def at(node, amount):
        return evaluate(node, lambda name: amount if key_for(model, option, name) == key
                        else values[key_for(model, option, name)])

    points = set()
    for measure in model.measures:
        node = model.formulas.get((option, measure))
        if node is None:
            continue
        for kind, args in linear_parts(node, lambda name: key_for(model, option, name) == key):
            ends = [(at(arg, Fraction(0)), at(arg, Fraction(1))) for arg in args]
            if None in itertools.chain(*ends):
                continue
            if kind in {"ceil", "floor"}:
                zero, slope = ends[0][0], ends[0][1] - ends[0][0]
                first, last = sorted((zero, zero + slope * total))
                steps = range(math.ceil(first), math.floor(last) + 1)
                stride = max(1, len(steps) // MAX_STEPS)
                points.update((step - zero) / slope for step in steps[::stride])
            else:
                points.update(root(a[0] - b[0], a[1] - b[1]) for a, b in itertools.combinations(ends, 2))
        if degree(node, lambda name: key_for(model, option, name) == key) == 1:
            for req in model.requirements:
                limit = None if req.measure != measure or req.kind == "must" else values[limit_key(model, option, req)]
                if limit is not None:
                    points.add(root(at(node, Fraction(0)) - limit, at(node, Fraction(1)) - limit))
    return {point for point in points if point is not None and 0 < point < total}


def part_passes(model, values, option):
    """Every requirement except the one on the goal, which applies to the two parts together."""
    return all(requirement_state(model, values, option, req) == "pass"
               for req in model.requirements if req.measure != model.goal)


def goal_limits_pass(model, values, option, total):
    for req in model.requirements:
        if req.measure == model.goal:
            limit = values[limit_key(model, option, req)]
            if limit is None or (total < limit if req.kind == "min" else total > limit):
                return False
    return True


def best_split(model, values, key, pair, ends=False):
    """Return (total, amount for the first option) for the best split of this pair, or None."""
    total, (first, second) = values[key], pair
    marks = {total * step / EVEN_POINTS for step in range(1, EVEN_POINTS)}
    marks |= breakpoints(model, values, first, key, total)
    marks |= {total - point for point in breakpoints(model, values, second, key, total)}
    if key.name in model.whole:
        marks = {Fraction(n) for mark in marks for n in (math.floor(mark), math.ceil(mark))}
    marks = {mark for mark in marks if 0 < mark < total} | ({Fraction(0), total} if ends else set())
    best = None
    for amount in sorted(marks):
        shares = {first: {**values, key: amount}, second: {**values, key: total - amount}}
        try:
            if not all(part_passes(model, shares[option], option) for option in pair):
                continue
            scores = [measure_value(model, shares[option], option, model.goal) for option in pair]
        except UndefinedValue:
            continue
        if None in scores or not goal_limits_pass(model, values, first, sum(scores)):
            continue
        score = sum(scores)
        if best is None or (score < best[0] if model.want == "lowest" else score > best[0]):
            best = (score, amount)
    return best


def uses(model, option, key):
    node = model.formulas.get((option, model.goal))
    return node is not None and any(key_for(model, option, name) == key for name in names_in(node))


def split_keys(model, values):
    if model.split is False:
        return []
    if model.split:
        return [Key(None, model.split)]
    if any(power < 0 for power in model.units[model.goal].values()):
        return []  # a rate or an average does not add up across two options
    return [Key(None, name) for name in sorted(model.shared)
            if not TIME_UNITS & set(model.units[name]) and is_number(values[Key(None, name)])
            and values[Key(None, name)] > 1]


def all_pairs(model, key):
    """Every two options that share the quantity. Two sizes of one offer are one choice, not a mix."""
    users = [option for option in model.options if uses(model, option, key)]
    return [pair for pair in itertools.combinations(users, 2)
            if model.family.get(pair[0]) != model.family.get(pair[1])]


def find_mix(model, values, before):
    """The best mix that beats the pick. Says so when the user did not state that a split is possible."""
    found = []
    for key in split_keys(model, values):
        if not is_number(values[key]) or values[key] <= 0:
            continue
        for pair in all_pairs(model, key):
            split = best_split(model, values, key, pair)
            if split:
                found.append({"key": key, "pair": pair, "total": split[0], "amount": split[1]})
    if not found:
        return None
    found.sort(key=lambda item: item["total"], reverse=model.want == "highest")
    best = found[0]
    single = measure_value(model, values, before[0], model.goal) if before else None
    better = None if single is None else (single - best["total"] if model.want == "lowest" else best["total"] - single)
    if better is not None and better <= 0:
        return None
    rivals = [item["pair"] for item in found[1:MAX_RIVALS] if item["key"] == best["key"]]
    return {**best, "better_by": better, "declared": bool(model.split), "rivals": rivals}


def find_mix_if(model, values, before, mix):
    """A better mix that only waits for unconfirmed yes/no requirements, with what has to be confirmed."""
    musts = {req.measure: req.limit for req in model.requirements if req.kind == "must"}
    open_keys = [key for key, value in values.items() if value is None and key.name in musts]
    if not open_keys:
        return None
    hopeful = find_mix(model, {**values, **{key: musts[key.name] for key in open_keys}}, before)
    if hopeful is None:
        return None
    missing = [key for key in open_keys if key.scope in hopeful["pair"]]
    if not missing:
        return None
    if mix and (hopeful["total"] >= mix["total"] if model.want == "lowest" else hopeful["total"] <= mix["total"]):
        return None
    return {**hopeful, "missing": missing}


def mix_score(model, values, mix, pair=None):
    """What the same two commitments cost at other values, when the split can still be adjusted."""
    if not is_number(values[mix["key"]]) or values[mix["key"]] < 0:
        return None
    found = best_split(model, values, mix["key"], pair or mix["pair"], ends=True)
    return found[0] if found else None


def best_rival(model, values, mix):
    """(score, name) of the best other choice: a single option, or another mix such as a different size."""
    singles = pick(model, values)
    found = [(measure_value(model, values, singles[0], model.goal), f"{singles[0]} alone")] if singles else []
    for pair in mix["rivals"]:
        score = mix_score(model, values, mix, pair)
        if score is not None:
            found.append((score, f"a mix of {' and '.join(pair)}"))
    return (min if model.want == "lowest" else max)(found, key=lambda item: item[0]) if found else (None, "")


def mix_lead(model, values, mix):
    """How far the mix is ahead of the best other choice, and the name of that choice."""
    score, (rival, name) = mix_score(model, values, mix), best_rival(model, values, mix)
    if score is None or rival is None:
        return None, name
    return (rival - score if model.want == "lowest" else score - rival), name


def mix_turns(model, values, mix):
    """Where the divided quantity makes another choice better than the mix, once each way."""
    key, base = mix["key"], values[mix["key"]]
    value, found = model.values[key], []
    for up in (False, True):
        edge = (max(value.high or base, base * 3) if up else Fraction(0))
        inside = base
        for step in range(1, TURN_STEPS + 1):
            spot = base + (edge - base) * step / TURN_STEPS
            spot = Fraction(round(spot)) if key.name in model.whole else spot
            ahead = mix_lead(model, {**values, key: spot}, mix)[0]
            if ahead is None or ahead >= 0:
                inside = spot
                continue
            outside = spot
            small = 1 if key.name in model.whole else abs(base) / 1000
            while abs(outside - inside) > small:
                middle = (inside + outside) / 2
                middle = Fraction(math.floor(middle)) if key.name in model.whole else middle
                gap = mix_lead(model, {**values, key: middle}, mix)[0]
                inside, outside = (middle, outside) if gap is None or gap >= 0 else (inside, middle)
            name = mix_lead(model, {**values, key: outside}, mix)[1]
            crossed = value.low is not None and value.low <= outside <= value.high
            found.append({"at": outside, "up": up, "to": name, "inside": crossed,
                          "exact": key.name in model.whole})
            break
    return found
