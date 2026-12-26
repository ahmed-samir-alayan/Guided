# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Compare the page, the reply, and the messages with the reading sheet, and name what is missing."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of decide.py. Run: decide.py --help")
    raise SystemExit(0)

from collections import Counter
from fractions import Fraction
import itertools
import re

from comparelib.draft import YEARS, check_draft, normal, numbers_in, traced
from comparelib.facts import paid_already, rate_of, words_for
from comparelib.harvest import DAYS, MONTHS, MONTHS_AR, dates_in, fold, said_weekday
from comparelib.language import codes_in, fragments
from comparelib.reading import show

PAGE_WORDS, REPLY_WORDS, CHAT_WORDS, SHOWN = 550, 120, 300, 10
SMALL = 12            # below this, two numbers explain almost any third one
DISMISSED = re.compile(r"\s*(?:does(?: not|n't) matter|not relevant|does not apply|nothing\b|none\b|no\b[ ,.:]|n/a|لا يهم|لا ينطبق|لا يوجد|مش مهم|مفيش|لا شيء)", re.I)
EVEN = re.compile(r"break.?even|pays? (?:it|itself|this|that|for itself)?\s?back|earns? (?:it |itself )?back|paid back|recover|نقطه التعادل|التعادل|يرجع|يسترد|تسترد|يغطي|تغطي", re.I)
BLANK = re.compile(r"\[[^\]\n]{2,40}\](?!\()|<[^>\n]{2,40}>|_{3,}|\bTBD\b|\bXXX+\b")
NOTES = re.compile(r"^\s*(?:#|---|(?:note|notes|draft|version|option [a-c0-9]\b|internal)\b\W*:|(?:ملاحظه|مسوده|نسخه|بديل)\s*:)", re.I | re.M)


ABOUT_PEOPLE = ("signatures", "promise", "duties", "before the meeting", "sharing", "silence")


def parse_answers(text):
    """{number: answer} from lines such as '7. ...' or '7) ...'. An answer may run over several lines."""
    found, current = {}, None
    for line in text.splitlines():
        match = re.match(r"\s*(?:\*\*)?(\d{1,2})\s?[.):\-](?:\*\*)?\s*(?:\[[^\]]*\]\s*)?(.*)", line)
        if match and (current is None or int(match.group(1)) > current):
            current = int(match.group(1))
            found[current] = match.group(2).strip()
        elif current is not None and line.strip():
            found[current] += " " + line.strip()
    return found


def stems(text):
    """Words that carry meaning, cut to their first letters so that endings do not matter."""
    words = re.findall(r"[^\W\d_]{4,}", normal(text).casefold())
    return {re.sub(r"^(?:وال|بال|لل|ال|و|ب|ل)(?=\w{3})", "", word)[:5] for word in words}


MONTH_STEMS = frozenset(stem for name in (*MONTHS, *MONTHS_AR) for stem in stems(name))


def is_arabic(text):
    return len(re.findall(r"[\u0600-\u06ff]", text)) > len(re.findall(r"[A-Za-z]", text))


def big_numbers(text):
    return {n for _, n in numbers_in(normal(text)) if n > 31 and n not in YEARS}


def days_in(text, today):
    return {day for _, _, day, _ in dates_in(fold(text), today)}


def carried(answer, text, today, common=frozenset(), people=False):
    """True when the point of an answer stands in a text, in whatever sentence. Words that many answers share do not count.
    A point about people needs its words: a number that also stands in a table does not say who signs."""
    mine = stems(answer) - common
    share = len(mine & stems(text)) / len(mine) if mine else 1
    if share >= (0.4 if people else 0.3):
        return True
    whole = stems(answer)
    if not people and len(whole & stems(text)) >= len(whole) / 2:
        return True
    return not people and bool(big_numbers(answer) & big_numbers(text) or days_in(answer, today) & days_in(text, today))


# ---------- numbers ----------

def table_totals(text):
    """Sums of the columns of every table, because a total row is worked out and not made up."""
    totals, columns = set(), {}
    for line in [*normal(text).splitlines(), ""]:
        if line.lstrip().startswith("|"):
            for index, cell in enumerate(line.strip().strip("|").split("|")):
                for _, number in numbers_in(cell)[:1]:
                    columns.setdefault(index, []).append(number)
        elif columns:
            for numbers in columns.values():
                totals |= set(itertools.accumulate(numbers))
            columns = {}
    return totals


