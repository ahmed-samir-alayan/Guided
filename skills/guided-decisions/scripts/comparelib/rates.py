# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""What a count of hits in tries can prove, with exact ranges for small samples."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

import math

from comparelib.reading import InputError, is_number, one_line, reject_unknown, section

SURE = 0.95
SPAN = 0.90   # each end of the range is then 95% sure, the same rule as for a limit
MAX_TRIES = 10 ** 7


def percent(share):
    text = f"{share * 100:.3f}" if share < 0.01 else f"{share * 100:.1f}"
    return text.rstrip("0").rstrip(".") + "%"


def log_choose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def at_most(hits, tries, share):
    """Chance of `hits` or fewer in `tries` when the true share is `share`."""
    if share <= 0:
        return 1.0
    if share >= 1:
        return 1.0 if hits >= tries else 0.0
    mean = tries * share
    if hits > mean:  # add up the shorter, smaller tail
        return max(0.0, 1.0 - tail(hits + 1, tries, share, 1))
    return min(1.0, tail(hits, tries, share, -1))


def tail(start, tries, share, step):
    """Add terms from `start` outward until they stop mattering."""
    if not 0 <= start <= tries:
        return 0.0
    term = math.exp(log_choose(tries, start) + start * math.log(share) + (tries - start) * math.log1p(-share))
    total, k = 0.0, start
    odds = share / (1 - share)
    while 0 <= k <= tries and (term > total * 1e-15 or total == 0.0):
        total += term
        term *= odds * (tries - k) / (k + 1) if step > 0 else k / ((tries - k + 1) * odds)
        k += step
        if term == 0.0:
            break
    return total


def solve_share(test):
    low, high = 0.0, 1.0
    for _ in range(80):
        middle = (low + high) / 2
        low, high = (middle, high) if test(middle) else (low, middle)
    return (low + high) / 2


def exact_range(hits, tries, sure=SPAN):
    """Clopper-Pearson range: never too narrow, even with few tries."""
    side = (1 - sure) / 2
    low = 0.0 if hits == 0 else solve_share(lambda p: 1 - at_most(hits - 1, tries, p) < side)
    high = 1.0 if hits == tries else solve_share(lambda p: at_most(hits, tries, p) > side)
    return low, high


def same_share(first, second):
    """Fisher's exact test, both sides: how often a gap this size appears when nothing differs."""
    (a, n), (b, m) = first, second
    hits, total = a + b, n + m
    low, high = max(0, hits - m), min(hits, n)
    if high - low > 200_000:
        return None
    base = log_choose(total, hits)
    logs = [log_choose(n, k) + log_choose(m, hits - k) - base for k in range(low, high + 1)]
    seen = logs[a - low] + 1e-9
    return min(1.0, math.fsum(math.exp(value) for value in logs if value <= seen))


def clean_tries_needed(limit):
    """Tries with no hit at all that show the share is below the limit, one side, 95%."""
    return math.ceil(math.log(1 - SURE) / math.log1p(-limit)) if 0 < limit < 1 else None


def tries_for_gap(p, q):
    """About how many tries in each group would show this gap 8 times out of 10."""
    if p == q:
        return None
    both = (p + q) / 2
    top = 1.96 * math.sqrt(2 * both * (1 - both)) + 0.8416 * math.sqrt(p * (1 - p) + q * (1 - q))
    return math.ceil((top / (p - q)) ** 2)


def read_groups(data):
    groups = {}
    for raw_name, raw in section(data, "groups").items():
        name = one_line(raw_name)
        if not isinstance(raw, dict) or set(raw) != {"hits", "of"} or not all(
                is_number(v) and v.denominator == 1 and v >= 0 for v in raw.values()):
            raise InputError(f'groups.{name}: give whole counts, such as {{"hits": 3, "of": 400}}')
        hits, tries = int(raw["hits"]), int(raw["of"])
        if tries == 0 or hits > tries or tries > MAX_TRIES:
            raise InputError(f"groups.{name}: hits must be from 0 to {tries}, and of must be from 1 to {MAX_TRIES:,}")
        groups[name] = (hits, tries)
    if len(groups) > 6:
        raise InputError("groups: at most 6")
    return groups


def limit_fact(name, hits, tries, kind, limit):
    """(sentence, settled) for one group against one limit."""
    p = float(limit)
    # one-sided at 95%: the question is only whether the limit is met
    below = at_most(hits, tries, p) <= 1 - SURE
    above = 1 - at_most(hits - 1, tries, p) <= 1 - SURE if hits else False
    word = "maximum" if kind == "max" else "minimum"
    if below or above:
        good = below if kind == "max" else above
        return f"{name}: the {word} of {percent(p)} is {'met' if good else 'BROKEN'}, and these tries are enough to say so", True
    line = f"{name}: these tries do not settle the {word} of {percent(p)}. The true share could be on either side"
    if kind == "max" and hits <= tries * p:
        needed = clean_tries_needed(p)
        if needed:
            line += f". With no hit at all it takes {needed:,} tries to show it"
    return line, False


def solve(data):
    reject_unknown(data, {"kind", "decision", "hit", "groups", "limit", "labels", "brief"}, "The file")
    groups, hit = read_groups(data), one_line(str(data.get("hit") or "hit"))
    limit = data.get("limit") or {}
    if not isinstance(limit, dict) or not all(k in {"min", "max"} and is_number(v) and 0 <= v <= 1 for k, v in limit.items()):
        raise InputError('limit: a share from 0 to 1, such as {"max": 0.01}')
    facts, opened, spans = [], [], {}
    for name, (hits, tries) in groups.items():
        low, high = spans[name] = exact_range(hits, tries)
        facts.append(f"{name}: {hits:,} {hit} in {tries:,} tries is {percent(hits / tries)}. "
                     f"The true share is probably between {percent(low)} and {percent(high)}")
        for kind, value in limit.items():
            line, settled = limit_fact(name, hits, tries, kind, value)
            facts.append(line)
            if not settled:
                opened.append(f"{name} does not settle the {kind} of {percent(float(value))}")
    pairs = {}
    if len(groups) == 2:
        (one, first), (two, second) = groups.items()
        chance = same_share(first, second)
        if chance is not None:
            pairs["chance_of_a_gap_this_big_when_equal"] = round(chance, 4)
            shares = first[0] / first[1], second[0] / second[1]
            if chance < 1 - SURE:
                facts.append(f"{one} and {two} really differ, as far as these counts go. If they were equal, luck would "
                             f"give a gap this big only {percent(chance)} of the time")
            else:
                facts.append(f"Do not claim a difference between {one} and {two}. If they were equal, luck would "
                             f"still give a gap this big {percent(chance)} of the time")
                needed = tries_for_gap(*shares)
                opened.append(f"the counts do not separate {one} from {two}")
                if needed:
                    facts.append(f"If the gap is real, showing it takes about {needed:,} tries in each group")
    facts.append("This holds only if every try counts the same thing, under the same conditions, and none were left out")
    return {"title": one_line(str(data.get("decision") or "")) or "What the counts prove", "facts": facts, "open": opened,
            "details": [], "notes": ["Each end of a range is 95% sure (Clopper-Pearson, 90% in all). The gap uses Fisher's exact test."], "chart": None,
            "json": {"groups": {name: {"share": groups[name][0] / groups[name][1], "low": spans[name][0],
                                       "high": spans[name][1]} for name in groups}, **pairs}}
