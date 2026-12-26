# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Scenarios, worst-case regret, the input that matters most, and flips that move together."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

from fractions import Fraction

from comparelib.finding import (exact_flip, gain, is_linear, measure_value, option_state, pick, requirement_state,
                                sampled_flip, used_keys)
from comparelib.mixing import best_rival, mix_score
from comparelib.reading import LIMIT, Scenario, is_number, key_name


# ---------- which input matters most ----------

def lead(model, values, choice):
    """How far the pick is ahead of the best other option that passes. None when that cannot be said."""
    if option_state(model, values, choice) != "pass":
        return None
    gaps = [gain(model, values, choice, other) for other in model.options
            if other != choice and option_state(model, values, other) == "pass"]
    return min(gaps) if gaps else None


def swings(model, values, choice):
    """Move one ranged input at a time from its low to its high and watch the lead."""
    found = []
    for key in used_keys(model):
        value = model.values[key]
        if value.low is None or value.low == value.high:
            continue
        ends = [lead(model, {**values, key: number}, choice) for number in (value.low, value.high)]
        size = None if None in ends else abs(ends[1] - ends[0])
        if size == 0:
            continue
        found.append({"key": key, "low": value.low, "high": value.high, "lead": ends, "size": size})
    return sorted(found, key=lambda item: (item["size"] is not None, -(item["size"] or 0)))


# ---------- scenarios ----------

def scenario_list(model, swing):
    if model.scenarios:
        return model.scenarios
    if not swing:
        return ()
    key, name = swing[0]["key"], key_name(swing[0]["key"])
    return (Scenario(f"Low {name}", {key: swing[0]["low"]}), Scenario("Expected", {}),
            Scenario(f"High {name}", {key: swing[0]["high"]}))


def cell(model, values, option, mix):
    """(state, score, broken requirements) of one option, or of the mix when option is None."""
    if option is None:
        score = mix_score(model, values, mix)
        return ("fail", None, ["a requirement"]) if score is None else ("pass", score, [])
    state = option_state(model, values, option)
    broken = [req.measure for req in model.requirements if requirement_state(model, values, option, req) == "fail"]
    return state, measure_value(model, values, option, model.goal), broken


def outlook(model, values, mix, swing):
    """Score every option in every scenario and find the smallest worst-case regret."""
    cases = scenario_list(model, swing)
    if not cases:
        return None
    rows = {option: [] for option in model.options}
    if mix and mix["declared"]:
        rows[None] = []
    best = []
    for case in cases:
        trial = {**values, **case.changes}
        for option in rows:
            rows[option].append(cell(model, trial, option, mix))
        scores = [row[-1][1] for row in rows.values() if row[-1][0] == "pass"]
        rival = best_rival(model, trial, mix)[0] if mix and mix["declared"] else None
        scores += [rival] if rival is not None else []
        best.append((min if model.want == "lowest" else max)(scores) if scores else None)
    regrets = {option: [abs(item[1] - top) for item, top in zip(cells, best)]
               for option, cells in rows.items() if all(item[0] == "pass" for item in cells)}
    worst = {option: max(values_) for option, values_ in regrets.items()}
    safest = [option for option, size in worst.items() if size == min(worst.values())] if len(worst) > 1 else []
    average, leader = {}, []
    if cases[0].chance is not None:
        average = {option: sum(item[1] * case.chance for item, case in zip(cells, cases))
                   for option, cells in rows.items() if option in regrets}
        top = (min if model.want == "lowest" else max)(average.values()) if average else None
        leader = [option for option, score in average.items() if score == top]
    return {"cases": cases, "rows": rows, "best": best, "worst": worst, "safest": safest,
            "average": average, "leader": leader, "given": bool(model.scenarios)}


# ---------- two inputs together ----------

def joint_flips(model, values, flips, swing):
    """Show how the nearest flip moves when a second input is not at its expected value."""
    usable = [f for f in flips if is_number(values[f["key"]]) and f["key"].scope != LIMIT]
    ranged = [f for f in usable if model.values[f["key"]].low is not None]
    if not usable:
        return None
    main = (ranged or usable)[0]
    near = (None, *pick(model, values), *main["to"])
    others = [item["key"] for item in swing if item["key"] != main["key"]] or [
        f["key"] for f in usable if f["key"] != main["key"] and values[f["key"]] and f["key"].scope in near]
    if not others:
        return None
    other, value = others[0], model.values[others[0]]
    spots = (value.low, value.base, value.high) if value.low is not None else (
        value.base * Fraction(9, 10), value.base, value.base * Fraction(11, 10))
    search = exact_flip if is_linear(model, main["key"]) else sampled_flip
    rows = []
    for spot in spots:
        if other.name in model.whole and spot.denominator != 1:
            spot = Fraction(round(spot))
        trial = {**values, other: spot}
        now = pick(model, trial)
        found = search(model, trial, main["key"], now, main["up"]) if len(now) == 1 else None
        rows.append({"at": spot, "pick": now, "flip": found})
    return {"key": main["key"], "other": other, "rows": rows}
