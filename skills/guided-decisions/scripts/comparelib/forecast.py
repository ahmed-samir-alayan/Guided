# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Correct an estimate with what happened in similar past cases."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

from fractions import Fraction

from comparelib.reading import InputError, is_number, one_line, read_value, reject_unknown, show

FEW = 5


def middle(numbers):
    ordered, half = sorted(numbers), len(numbers) // 2
    return ordered[half] if len(ordered) % 2 else (ordered[half - 1] + ordered[half]) / 2


def read_past(data):
    raw = data.get("past")
    if not isinstance(raw, list) or not raw or len(raw) > 500:
        raise InputError('past: a list of finished cases, such as [{"name": "Spring move", "estimate": 20, "actual": 31}]')
    found = []
    for index, item in enumerate(raw, start=1):
        spec = item if isinstance(item, dict) else {"actual": item}
        reject_unknown(spec, {"name", "estimate", "actual"}, f"past[{index}]")
        estimate, actual = spec.get("estimate"), spec.get("actual")
        if not is_number(actual) or actual < 0 or not (estimate is None or (is_number(estimate) and estimate > 0)):
            raise InputError(f"past[{index}]: actual is needed, and estimate must be above 0 when it is given")
        found.append({"name": one_line(str(spec.get("name") or f"case {index}")), "estimate": estimate, "actual": actual})
    if len({item["estimate"] is None for item in found}) > 1:
        raise InputError("past: give the first estimate for every case, or for none")
    return found


def solve(data):
    reject_unknown(data, {"kind", "decision", "unit", "estimate", "limit", "past", "labels", "brief"}, "The file")
    past, unit = read_past(data), one_line(str(data.get("unit") or ""))
    say = lambda n: f"{show(n)} {unit}".strip()  # noqa: E731
    estimate = read_value(data.get("estimate"), "estimate", False).base
    limit = data.get("limit")
    if limit is not None and not is_number(limit):
        raise InputError("limit: a number, such as the days until the deadline")
    paired = past[0]["estimate"] is not None
    if paired and (estimate is None or estimate <= 0):
        raise InputError("estimate: give the new estimate, above 0, so the past can correct it")
    outcomes = [item["actual"] / item["estimate"] * estimate if paired else item["actual"] for item in past]
    usual, low, high, count = middle(outcomes), min(outcomes), max(outcomes), len(past)
    facts = []
    if paired:
        ratios = [item["actual"] / item["estimate"] for item in past]
        over = sum(ratio > 1 for ratio in ratios)
        facts.append(f"{over} of {count} similar cases went over their estimate. The middle one took "
                     f"{show(Fraction(round(middle(ratios) * 100), 100))} times its estimate")
    facts.append(f"If this one goes like the others: about {say(rounded(usual))}, from {say(rounded(low))} to {say(rounded(high))}"
                 + (f". The estimate given is {say(estimate)}" if estimate is not None else ""))
    kept = None
    if limit is not None:
        kept = sum(outcome <= limit for outcome in outcomes)
        facts.append(f"{kept} of {count} would stay within {say(limit)}. The middle case is "
                     + (f"{say(rounded(usual - limit))} over" if usual > limit else f"{say(rounded(limit - usual))} inside it"))
    facts.append(f"Only {count} case{'' if count == 1 else 's'}: a hint, not a rate. Say the number of cases when you use this"
                 if count < FEW else f"Based on {count} cases. Name one real difference before you move away from them")
    opened = [f"the past range crosses the limit of {say(limit)}"] if limit is not None and 0 < kept < count else []
    details = ["| Past case | Estimate | Actual | Times the estimate |", "| --- | --- | --- | --- |"]
    details += [f"| {item['name'].replace('|', '/')} | {show(item['estimate'])} | {show(item['actual'])} | "
                f"{show(Fraction(round(item['actual'] / item['estimate'] * 100), 100)) if paired else ''} |" for item in past]
    return {"title": one_line(str(data.get("decision") or "")) or "Forecast from similar cases", "facts": facts,
            "open": opened, "details": details, "notes": [], "chart": None,
            "json": {"cases": count, "middle": usual, "low": low, "high": high, "within_limit": kept}}


def rounded(number):
    """Two or three digits are enough for a forecast."""
    if abs(number) >= 100:
        return Fraction(round(number))
    return Fraction(round(number * 10), 10)
