# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Work out what the files of a case already settle: last safe moments, tax, signatures, and binding sentences."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of decide.py. Run: decide.py --help")
    raise SystemExit(0)

from collections import Counter
from datetime import timedelta
import re

from comparelib.harvest import BINDS, DAYS, DAYS_AR, MONTHS, fold
from comparelib.language import is_code
from comparelib.reading import show

PERSON = r"((?:the |Mr\.? |Mrs\.? |Ms\.? |Dr\.? |Eng\.? )?[A-Z][\w'’-]+(?: [A-Z][\w'’-]+)*|the [\w'’ -]{3,40}?|[\u0600-\u06ff]+(?: [\u0600-\u06ff]+)?)"
WORTH_HEAD = re.compile(r"margin|profit|value|sav|gain|benefit|revenue|contribution|brings|هامش|ربح|عائد|توفير|قيمه", re.I)
COST_HEAD = re.compile(r"cost|price|fee|spend|budget|تكلف|سعر", re.I)
MUST = re.compile(BINDS["must"], re.I)
GROUPS = (  # one sentence stands once, under the first group that fits
    ("silence", "WHAT SILENCE OR A LATE ANSWER MEANS"), ("promise", "PROMISED OR TOLD TO SOMEBODY"), ("notice", "FORM OF A NOTICE OR AN ORDER"),
    ("shared", "MAY BE SHARED, MOVED, OR CHANGED"), ("forbid", "NOT ALLOWED, OR ONLY WITH A CONDITION"), ("must", "MUST BE DONE, NOW OR LATER"),
    ("needs", "NEEDS SOMETHING FIRST"), ("test", "TESTS, AND THINGS ON LOAN"), ("average", "AVERAGES AND SPECIAL PERIODS"), ("high", "HIGHER ESTIMATES"),
    ("discount", "DISCOUNTS"), ("claim", "CLAIMS TO CHECK"), ("sent", "PLANS AND WISHES THAT SOMEBODY SENT"), ("cost", "COSTS TO COUNT TO THE END"))


def weekdays_in(text):
    """Weekday numbers in the order they stand, English or Arabic."""
    plain, seen = fold(text).lower(), []
    for index, (name, arabic) in enumerate(zip(DAYS, map(fold, DAYS_AR))):
        for match in re.finditer(rf"\b{name.lower()}\b|{arabic}", plain):
            seen.append((match.start(), index))
    return [index for _, index in sorted(seen)]


def closed_weekdays(found):
    """From 'Sunday to Thursday' the closed days are Friday and Saturday."""
    for item in found["binds"]:
        if "hours" not in item["kinds"]:
            continue
        days, text = weekdays_in(item["text"]), fold(item["text"]).lower()
        span = re.search(r"day (?:to|-|through|until) \w+day|(?:من|ال\w+) .*(?:الي|ل)", text)
        if len(days) >= 2 and span and not re.search(r"closed|عطله|اجاز", text.split("(")[0][:span.start()]):
            work = {(days[0] + step) % 7 for step in range((days[1] - days[0]) % 7 + 1)}
            return sorted(set(range(7)) - work)
        if days and re.search(r"closed|weekend|عطله|اجاز", text):
            return sorted(set(days))
    return None


def on_lines(found, pattern, kinds=()):
    """(line, whole text) for lines that hold a pattern."""
    seen = {}
    for item in found["binds"]:
        if not kinds or set(kinds) & set(item["kinds"]):
            seen[item["line"]] = f"{seen.get(item['line'], '')} {item['text']}".strip()
    return [(line, text) for line, text in seen.items() if re.search(pattern, fold(text), re.I)]


def who_said(found, line, text):
    """The name in front of 'suggests', before a colon, or in the From line of an email."""
    match = re.search(r"^[-*• ]*" + PERSON + r"(?: \([^)]{2,40}\))?(?:, [^:]{3,30})?(?::| (?:told|promised|said|says|suggest|propos|want|think|اقترح))", text)
    if match and match.group(1) not in ("We", "I", "An", "The", "It"):
        return clean_person(match.group(1))
    sender = found.get("senders", {}).get(line.rpartition(":")[0])
    return sender or ""


