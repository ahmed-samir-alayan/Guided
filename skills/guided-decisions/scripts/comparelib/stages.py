# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Continue, change, or stop: compare from today, gate by gate, with the cost of leaving."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

from fractions import Fraction

from comparelib.reading import InputError, is_number, one_line, read_value, reject_unknown, show

ZERO, ONE = Fraction(0), Fraction(1)


def number(raw, where, default=None):
    """Read a value of 0 or more. A missing value takes the default, when there is one."""
    if raw is None and default is not None:
        raw = default
    value = read_value(raw, where, False)
    if value.base is None:
        raise InputError(f"{where}: a number is needed. Give your best estimate with low and high")
    if min(n for n in (value.base, value.low) if n is not None) < 0:
        raise InputError(f"{where}: write it as 0 or more")
    return value


def read_stages(data):
    raw = data.get("stages")
    if not isinstance(raw, list) or not raw or len(raw) > 12:
        raise InputError('stages: a list of 1 to 12 steps still ahead, such as [{"name": "Pilot", "cost": 5000, "exit": 0}]')
    found = []
    for index, spec in enumerate(raw, start=1):
        where = f"stages[{index}]"
        if not isinstance(spec, dict):
            raise InputError(f"{where}: expected an object")
        reject_unknown(spec, {"name", "cost", "exit", "chance"}, where)
        chance = spec.get("chance")
        if chance is not None and not (is_number(chance) and 0 <= chance <= 1):
            raise InputError(f"{where}.chance: the chance that this step works, from 0 to 1")
        found.append({"name": one_line(str(spec.get("name") or f"Step {index}")),
                      "cost": number(spec.get("cost"), f"{where}.cost"),
                      "exit": number(spec.get("exit"), f"{where}.exit", ZERO).base, "chance": chance})
    return found


def going_on(stages, costs, worth, chances):
    """Expected result from today, when you may still leave after each step."""
    value = worth
    for index in range(len(stages) - 1, -1, -1):
        value = chances[index] * value - (1 - chances[index]) * stages[index]["exit"] - costs[index]
        if index:
            value = max(value, -stages[index - 1]["exit"])
    return value


def gates(stages, costs, worth, leave_now):
    """For each step: what is lost by leaving after it, and the chance of success that justifies starting it."""
    rows, paid = [], ZERO
    last_exit = stages[-1]["exit"]
    for index, stage in enumerate(stages):
        left = sum(costs[index:], ZERO)
        leaving = leave_now if index == 0 else -stages[index - 1]["exit"]
        paid += costs[index]
        room = worth + last_exit
        needed = (left + leaving + last_exit) / room if room > 0 else None
        rows.append({"name": stage["name"], "cost": costs[index], "paid": paid, "exit": stage["exit"],
                     "loss": paid + stage["exit"], "left": left, "needed": needed})
    return rows


def last_way_out(rows):
    """The first step after which leaving costs at least as much as finishing."""
    for row, following in zip(rows, rows[1:]):
        if row["exit"] >= following["left"]:
            return row["name"]
    return None


def worth_needed(stages, costs, chances, target, top):
    """The smallest worth at which going on is as good as the best other path."""
    if all(chance == 1 for chance in chances):
        return sum(costs, ZERO) + target, True
    low, high = ZERO, max(top, Fraction(1)) * 64
    if going_on(stages, costs, high, chances) < target:
        return None, False
    if going_on(stages, costs, low, chances) >= target:
        return ZERO, True
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if going_on(stages, costs, middle, chances) < target else (low, middle)
    return high, False


def solve(data):
    reject_unknown(data, {"kind", "decision", "unit", "spent", "worth", "stages", "stop", "others", "labels", "brief"},
                   "The file")
    unit = one_line(str(data.get("unit") or ""))
    say = lambda n: f"{show(n)} {unit}".strip()  # noqa: E731
    stages = read_stages(data)
    worth = number(data.get("worth"), "worth")
    spent = number(data.get("spent"), "spent", ZERO).base
    stop = data.get("stop") or {}
    if not isinstance(stop, dict):
        raise InputError('stop: expected an object, such as {"cost": 1000, "get_back": 4000}')
    reject_unknown(stop, {"cost", "get_back"}, "stop")
    stop_value = number(stop.get("get_back"), "stop.get_back", ZERO).base - number(stop.get("cost"), "stop.cost", ZERO).base
    others = {"Stop now": stop_value}
    raw_others = data.get("others") or {}
    if not isinstance(raw_others, dict):
        raise InputError("others: expected an object of other paths, each with cost and worth")
    for raw_name, spec in raw_others.items():
        name = one_line(raw_name)
        if not isinstance(spec, dict) or name in others or not name or name == "Go on":
            raise InputError(f"others.{name}: each path needs its own name, a cost, and a worth")
        reject_unknown(spec, {"cost", "worth"}, f"others.{name}")
        others[name] = (number(spec.get("worth"), f"others.{name}.worth").base
                        - number(spec.get("cost"), f"others.{name}.cost").base + stop_value)
    costs = [stage["cost"].base for stage in stages]
    chances = [ONE if stage["chance"] is None else stage["chance"] for stage in stages]
    known = any(stage["chance"] is not None for stage in stages)
    paths = {"Go on": going_on(stages, costs, worth.base, chances), **others}
    ordered = sorted(paths, key=lambda name: -paths[name])
    return describe({"unit": unit, "say": say, "stages": stages, "worth": worth, "spent": spent, "costs": costs,
                     "chances": chances, "known": known, "paths": paths, "ordered": ordered, "others": others,
                     "title": one_line(str(data.get("decision") or "")) or "Continue, change, or stop"})


