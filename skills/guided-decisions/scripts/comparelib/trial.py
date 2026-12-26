# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Act now or test first: what a test is worth, and when it cannot change anything."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

from fractions import Fraction
import itertools

from comparelib.reading import InputError, is_number, one_line, read_value, reject_unknown, section, show

ZERO, ONE = Fraction(0), Fraction(1)


def percent(share):
    return f"{show(Fraction(round(share * 1000), 10))}%"


def share(raw, where):
    value = read_value(raw, where, False)
    for part in (value.base, value.low, value.high):
        if part is not None and not 0 <= part <= 1:
            raise InputError(f"{where}: a share from 0 to 1, such as 0.6")
    return value


def read_case(data):
    reject_unknown(data, {"kind", "decision", "unit", "good", "bad", "chance", "acts", "test", "labels", "brief"}, "The file")
    good, bad = (one_line(str(data.get(field) or default)) for field, default in (("good", "It works"), ("bad", "It does not")))
    acts = {}
    for raw_name, raw in section(data, "acts").items():
        name = one_line(raw_name)
        if not isinstance(raw, dict) or set(raw) != {"good", "bad"} or not all(map(is_number, raw.values())):
            raise InputError(f'acts.{name}: give the result in both cases, such as {{"good": 50000, "bad": -30000}}')
        acts[name] = (raw["good"], raw["bad"])
    if len(acts) < 2:
        raise InputError("acts: give at least two, for example doing it and doing nothing")
    chance = share(data.get("chance"), "chance")
    raw = data.get("test")
    test = None
    if raw is not None:
        if not isinstance(raw, dict):
            raise InputError("test: expected an object")
        reject_unknown(raw, {"name", "cost", "delay_cost", "right_when_good", "right_when_bad"}, "test")
        price = [raw.get(field, ZERO) for field in ("cost", "delay_cost")]
        if not all(is_number(p) and p >= 0 for p in price):
            raise InputError("test: cost and delay_cost are numbers of 0 or more")
        hit = [raw.get(field) for field in ("right_when_good", "right_when_bad")]
        if (hit[0] is None) != (hit[1] is None):
            raise InputError("test: give both right_when_good and right_when_bad, or neither")
        if hit[0] is not None and not all(is_number(h) and 0 <= h <= 1 for h in hit):
            raise InputError("test: right_when_good and right_when_bad are shares from 0 to 1")
        if hit[0] is not None and sum(hit) <= 1:
            raise InputError("test: with these shares the test says nothing, or points the wrong way. "
                             "right_when_good plus right_when_bad must be more than 1")
        test = {"name": one_line(str(raw.get("name") or "the test")), "price": sum(price), "perfect": hit[0] is None,
                "hit": (ONE, ONE) if hit[0] is None else tuple(hit)}
    return {"good": good, "bad": bad, "acts": acts, "chance": chance, "test": test,
            "unit": one_line(str(data.get("unit") or "")),
            "title": one_line(str(data.get("decision") or "")) or "Act now or test first"}


def now_value(acts, chance):
    """(best act, its average result) without any test."""
    scores = {name: chance * good + (1 - chance) * bad for name, (good, bad) in acts.items()}
    best = max(scores, key=lambda name: scores[name])
    return best, scores[best]


def after_test(acts, chance, hit):
    """(act after a good result, act after a bad result, average result before paying for the test)."""
    picks, total = [], ZERO
    for good_weight, bad_weight in ((chance * hit[0], (1 - chance) * (1 - hit[1])),
                                    (chance * (1 - hit[0]), (1 - chance) * hit[1])):
        scores = {name: good_weight * good + bad_weight * bad for name, (good, bad) in acts.items()}
        best = max(scores, key=lambda name: scores[name])
        picks.append(best)
        total += scores[best]
    return picks[0], picks[1], total


def turning_chances(acts, hit):
    """Chances at which any choice, with or without the test, can change."""
    points = {ZERO, ONE}
    for good_weight, bad_weight in ((ONE, ONE), (hit[0], 1 - hit[1]), (1 - hit[0], hit[1])):
        for (g1, b1), (g2, b2) in itertools.combinations(acts.values(), 2):
            # good_weight*c*(g1-g2) + bad_weight*(1-c)*(b1-b2) = 0
            top, slope = bad_weight * (b1 - b2), good_weight * (g1 - g2) - bad_weight * (b1 - b2)
            if slope and 0 < -top / slope < 1:
                points.add(-top / slope)
    return sorted(points)


def act_changes(acts):
    """The chances at which the best act without a test changes, with the act on each side."""
    points = turning_chances(acts, (ONE, ONE))
    found = []
    for low, middle, high in zip(points, points[1:], points[2:]):
        before, after = now_value(acts, (low + middle) / 2)[0], now_value(acts, (middle + high) / 2)[0]
        if before != after:
            found.append((middle, before, after))
    return found