def clean_person(text):
    text = re.sub(r"\b(?:signs?|approves?|must|may|before)\b.*$", "", text).strip(" -*•'’")
    return text[:1].upper() + text[1:]


def tax_rate(found):
    for item in found["amounts"]:
        if item["unit"] == "share" and re.search(r"vat|tax|ضريب", fold(item["about"]), re.I) and not re.search(r"discount|off|خصم", fold(item["about"]), re.I):
            return f"={item['id']}"
    return None


def budget_of(found):
    for item in found["amounts"]:
        if item["money"] and re.search(r"budget|ميزاني", fold(item["about"]), re.I):
            return item
    return None


def names_item(text, title, notes=()):
    """Where a sentence names this row, by its code or by the longer words of its title. None when it does not."""
    plain = fold(text).lower()
    if is_code(title):
        match = re.search(rf"(?<!\w){re.escape(fold(title).lower())}(?!\w)", plain)
        if match:
            return match.start()
    for words in ([] if is_code(title) else [title]) + [note for note in notes[:1]]:
        long = re.findall(r"\w{4,}", fold(words).lower())
        spots = [re.search(rf"\b{re.escape(w.rstrip('s'))}", plain) for w in long]
        if long and all(spots):
            return min(spot.start() for spot in spots)
    return None


def needed_items(found, rows, title):
    """Rows that a sentence such as 'R4 needs R5 first' puts before this one."""
    needs = []
    for text in found["lines"].values():
        verb = re.search(r"\bneeds?\b|\brequires?\b|\bdepends on\b|يحتاج|محتاج", fold(text), re.I)
        mine = next((names_item(text, row["title"], row["notes"]) for row in rows if row["title"] == title), None)
        if verb and mine is not None and mine < verb.start():
            end = re.search(r"[.;]", text[verb.end():])
            tail = text[verb.end():verb.end() + end.start()] if end else text[verb.end():]
            needs += [row["title"] for row in rows if row["title"] != title and names_item(tail, row["title"], row["notes"]) is not None]
    return list(dict.fromkeys(needs))


# ---------- dates ----------

def words_for(day, hour=""):
    return f"{DAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1].capitalize()} {day.year}" + (f", {hour}" if hour else "")


def hour_in(text):
    match = re.search(r"(?:until|by|before|حتي|الساعه) (?:الساعه )?(\d{1,2})[:.](\d\d)", fold(text).lower())
    return f"{int(match.group(1)):02d}:{match.group(2)}" if match else ""


def find_meeting(found):
    """(date, hour, line) of the meeting that decides, or None."""
    for line, text in on_lines(found, r"decid|meet|committee|council|board|اجتماع|لجنه|مجلس|قرار", ("meeting",)):
        day = next((d for d in found["dates"] if d["line"] == line), None)
        if day:
            hour = re.search(r"(?:at |الساعه )(\d{1,2}):(\d\d)", fold(found["lines"].get(line, text)))
            return day["date"], f"{int(hour.group(1)):02d}:{hour.group(2)}" if hour else "", line
    return None


def open_days(found):
    """(closed weekdays, closed dates, where that is said)."""
    weekend = closed_weekdays(found)
    dates = {d["date"] for d in found["dates"] for b in found["binds"] if b["line"] == d["line"]
             and re.search(r"\bclosed\b|(?:public|bank|official) holiday|عطله|اجاز", fold(b["text"]), re.I)}
    return weekend, dates