def unexplained(text, known, today):
    """Numbers that are in no file, in no answer, and not one step away from two numbers that are."""
    plain = fold(text)
    for start, end, _, _ in sorted(dates_in(plain, today), key=lambda d: -d[0]):
        plain = plain[:start] + " " + plain[end:]
    shown = dict.fromkeys(numbers_in(normal(plain)))
    here = {n for _, n in shown if n > SMALL and any(abs(n - k) <= abs(k) / 200 for k in known)}
    counts = {n for n in known if 1 < n <= 60 and n.denominator == 1}
    steps = {op for a, b in itertools.product(here, repeat=2) for op in (a + b, a - b)} | table_totals(text)
    steps |= {op for a in here if a >= 100 for b in counts for op in (a * b, a / b)}
    return [text for text, number in shown if not (number <= 31 and number.denominator == 1 or number in YEARS or traced(text, number, known)
                                                   or traced(text, number, steps))]


def known_numbers(found, texts):
    known = {Fraction(n.replace(",", "").rstrip(".")) for n in found["numbers"]} | {a["value"] for a in found["amounts"]}
    known |= {n * 100 for n in known if 0 < n < 1}
    rate = rate_of(found)
    if rate:
        known |= {a["value"] * (1 + rate) for a in found["amounts"] if a["money"]} | {a["value"] / (1 + rate) for a in found["amounts"] if a["money"]}
    return known | {n for text in texts for _, n in numbers_in(normal(text))}


# ---------- what is missing ----------

def about_deadlines(sheet, answers, page, everything, today):
    """The real last safe moment has to stand on the page."""
    lines, seen = [], days_in(page, today)
    for row in sheet["deadlines"]:
        if "safe" not in row or row["safe"] in seen:
            continue
        told = [text for q, text in answers if row["line"] in q["lines"]]
        if any(DISMISSED.match(text) for text in told):
            continue
        right = f"{words_for(row['safe'], row['hour'])} ({row['line']})"
        lines.append((1, f"the page gives {words_for(row['end'])}. The last safe moment is {right}" if row["end"] in seen else
                      f"the page never gives the last safe moment, {right}. Write it, or answer 'does not matter: why' at its question"))
    return lines


def about_messages(sheet, answers, notes):
    lines = []
    told = next((text for q, text in answers if q["name"] == "message"), "")
    need = [row for row in sheet["deadlines"] if row.get("written")]
    if not notes and told and not DISMISSED.match(told):
        lines.append((1, f"your answer names a message, and there is no message file. Write it and give it with --message{(' (' + need[0]['line'] + ')') if need else ''}"))
    request = next((text for q, text in answers if q["name"] == "your request"), "")
    same = [text for _, text in notes if is_arabic(text) == is_arabic(request)]  # a message in another language cannot be compared
    if same and len(same) == len(notes) and request and not DISMISSED.match(request) and not any(carried(request, text, sheet["today"]) for text in same):
        lines.append((2, f"your request is in no message: {request[:110]}"))
    for name, text in notes:
        plain = normal(text)
        faults = [line for line in check_draft(text, "message", None, sheet["secret"]) if line.startswith(("PROMISE", "LEAK"))
                  and not re.search(r"notice|terminat|اخطار|انهاء|فسخ", plain, re.I)]
        lines += [(1, f"{name}: {line}") for line in faults[:2]]
        spot = BLANK.search(text) or NOTES.search(plain)
        if spot:
            lines.append((2, f"{name}: '{spot.group().strip()[:40]}' does not belong in a message that is ready to send"))
    return lines


def about_paid_money(found, page):
    paid = paid_already(found)
    if not paid:
        return []
    values = {paid["value"], *([paid["value"] * (1 + rate_of(found))] if rate_of(found) else [])}
    others = [a["value"] for a in found["amounts"] if a["money"]]
    whole = {a for a in others if a > paid["value"] and any(abs(a - paid["value"] - b * k) < 1 for b in others for k in (1, 2, 3, 4))}
    if rate_of(found):
        whole |= {a * (1 + rate_of(found)) for a in whole}
    for line in re.split(r"(?<=[.!؟?])\s|\n", page):
        if EVEN.search(fold(line)) and (values | whole) & big_numbers(line):
            return [(1, f"a break-even on the page counts money already paid ({show(paid['value'])}, {paid['line']}): '{line.strip()[:90]}'")]
    return []