def describe(case):
    say, paths, ordered = case["say"], case["paths"], case["ordered"]
    first, second = ordered[0], ordered[1]
    rival = max(case["others"], key=lambda name: case["others"][name])
    left = sum(case["costs"], ZERO)
    tie = paths[first] == paths[second]
    word = "gives about" if case["known"] and first == "Go on" else "gives"
    facts = [f"From today: {first} {word} {say(paths[first])}, " + (
        f"the same as {second}" if tie else f"{say(paths[first] - paths[second])} better than {second} ({say(paths[second])})")]
    if "Go on" not in (first, second):
        facts.append(f"Going on gives {say(paths['Go on'])}" + (" on average" if case["known"] else ""))
    if case["spent"]:
        facts.append(f"The {say(case['spent'])} already spent is the same in every path, so it is left out. "
                     "Do not use it as a reason to go on or to stop")
    facts.append(f"Going on costs {say(left)} more and is worth {say(case['worth'].base)} when it is finished"
                 + ("" if case["known"] else ". This assumes that every step works"))
    turn, exact = worth_needed(case["stages"], case["costs"], case["chances"], case["others"][rival], case["worth"].base)
    if turn is not None:
        side = "above" if case["worth"].base > turn else "below"
        facts.append(f"Where it turns: going on beats {rival} only if the finished result is worth more than "
                     f"{say(turn) if exact else 'about ' + say(rough(turn))}. The estimate is {say(case['worth'].base)}, {side} that by "
                     f"{say(abs(case['worth'].base - (turn if exact else rough(turn))))}")
    if not case["known"]:
        point = left + paths["Go on"] - paths[rival]
        facts.append(f"It also turns if the cost still ahead {'goes above' if point >= left else 'falls below'} {say(point)}"
                     f" (now {say(left)})" if point > 0 else "Even at no further cost, going on is not the better path")
    rows = gates(case["stages"], case["costs"], case["worth"].base, case["others"][rival])
    needed = rows[0]["needed"]
    if needed is not None:
        facts.append(f"Even if it surely ends well, going on does not beat {rival}" if needed > 1 else
                     f"To justify going on, the chance that it ends well must be {percent(needed)} or more" if needed > 0
                     else "Going on is better even if the result fails")
    way_out = last_way_out(rows)
    if way_out:
        facts.append(f"The last real way out is before {way_out}. After it, leaving costs as much as finishing or more")
    opened = open_reasons(case, rival, tie)
    details = ["| Path from today | Result |", "| --- | --- |"]
    details += [f"| {name.replace('|', '/')} | {say(paths[name])} |" for name in ordered]
    details += ["", "| Step ahead | Cost | Paid by then | Cost to leave after it | Lost if you leave after it "
                    "| Chance of success needed to start it |", "| --- | --- | --- | --- | --- | --- |"]
    details += [f"| {row['name'].replace('|', '/')} | {show(row['cost'])} | {show(row['paid'])} | {show(row['exit'])} | "
                f"{show(row['loss'])} | {percent(row['needed'])} |" for row in rows]
    return {"title": case["title"], "facts": facts, "open": opened, "details": details,
            "notes": ["Other paths include the cost of stopping this one."] if len(case["others"]) > 1 else [],
            "chart": {"type": "bars", "unit": case["unit"], "bars": [(name, paths[name]) for name in ordered]},
            "json": {"pick": [first] if not tie else [n for n in ordered if paths[n] == paths[first]], "paths": paths,
                     "worth_needed": turn, "chance_needed": needed, "last_way_out": way_out,
                     "gates": [{**row} for row in rows]}}


def rough(number):
    """Three digits, for a value found by search."""
    size = 10 ** max(len(str(int(abs(number)))) - 3, 0)
    return Fraction(round(number / size) * size)


def percent(share):
    if share is None:
        return "no answer"
    return "over 100%" if share > 1 else f"{show(Fraction(round(max(share, ZERO) * 1000), 10))}%"


def open_reasons(case, rival, tie):
    reasons = [f"{case['ordered'][0]} and {case['ordered'][1]} are equal"] if tie else []
    target, ahead = case["others"][rival], case["paths"]["Go on"] > case["others"][rival]
    worth, stages = case["worth"], case["stages"]

    def flips(costs, value):
        return (going_on(stages, costs, value, case["chances"]) > target) != ahead

    if worth.low is not None and any(flips(case["costs"], end) for end in (worth.low, worth.high)):
        reasons.append("what the result is worth can flip the answer inside its own range")
    for end in ("low", "high"):
        costs = [getattr(s["cost"], end) if s["cost"].low is not None else s["cost"].base for s in stages]
        if costs != case["costs"] and flips(costs, worth.base):
            reasons.append(f"the cost still ahead can flip the answer at its {end} end")
    return reasons