def find_deadlines(found):
    """Each rule about an answer, an order, or a notice, with its real last safe moment."""
    weekend, closed = open_days(found)
    is_open = lambda day: day.weekday() not in (weekend or ()) and day not in closed  # noqa: E731
    meeting, rows = find_meeting(found), []
    notices = " ".join(fold(b["text"]).lower() for b in found["binds"] if "notice" in b["kinds"])
    for line, part in on_lines(found, ".", ("notice", "silence")):
        text = found["lines"].get(line, part)
        plain = fold(text).lower()
        dates = [d["date"] for d in found["dates"] if d["line"] == line]
        days = next((a for a in found["amounts"] if a["line"] == line and re.match(r"(?:working|business|calendar)\b|day|يوم", a["unit"])), None)
        end = dates[0] if dates else None
        if days and not dates:
            named = re.search(r"before (?:the )?([a-z]+)", plain)
            event = next((d["date"] for d in found["dates"] if named and named.group(1) in fold(d["text"]).lower() and d["line"] != line), None)
            if event is None:
                rows.append({"line": line, "text": text, "rule": f"{show(days['value'])} days, but the files give no clear date to count from. Work it out"})
                continue
            end, count = event, int(days["value"])
            if re.search(r"(?:working|business) days|ايام عمل", plain):
                while count > 0:
                    end -= timedelta(days=1)
                    count -= is_open(end)
            else:
                end -= timedelta(days=count)
        elif end is None:
            continue
        elif re.search(r"\bbefore\b|قبل", plain) and not days:
            end -= timedelta(days=1)
        safe = end
        while not is_open(safe):
            safe -= timedelta(days=1)
        rows.append({"line": line, "text": text, "end": end, "safe": safe, "moved": safe != end, "hour": hour_in(text) or hour_in(notices),
                     "received": bool(re.search(r"receiv|arriv|reach(?:es)? us|must have|استلام|يصل|وصل", plain + notices)),
                     "early": bool(meeting and safe < meeting[0]),
                     "written": bool(re.search(r"writ|notice|signed order|order|confirm|كتاب|اخطار|اشعار|طلب|تاكيد", plain))})
    return rows


# ---------- people and money ----------

def find_signers(found):
    """[(name, amount or None for no limit, line)] from sentences about signing."""
    signers = {}
    for item in found["binds"]:
        if "sign" not in item["kinds"]:
            continue
        text = item["text"]
        match = re.search(PERSON + r" (?:may|can) (?:sign|approve|spend)[^.;]*?up to", text) or re.search(PERSON + r" (?:توقع|يوقع|تمضي|يمضي) لحد", text)
        if match:
            spot = next((a for a in found["amounts"] if a["line"] == item["line"] and a["money"]), None)
            signers[clean_person(match.group(1))] = (spot, item["line"])
            continue
        match = re.search(r"(?:[Aa]bove|[Oo]ver|[Bb]eyond) (?:that|this|it)[^,.]{0,20},? " + PERSON + r"(?: signs?| approves?| must|[.,]|$)", text) or re.search(
            PERSON + r" signs (?:above|anything above|everything above)", text) or re.search(r"فوق كده " + PERSON, text) or re.search(
            r"(?:must be|be) (?:signed|approved) by " + PERSON, text)
        if match:
            signers.setdefault(clean_person(match.group(1)), (None, item["line"]))
    return [(name, spot, line) for name, (spot, line) in signers.items()]


def paid_already(found):
    for item in found["amounts"]:
        if item["money"] and re.search(r"(?:paid so far|already paid|paid|دفعنا|مدفوع)\D{0,12}" + re.escape(item["shown"]), fold(item["about"]), re.I):
            return item
    return None


def rate_of(found):
    ref = tax_rate(found)
    return next((a["value"] for a in found["amounts"] if ref and a["id"] == ref.lstrip("=")), None)


def both_ways(item, rate):
    """'46,000 EGP without tax, 52,440 with it'."""
    text = f"{show(item['value'])} {item['unit']}"
    if not rate or item["tax"] not in ("with", "without"):
        return text + (", tax not said" if item["tax"] == "?" and rate else (f" {item['tax']} tax" if item["tax"] in ("with", "without") else ""))
    if item["tax"] == "without":
        return f"{text} without tax, {show(item['value'] * (1 + rate))} with it"
    return f"{text} with tax, {show(item['value'] / (1 + rate))} without it"


# ---------- estimates and tables ----------