def about_answers(sheet, answers, page, everything):
    """Questions without an answer, and answers that never reached the reader."""
    lines, got = [], {q["number"] for q, _ in answers}
    left = [f"{q['number']} [{q['name']}]" for q in sheet["questions"] if q["number"] not in got]
    if left:
        lines.append((1 if len(left) > 3 else 2, f"no answer yet to {', '.join(left)}. Write each in answers.md, or 'does not matter: why'"))
    counted = Counter(stem for _, text in answers for stem in stems(text))
    common = {stem for stem, times in counted.items() if times > 2} | MONTH_STEMS
    lost = [(q["harm"], f"answered but not on the page: {q['number']} [{q['name']}] {text[:100]}") for q, text in answers
            if q["page"] and not DISMISSED.match(text) and not carried(text, everything if q["name"] == "first step" else page, sheet["today"], common,
                                                                       q["name"] in ABOUT_PEOPLE)]
    lost.sort(key=lambda item: item[0])
    if len(lost) > 5:
        rest = ", ".join(re.search(r"\d+ \[[^\]]*\]", line).group() for _, line in lost[4:])
        lost = [*lost[:4], (lost[4][0], f"answered but not on the page either: {rest}")]
    return lines + lost


def about_search(sheet, answers, page):
    """The best set that the search finds, when the page goes for less."""
    best = sheet.get("best")
    if not best or best["total"] in big_numbers(page) or any(q["name"] == "best set" and DISMISSED.match(text) for q, text in answers):
        return []
    return [(1, f"rank.json gives a best set of {', '.join(best['names'])}, for {show(best['total'])} {best['unit']}. The page never shows {show(best['total'])}. "
                "Correct rank.json, or say in answer 1 why another set is better")]


def about_words(sheet, page, reply, known):
    lines, names = [], sheet["names"]
    odd = unexplained(page + "\n" + reply, known, sheet["today"])
    if odd:
        lines.append((2, f"in no file, no answer, and no simple sum: {', '.join(odd[:6])}. Work each out with compare.py --sum, and put its line into answers.md"))
    for text in (page, reply):
        for line in text.splitlines():
            plain = fold(line)
            for start, end, day, _ in dates_in(plain, sheet["today"]):
                said = said_weekday(plain, start, end)
                if said is not None and said != day.weekday():
                    lines.append((2, f"{day.isoformat()} is a {DAYS[day.weekday()]}, not a {DAYS[said]}"))
    runs = list(dict.fromkeys(run for text in (page, reply) for line in text.splitlines() for run in fragments(line, sheet["lang"], names)))
    if runs:
        lines.append((2, f"not in the language of the page: {'; '.join(run[:45] for run in runs[:4])}"))
    prose = "\n".join(line for line in f"{page}\n{reply}".splitlines() if not line.lstrip().startswith("|"))
    codes = codes_in(prose, sheet["codes"])
    if codes:
        lines.append((3, f"codes that nobody can read out: {', '.join(codes[:5])}. Give each its plain name. The code may stay once in the table"))
    sizes = (("reply", reply, CHAT_WORDS),) if page == reply else (("page", page, PAGE_WORDS), ("reply", reply, REPLY_WORDS))
    for name, text, top in sizes:
        count = len([w for w in re.findall(r"\S+", re.sub(r"[|#*]|---+", " ", text)) if re.search(r"\w", w)])
        if count > top:
            lines.append((3, f"the {name} has {count} words, at most {top}"))
    talk = [line for line in check_draft(f"{page}\n{reply}", "file", None) if line.startswith("TOOL")]
    return lines + [(3, line) for line in talk[:1]]


def close(sheet, found, answer_text, page, reply, notes):
    """Everything that is missing, the most harmful first, as (harm, line)."""
    parsed = parse_answers(answer_text)
    answers = [(q, parsed[q["number"]]) for q in sheet["questions"] if len(parsed.get(q["number"], "").split()) >= 2]
    everything = "\n".join([page, reply, *(text for _, text in notes)])
    known = known_numbers(found, [answer_text])
    lines = about_messages(sheet, answers, notes) + about_deadlines(sheet, answers, page, everything, sheet["today"]) + about_paid_money(found, page)
    lines += about_search(sheet, answers, page) + about_answers(sheet, answers, page, everything) + about_words(sheet, page, reply, known)
    return sorted(dict.fromkeys(lines), key=lambda item: item[0])[:SHOWN]