def test_band(acts, test):
    """The lowest and highest chance at which paying for the test is better than acting now."""
    def net(chance):
        return after_test(acts, chance, test["hit"])[2] - test["price"] - now_value(acts, chance)[1]

    points = turning_chances(acts, test["hit"])
    zeros = [p for p in points if net(p) == 0]
    for low, high in zip(points, points[1:]):
        a, b = net(low), net(high)
        if a * b < 0:
            zeros.append(low - a * (high - low) / (b - a))
    good = [p for p in points + zeros if net(p) >= 0]
    return (min(good), max(good)) if good and any(net(p) > 0 for p in points) else None


def solve(data):
    case = read_case(data)
    acts, test, chance = case["acts"], case["test"], case["chance"]
    say = lambda n: f"{show(n)} {case['unit']}".strip()  # noqa: E731
    changes, facts, opened = act_changes(acts), [], []
    result = {"changes": [{"chance": c, "below": low, "above": high} for c, low, high in changes]}
    band = test_band(acts, test) if test else None
    if chance.base is not None:
        best, value = now_value(acts, chance.base)
        facts.append(f"Without a test: {best}, {say(value)} on average at a {percent(chance.base)} chance of '{case['good']}'")
        limit = after_test(acts, chance.base, (ONE, ONE))[2] - value
        facts.append(f"No test, however good, is worth more than {say(limit)} here" if limit else
                     "No test is worth anything here: the same act is best in both cases")
        result.update(best_now=best, value_now=value, most_a_test_is_worth=limit)
    else:
        facts.append(f"Nobody has given the chance of '{case['good']}'. Use the turning point below, and ask who can judge it")
        opened.append(f"the chance of '{case['good']}' is unknown")
    for point, below, above in changes:
        facts.append(f"Acting now turns at a {percent(point)} chance: below it {below}, above it {above}")
    if not changes:
        facts.append(f"{now_value(acts, Fraction(1, 2))[0]} is best at every chance, so do not spend time on the odds")
    if test:
        facts += test_facts(case, say, band, result)
        if not test["perfect"] or test["price"]:
            result["test_is_better_between"] = list(band) if band else None
    else:
        facts.append("No test was given. Say what the cheapest one would cost, and how often it would be right")
    points = [p for p, _, _ in changes] + (list(band) if band else [])
    if chance.low is not None and any(chance.low < p < chance.high for p in points if 0 < p < 1):
        opened.append(f"the range for the chance ({percent(chance.low)} to {percent(chance.high)}) crosses a turning point")
    details = [f"| Act | {case['good'].replace('|', '/')} | {case['bad'].replace('|', '/')} |", "| --- | --- | --- |"]
    details += [f"| {name.replace('|', '/')} | {show(good)} | {show(bad)} |" for name, (good, bad) in acts.items()]
    result["pick"] = [result["choice"]] if "choice" in result else ([result["best_now"]] if "best_now" in result else [])
    return {"title": case["title"], "facts": facts, "open": opened, "details": details, "json": result,
            "notes": ["Averages suit choices you can repeat or afford to lose. If one bad result cannot be survived, "
                      "treat it as a hard limit instead."],
            "chart": {"type": "lines", "unit": case["unit"], "x": f"chance of '{case['good']}'", "range": (ZERO, ONE),
                      "now": chance.base, "low": chance.low, "high": chance.high, "percent": True,
                      "flip": changes[0][0] if changes else None,
                      "series": [(name, [(ZERO, bad), (ONE, good)]) for name, (good, bad) in acts.items()]}}


def test_facts(case, say, band, result):
    test, acts, chance = case["test"], case["acts"], case["chance"].base
    lines = []
    if band:
        lines.append(f"{test['name']} beats acting now only between a {percent(band[0])} and a {percent(band[1])} chance")
    else:
        lines.append(f"{test['name']} is not worth its price at any chance")
    if chance is None:
        return lines
    yes, no, total = after_test(acts, chance, test["hit"])
    value = now_value(acts, chance)[1]
    gross, net = total - value, total - value - test["price"]
    result.update(test_worth=gross, test_net=net, after_good=yes, after_bad=no,
                  choice=test["name"] if net > 0 else result["best_now"])
    if yes == no:
        lines.append(f"{test['name']} would not change what you do: {yes} either way. Skip it")
    else:
        lines.append(f"After a good result: {yes}. After a bad result: {no}. Write this down before the test starts")
        lines.append(f"{test['name']} is worth {say(gross)} and costs {say(test['price'])} with the delay, so "
                     + (f"test first ({say(net)} better)" if net > 0 else f"act now ({say(-net)} better)"
                        if net < 0 else "it makes no difference"))
    if test["perfect"]:
        lines.append("This treats the test as always right. A real one is worth less. Add right_when_good and right_when_bad")
    return lines