def other_estimates(found):
    """[(title, column, table value, other value, line)] where a sentence gives another number than the table."""
    seen = []
    for row in found["rows"]:
        for cell in found["amounts"][row["first"]:row["first"] + row["count"]]:
            head = cell["about"].partition(": ")[2]
            for source, text in found["lines"].items():
                if names_item(text, row["title"], row["notes"]) is None or re.search(r"penalt|\bfine\b|budget|up to", fold(text), re.I):
                    continue
                for item in found["amounts"]:
                    word = item["unit"].partition("/")[0].rstrip("s")
                    same = item["money"] == cell["money"] if cell["money"] else word and word in fold(head).lower()
                    if item["line"] == source and same and item["value"] != cell["value"]:
                        seen.append((row["title"], head, cell["value"], item["value"], source))
    return seen


def main_table(found):
    """(file, rows) of the largest table whose rows have two numbers or more."""
    files = Counter(row["file"] for row in found["rows"] if row["count"] > 1)
    if not files or files.most_common(1)[0][1] < 3:
        return None, []
    name = files.most_common(1)[0][0]
    return name, [row for row in found["rows"] if row["file"] == name]


def rank_file(found):
    """A file for compare.py rank, filled from the table and the sentences, and what still has to be checked in it."""
    name, rows = main_table(found)
    if not rows:
        return None, []
    items, capacity, notes, unit = {}, {}, [], "point"
    others = {(title, head): value for title, head, _, value, _ in other_estimates(found)}
    for row in rows:
        cells = {a["about"].partition(": ")[2]: a for a in found["amounts"][row["first"]:row["first"] + row["count"]]}
        worth = next((h for h in cells if WORTH_HEAD.search(h)), None) or next((h for h, a in cells.items() if a["money"] and not COST_HEAD.search(h)), None)
        title = row["title"]
        lines = [(s, t) for s, t in found["lines"].items() if names_item(t, title, row["notes"]) is not None]
        must = next(((s, t) for s, t in lines if MUST.search(fold(t)) and not re.search(r"penalt|\bor pay|غرام", fold(t), re.I)), None)
        item = {"_what": "; ".join(row["notes"])[:120], "value": number(cells[worth]["value"]) if worth else None, "must": bool(must),
                "needs": needed_items(found, rows, title)}
        if must:
            notes.append(f"{title} is marked as a must, because of {must[0]}: {must[1][:110]}")
        for head, cell in cells.items():
            if head == worth or cell["unit"] == "share":
                continue
            other = others.get((title, head))
            item[head] = number(cell["value"]) if other is None or other < cell["value"] else {
                "base": number(cell["value"]), "low": number(cell["value"]), "high": number(other)}
            if head not in capacity:
                capacity[head] = limit_of(found, head, rows, notes)
        items[title] = item
        unit = worth or unit
    return {"kind": "rank", "decision": f"From {name}", "value": {"unit": unit}, "capacity": {h: {"have": v} for h, v in capacity.items()},
            "items": items, "shared": []}, notes


def number(value):
    return int(value) if value.denominator == 1 else float(value)


def limit_of(found, head, rows, notes):
    """The limit that a sentence gives for a column, or null with the numbers that could be it."""
    budget = budget_of(found)
    if budget and COST_HEAD.search(head):
        return number(budget["value"])
    words = [w.rstrip("s") for w in re.findall(r"\w{3,}", fold(head).lower())]
    fit = [a for a in found["amounts"] if a["line"] in found["lines"] and a["unit"] != "share" and not a["money"]
           and words and all(w in fold(found["lines"][a["line"]]).lower() for w in words)
           and all(names_item(found["lines"][a["line"]], row["title"], row["notes"]) is None for row in rows)]
    if len(fit) == 1 and "/" not in fit[0]["unit"]:
        return number(fit[0]["value"])
    where = "; ".join(f"{show(a['value'])} {a['unit']} ({a['line']})" for a in fit) or "no sentence gives it"
    notes.append(f"write the limit for '{head}' in place of null: {where}")
    return None


# ---------- part A of the sheet ----------

def dates_text(found, deadlines):
    weekend, closed = open_days(found)
    meeting, lines = find_meeting(found), []
    for row in deadlines:
        if "safe" not in row:
            lines.append(f"- {row['line']}: {row['text'][:200]}\n  {row['rule']}")
            continue
        text = f"LAST SAFE MOMENT: {words_for(row['safe'], row['hour'])}, " + ("in their hands" if row["received"] else "sent")
        text += f". The rule itself ends on {words_for(row['end'])}, a closed day" if row["moved"] else ""
        text += f". This is BEFORE the deciding meeting on {words_for(*meeting[:2])}" if row["early"] else ""
        lines.append(f"- {row['line']}: {row['text'][:220]}\n  {text}")
    for line, text in on_lines(found, ".", ("test",)):  # a thing on loan is free until a day, and has to be back before it
        day = next((d["date"] for d in found["dates"] if d["line"] == line), None)
        whole = found["lines"].get(line, text)
        if day and re.search(r"loan|\blen[dt]|borrow|back (?:on|by)|free until|ترجع|مستعار", fold(whole), re.I):
            back = day - timedelta(days=1)
            while back.weekday() in (weekend or ()) or back in closed:
                back -= timedelta(days=1)
            lines.append(f"- {line}: {whole[:200]}\n  A TEST HAS TO END, and the thing has to be back, by {words_for(back)}")
    if meeting:
        lines.append(f"- {meeting[2]}: the deciding meeting is on {words_for(*meeting[:2])}")
    shown = {line.split(": ")[0].removeprefix("- ") for line in lines} | {row["line"] for row in deadlines} | ({meeting[2]} if meeting else set())
    lines += [f"- {d['line']}: {words_for(d['date'])}{' (' + d['note'] + ')' if d['note'] else ''}: {d['text'][:110]}"
              for d in found["dates"] if d["line"] not in shown or "FILE SAYS" in d["note"]][:12]
    names = ", ".join([DAYS[i] for i in weekend or []] + sorted(words_for(d) for d in closed))
    lines.append(f"- Closed days used here: {names}" if names else "- The files name no closed days. Check them before you trust a deadline")
    return lines


def money_text(found):
    """Amounts in sentences, on both tax bases. Table rows stay in their table."""
    rate, paid, budget = rate_of(found), paid_already(found), budget_of(found)
    lines, by_line = [f"- Tax rate in the files: {show(rate * 100)}%"] if rate else [], {}
    for item in found["amounts"]:
        if item["money"] and item["line"] in found["lines"]:
            mark = " (ALREADY PAID: leave it out of every sum and every break-even)" if item is paid else (" (THE BUDGET)" if item is budget else "")
            by_line.setdefault(item["line"], []).append(both_ways(item, rate) + mark)
    for line, amounts in list(by_line.items())[:24]:
        lines.append(f"- {line}: {found['lines'][line][:240]}")
        if rate or "ALREADY" in amounts[0] or "BUDGET" in amounts[0]:
            lines.append(f"  {'; '.join(amounts)}")
    return lines


def sentences_text(found, used):
    """Binding sentences, each once under its most useful heading, with the whole line for context."""
    lines, seen = [], set(used) | {a["line"] for a in found["amounts"] if a["money"] and a["line"] in found["lines"] and not {
        k for b in found["binds"] if b["line"] == a["line"] for k in b["kinds"]} & {"silence", "promise", "notice", "shared", "forbid", "must"}}
    for kind, head in GROUPS:
        rows = [(b["line"], found["lines"].get(b["line"], b["text"])) for b in found["binds"] if kind in b["kinds"] and b["line"] not in seen
                and not b["text"].startswith(("|", "#"))]
        rows = list(dict.fromkeys(rows))
        if rows:
            lines.append(head)
            lines += [f"- {line}: {text[:260]}" for line, text in rows[:8]]
            seen |= {line for line, _ in rows}
    rest = [(line, text) for line, text in found["lines"].items() if line not in seen and len(text.split()) > 3]
    if rest and len(rest) <= 30:
        lines += ["OTHER LINES OF THE FILES", *(f"- {line}: {text[:200]}" for line, text in rest)]
    elif rest:
        lines.append(f"{len(rest)} other lines of the files are not listed here. Read them in the files")
    return lines
