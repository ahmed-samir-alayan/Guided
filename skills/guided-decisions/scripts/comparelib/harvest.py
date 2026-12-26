# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Read the files of a case and pull out amounts, dates, and the sentences that bind somebody."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of decide.py. Run: decide.py --help")
    raise SystemExit(0)

from datetime import date, timedelta
from email import message_from_string, policy
from fractions import Fraction
import html
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ElementTree
import zipfile

from comparelib.reading import InputError

MAX_FILES, MAX_BYTES, MAX_LINES = 80, 2_000_000, 6000
TEXT = {".md", ".txt", ".csv", ".tsv", ".eml", ".html", ".htm", ".json", ".yaml", ".yml", ".log", ""}
OFFICE = {".docx", ".xlsx"}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAYS_AR = ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
          "december")
MONTHS_AR = ("يناير", "فبراير", "مارس", "ابريل", "مايو", "يونيو", "يوليو", "اغسطس", "سبتمبر", "اكتوبر", "نوفمبر", "ديسمبر")
CURRENCY = {"$": "USD", "€": "EUR", "£": "GBP", "usd": "USD", "eur": "EUR", "gbp": "GBP", "egp": "EGP", "sar": "SAR",
            "aed": "AED", "jod": "JOD", "kwd": "KWD", "qar": "QAR", "mad": "MAD", "le": "EGP", "dollars": "USD", "dollar": "USD",
            "euros": "EUR", "euro": "EUR", "pounds": "GBP", "chf": "CHF", "try": "TRY", "inr": "INR", "جنيه": "EGP",
            "دولار": "USD", "يورو": "EUR", "ريال": "SAR", "درهم": "AED", "دينار": "JOD"}
SCALE = {"k": 1000, "thousand": 1000, "million": 10 ** 6, "الف": 1000, "الاف": 1000, "مليون": 10 ** 6}
PERIODS = {"hour": "hour", "day": "day", "week": "week", "month": "month", "quarter": "quarter", "year": "year",
           "daily": "day", "weekly": "week", "monthly": "month", "yearly": "year", "annually": "year", "ساعه": "hour",
           "يوم": "day", "يوميا": "day", "اسبوع": "week", "اسبوعيا": "week", "شهر": "month", "شهريا": "month", "سنه": "year",
           "سنويا": "year"}
BINDS = {
    "sign": r"\bapprov|\bsign(?:s|ed|ing|ature)?\b|authori[sz]|\bmay spend|\balone\b|countersign|يوافق|موافق|توقيع|[يت]وقع|[يت]مضي|اعتماد|صلاحي",
    "notice": r"\bnotice|terminat|\bcancel|withdraw|in writing|\bwritten\b|\breceiv|registered|اخطار|اشعار|انهاء|فسخ|الغاء|استلام|كتابي",
    "silence": r"\bdeemed|automatic|\brenew|no (?:reply|answer|objection|response)|\bunless\b|silence|tacit|counts as accept|\blapse|\bexpire|valid until|(?:hold|held|keep)s? (?:its|the|this|their) (?:price|offer)|ملغي|ينتهي العرض|ساري حتي|يعتبر|تلقائي|يتجدد|عدم الرد|سكوت",
    "promise": r"promis|\btold (?:the|our|them|all)|announc|assured|confirmed to|committed to|we said|already (?:sold|booked)|وعد|بلغنا|اعلنا|اكدنا|قلنا ل",
    "forbid": r"must not|may not|cannot|can't|not allowed|forbid|prohibit|only if|no more than|at most|not before|ممنوع|لا يجوز|غير مسموح|مينفعش|بحد اقصي",
    "needs": r"\bneeds?\b|\brequires?\b|depends on|\bbefore we can\b|يحتاج|محتاج|قبل ما",
    "must": r"\bmust\b|\bshall\b|\brequire[sd]?\b|by law|\blaw\b|legal|licen[cs]e|permit\b|يجب|لازم|قانون|الزامي|ترخيص",
    "tax": r"\bvat\b|\btax|\bnet of|\bgross\b|ضريب",
    "cost": r"deposit|instal?ment|refund|penalt|\bexit (?:fee|charge)|\bfee|install|deliver|balance|already paid|\bpaid\b|دفعه|مقدم|استرداد|غرام|تركيب|رسوم|توصيل|مدفوع",
    "discount": r"discount|%\s*off|rebate|خصم",
    "average": r"\baverage|\bavg\b|\bmean\b|\bmedian|typical|promotion|campaign|special (?:week|offer)|one-off|festival|\bholiday\b|double orders|\bunusual|ramadan|رمضان|عيد |متوسط|عرض خاص|موسم",
    "test": r"\btrial|\bpilot|(?<![.@\w])test(?:s|ed|ing)?\b|\bborrow|\blen[dt]s?\b|on loan|be back (?:on|by)|due back|\breturn (?:it|them|the)|تجرب|نجرب|مستعار|ترجع لل|استعار",
    "hours": r"\bclosed\b|(?:public|bank|official|on) holiday|weekend|working day|office hours|business day|open(?:s)? (?:from|until|at)|(?:sun|mon|tues|wednes|thurs|fri|satur)day (?:to|-|through|until) \w+day|(?:السبت|الاحد|الاثنين) (?:الي|ل)|عطله|اجازه|اجازتنا|يوم عمل|ايام العمل|مواعيد العمل",
    "meeting": r"\bmeeting|\bmeets\b|committee|\bboard\b|\bcouncil\b|\bdecides? on\b|\bdecided (?:on|at)\b|اجتماع|لجنه|مجلس",
    "high": r"could (?:take|need|cost|reach)|(?:may|might) (?:take|need|cost|reach)|worst case|at worst|overr[au]n|longer than|harder than|"
            r"more than planned|ممكن (?:ياخد|يوصل|يحتاج)|قد (?:يستغرق|يصل|يحتاج)|اسوا",
    "shared": r"\bshar(?:e|es|ed|ing)\b|\bboth\b|same (?:machine|team|training|room|licen[cs]e|van|part)|also (?:be )?(?:covers?|serves?|used?)\b|re-?use|مشترك|الاتنين|يخدم",
    "claim": r"\b(?:cheapest|lowest|fastest|biggest|always|obviously|clearly|everybody|everyone|no-brainer|guaranteed)\b|already paid|throw (?:it|that) away|"
             r"\b(?:twice|half) (?:as|the)\b|الارخص|اكيد|دفعنا|نرمي|كلنا",
    "sent": r"\bpropos|\bsuggest|\bmy plan|\bour plan|\bwe should|\bI want\b|\beveryone wants\b|\bwants? (?:us|to (?:buy|sign|start|finish|stop|take|keep))\b|\blet'?s\b|finish it|\bstop it\b|خلينا|نكمل|نوقف|اقتراح|اقترح|عرض سعر|خطه",
}
LINKS = {"to", "the", "of", "and", "or", "if", "we", "on", "in", "for", "at", "is", "are", "from", "until", "الي", "من", "في", "و"}
NUMBER = re.compile(r"(?<![\w./-])(\d[\d,]*(?:\.\d+)?)(?![\d])")
SKIP_BEFORE = re.compile(r"(?:clause|section|article|item|no\.?|number|page|ref\.?|room|floor|invoice|contract|version|phone|"
                         r"tel|بند|ماده|رقم|صفحه)\s*#?\s*$", re.I)


# ---------- text ----------

def fold(text):
    """Lower case, plain digits, and one form for each Arabic letter family, keeping every position usable for search."""
    kept = "".join(char for char in text if unicodedata.category(char) not in {"Mn", "Cf"})
    digits = "".join(str(unicodedata.digit(char)) if char.isdigit() and not char.isascii()
                     and unicodedata.digit(char, None) is not None else char for char in kept)
    return digits.translate(str.maketrans({"٬": ",", "٫": ".", "’": "'", "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
                                           "\u00a0": " ", "\u202f": " "}))


def office_lines(path):
    """Paragraphs and table rows of a Word file, or the rows of each sheet of a workbook."""
    with zipfile.ZipFile(path) as box:
        if sum(info.file_size for info in box.infolist()) > 20 * MAX_BYTES:
            raise ValueError("too large when opened")

        def tree(name):
            raw = box.read(name)
            if b"<!DOCTYPE" in raw[:2000] or b"<!ENTITY" in raw[:2000]:
                raise ValueError("unexpected markup")
            return ElementTree.fromstring(raw)

        plain = lambda node: "".join(part.text or "" for part in node.iter() if part.tag.endswith("}t"))  # noqa: E731
        if path.suffix.lower() == ".docx":
            body = next(node for node in tree("word/document.xml").iter() if node.tag.endswith("}body"))
            for block in body:
                if block.tag.endswith("}tbl"):
                    for row in (n for n in block.iter() if n.tag.endswith("}tr")):
                        yield "| " + " | ".join(plain(cell) for cell in row if cell.tag.endswith("}tc")) + " |"
                else:
                    yield plain(block)
            return
        names = box.namelist()
        shared = [plain(node) for node in tree("xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in names else []
        for name in sorted(n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)):
            for row in (n for n in tree(name).iter() if n.tag.endswith("}row")):
                cells = []
                for cell in (n for n in row if n.tag.endswith("}c")):
                    value = next((n.text or "" for n in cell if n.tag.endswith("}v")), plain(cell))
                    cells.append(shared[int(value)] if cell.get("t") == "s" and value.isdigit() else value)
                yield "| " + " | ".join(cells) + " |"
            yield ""


def file_lines(path):
    if path.suffix.lower() in OFFICE:
        return list(office_lines(path))
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if path.suffix.lower() == ".eml":
        mail = message_from_string(text, policy=policy.default)
        body = mail.get_body(preferencelist=("plain", "html"))
        head = "\n".join(f"{name}: {mail[name]}" for name in ("From", "To", "Date", "Subject") if mail[name])
        text = head + "\n\n" + (body.get_content() if body else "")
    if path.suffix.lower() in {".html", ".htm"} or path.suffix.lower() == ".eml" and "<html" in text.lower():
        text = html.unescape(re.sub(r"<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>", " ", text, flags=re.S | re.I))
    if path.suffix.lower() in {".csv", ".tsv"}:
        mark = "\t" if path.suffix.lower() == ".tsv" else (";" if text.count(";") > text.count(",") else ",")
        import csv
        return ["| " + " | ".join(row) + " |" for row in csv.reader(text.splitlines(), delimiter=mark)]
    return text.splitlines()


def gather(paths):
    """Return ({name: lines}, [files that could not be read])."""
    found, missed = {}, []
    for given in paths:
        given = Path(given)
        if not given.exists():
            raise InputError(f"--files: '{given.name}' was not found")
        base = given if given.is_dir() else given.parent
        for path in sorted(given.rglob("*")) if given.is_dir() else [given]:
            short = path.relative_to(base)
            if path.is_dir() or path.is_symlink() or any(part.startswith((".", "__")) for part in short.parts):
                continue
            name = short.as_posix()
            if path.suffix.lower() not in TEXT | OFFICE or path.stat().st_size > MAX_BYTES:
                missed.append(name)
                continue
            try:
                lines = [" ".join(line.split()) if "|" not in line else line.strip() for line in file_lines(path)]
            except (OSError, ValueError, KeyError, IndexError, StopIteration, zipfile.BadZipFile, ElementTree.ParseError):
                missed.append(name)
                continue
            found[name] = lines
            if len(found) > MAX_FILES or sum(map(len, found.values())) > MAX_LINES:
                raise InputError(f"--files: more than {MAX_FILES} files or {MAX_LINES} lines. Give only the files of this case")
    if not found:
        raise InputError("--files: no readable text file there")
    return found, missed


# ---------- dates ----------

def month_of(word):
    word = word.lower().rstrip(".")
    for names in (MONTHS, MONTHS_AR):
        for index, name in enumerate(names, start=1):
            if word == name or (names is MONTHS and len(word) >= 3 and name.startswith(word)):
                return index
    return None


def make_date(year, month, day):
    try:
        return date(year, month, day)
    except ValueError:
        return None


DATE_FORMS = (
    ("ymd", re.compile(r"\b(20\d\d)-(\d{1,2})-(\d{1,2})\b")),
    ("dmy", re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](20\d\d)\b")),
    ("dMy", re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?(?: of)? ([a-z]{3,9}|[\u0600-\u06ff]{4,7})\.?,?(?: (20\d\d))?\b", re.I)),
    ("Mdy", re.compile(r"\b([a-z]{3,9})\.? (\d{1,2})(?:st|nd|rd|th)?\b(?!:)(?:,? (20\d\d))?", re.I)),
)


def dates_in(text, today):
    """Yield (start, end, date, note) for every date. A missing year becomes the next such date."""
    taken = []
    for form, pattern in DATE_FORMS:
        for match in pattern.finditer(text):
            if any(match.start() < end and start < match.end() for start, end in taken):
                continue
            a, b, c = match.groups()
            note = ""
            if form == "ymd":
                found = make_date(int(a), int(b), int(c))
            elif form == "dmy":
                found = make_date(int(c), int(b), int(a))
                note = "read as day/month" if int(a) <= 12 and a != b else ""
            else:
                month = month_of(b if form == "dMy" else a)
                day = int(a if form == "dMy" else b)
                if month is None:
                    continue
                found = make_date(int(c), month, day) if c else make_date(today.year, month, day)
                if found and not c:
                    if found < today - timedelta(days=183):
                        found = make_date(today.year + 1, month, day) or found
                    elif found > today + timedelta(days=183):
                        found = make_date(today.year - 1, month, day) or found
                    note = "year not written"
            if found:
                taken.append((match.start(), match.end()))
                yield match.start(), match.end(), found, note


def said_weekday(text, start, end):
    """A weekday written right beside a date, as its number."""
    near = text[max(0, start - 14):start] + " " + text[end:end + 14]
    for index, (name, arabic) in enumerate(zip(DAYS, map(fold, DAYS_AR))):
        if re.search(rf"\b{name[:3]}(?:{name[3:]})?\b", near, re.I) or arabic in near:
            return index
    return None


# ---------- amounts ----------

def tax_word(text):
    low = text.lower()
    if re.search(r"(?:excl\w*|without|before|plus|\+|not includ\w*|do(?:es)? not include|ex|net of)\W{0,3}(?:\d+%\W*)?(?:the )?(?:vat|tax)|"
                 r"(?:vat|tax)\w* (?:not included|excluded|extra|is added)|غير شامل|بدون (?:ال)?ضريب|قبل (?:ال)?ضريب", low):
        return "without"
    if re.search(r"(?:incl\w*|with|after) (?:the |all |\d+% )?(?:vat|tax)|(?:vat|tax)\w* (?:is )?included|شامل|بعد (?:ال)?ضريب", low):
        return "with"
    return "?"


def unit_after(text, end, start):
    """(currency, unit words, period, end of what was read) around one number."""
    before, after = text[max(0, start - 6):start], text[end:end + 60]
    money = ""
    match = re.search(r"([$€£]|\b[A-Za-z]{2,3})\s?$", before)
    if match and match.group(1).lower() in CURRENCY:
        money = CURRENCY[match.group(1).lower()]
    scale, rest = 1, after
    match = re.match(r"\s?(k|thousand|million|الف|الاف|مليون)\b", rest, re.I)
    if match:
        scale, rest = SCALE[match.group(1).lower()], rest[match.end():]
    match = re.match(r"\s?([$€£]|[A-Za-z\u0600-\u06ff]+)", rest)
    word = match.group(1) if match else ""
    if word.lower() in CURRENCY or word.lower().removesuffix("ا") in CURRENCY:
        money, rest = CURRENCY.get(word.lower()) or CURRENCY[word.lower().removesuffix("ا")], rest[match.end():]
        word = ""
    period = ""
    match = re.match(r"[^.;,|]{0,28}?(?:\bper |\ba |\ban |\bevery |\beach |/ ?|في ال|كل |بال)([a-z\u0600-\u06ff]+)", rest, re.I) or re.match(
        r"[^.;,|]{0,18}?\b(daily|weekly|monthly|yearly|annually|يوميا|اسبوعيا|شهريا|سنويا)\b", rest, re.I)
    if match:
        token = match.group(1).lower()
        period = PERIODS.get(token) or PERIODS.get(token.rstrip("s")) or (
            token if len(token) > 2 and re.search(r"(?:per |/ ?)\S+$", match.group()) else "")
    return money, word, period, scale


def amounts_in(text, source, tax_default, taken):
    """Yield every amount, percentage, or counted thing in one line of prose."""
    for match in NUMBER.finditer(text):
        start, end = match.span(1)
        if any(start < b and a < end for a, b in taken) or SKIP_BEFORE.search(text[max(0, start - 14):start]):
            continue
        if re.match(r":\d\d|\s?(?:am|pm)\b", text[end:end + 4], re.I) or re.search(r"\d:$", text[max(0, start - 3):start]):
            continue
        if not text[:start].strip() and re.match(r"\d+(?:\.\d+)+\s", text[start:]):
            continue  # the number of a clause
        value = Fraction(match.group(1).replace(",", "").rstrip("."))
        if re.match(r"\s?(?:%|percent\b|في الميه|٪)", text[end:end + 9]):
            yield {"value": value / 100, "shown": f"{match.group(1)}%", "money": "", "unit": "share", "tax": "", "line": source}
            continue
        money, word, period, scale = unit_after(text, end, start)
        if not money and (not word or word.lower() in LINKS or 1990 <= value <= 2100 and "," not in match.group(1)):
            continue
        flag = ""
        if money:
            near = tax_word(re.split(r"[;.,](?:\s|$)", text[end:end + 60])[0])
            flag = near if near != "?" else tax_default
        unit = "/".join(filter(None, [money or word.lower(), period if period != word.lower() else ""]))
        yield {"value": value * scale, "shown": match.group(1), "money": money, "unit": unit, "tax": flag, "line": source}


def is_number(cell):
    return re.fullmatch(r"[^\d\w]*(?:[A-Za-z]{3} ?)?\d[\d,]*(?:\.\d+)?\s?(?:%|k|[A-Za-z]{3}|جنيه)?[^\d\w]*", cell.strip()) is not None


def table_amounts(cells, heads, source, tax_default):
    """Amounts of one table row, named by the row and the column."""
    title = next((cell for cell in cells if re.search(r"[^\W\d]", cell) and not is_number(cell)), "")
    beside = next((PERIODS[c] for c in (fold(cell).lower().removeprefix("per ").strip() for cell in cells) if c in PERIODS), "")
    for index, cell in enumerate(cells):
        plain = fold(cell)
        head = heads[index] if index < len(heads) else ""
        if not is_number(plain) or not head:
            continue
        match = NUMBER.search(plain)
        value = Fraction(match.group(1).replace(",", ""))
        money, word, _, scale = unit_after(plain, match.end(1), match.start(1))
        around = fold(head)
        money = money or next((CURRENCY[w] for w in re.findall(r"[$€£]|[a-z\u0600-\u06ff]+", around.lower()) if w in CURRENCY), "")
        period = next((PERIODS[w] for w in re.findall(r"[a-z\u0600-\u06ff]+", around.lower().replace("/", " "))
                       if w in PERIODS and re.search(rf"(?:per|a|each|every|/|في ال)\s?{w}|{w}ly", around.lower())), "")
        period = period or (beside if money else "")
        share = "%" in cell or "%" in head
        flag = tax_word(around) if money else ""
        yield {"value": value / 100 if share else value * scale, "shown": cell.strip(), "money": money,
               "unit": "share" if share else "/".join(filter(None, [money or word.lower(), period])),
               "tax": tax_default if flag == "?" else flag, "line": source, "about": f"{title}: {head}".strip(": ")}


# ---------- one pass over everything ----------

def cells_of(line):
    return [cell.strip().strip("*") for cell in line.strip().strip("|").split("|")]


def sentences(line):
    return [part.strip() for part in re.split(r"(?<=[.!?؟;])\s+(?=[^\d\s])", line) if part.strip()]


def harvest(files, today):
    """Return amounts, dates, and binding sentences, each with its file and line."""
    amounts, dates, binds, rows, senders = [], [], [], [], {}
    for name, lines in files.items():
        whole_tax = next((tax_word(fold(line)) for line in lines if re.search(
            r"\b(?:all|prices?|amounts?|figures?)\b.{0,40}\b(?:vat|tax)|(?:الاسعار|كل الاسعار).{0,30}ضريب", fold(line), re.I)), "?")
        heads = []
        for number, line in enumerate(lines, start=1):
            source, plain = f"{name}:{number}", fold(line)
            is_row = plain.startswith("|") and plain.count("|") > 2
            if is_row:
                cells = cells_of(line)
                if all(re.fullmatch(r":?-*:?", cell) for cell in cells):
                    continue
                if not heads:
                    heads = cells if not any(map(is_number, map(fold, cells))) else []
                    if heads:
                        continue
                row = list(table_amounts(cells, heads, source, whole_tax))
                rows.append({"file": name, "line": source, "first": len(amounts), "count": len(row),
                             "title": row[0]["about"].partition(": ")[0] if row else "",
                             "notes": [cell for cell in cells[1:] if cell and not is_number(fold(cell))]})
                amounts += row
                for cell in cells[1:]:
                    if cell and not is_number(fold(cell)):
                        amounts += [{**item, "about": f"{cells[0]}: {near_words(cell, item['shown'])}"}
                                    for item in amounts_in(fold(cell), source, whole_tax, [d[:2] for d in dates_in(fold(cell), today)])]
            else:
                heads = [] if plain else heads
            taken = []
            for start, end, found, note in dates_in(plain, today):
                taken.append((start, end))
                said = said_weekday(plain, start, end)
                if said is not None and said != found.weekday():
                    note = f"THE FILE SAYS {DAYS[said]}"
                dates.append({"date": found, "note": note, "line": source, "text": line})
            if not is_row:
                for item in amounts_in(plain, source, whole_tax, taken):
                    amounts.append({**item, "about": near_words(line, item["shown"]), "text": line[:400]})
            if re.match(r"(?:From|To|Cc|Date|Subject):", line):
                if line.startswith("From:"):
                    senders[name] = re.sub(r"\s*<.*|\S+@\S+", "", line[5:]).strip(' "')
                continue
            for part in ([line] if is_row else sentences(line)):
                kinds = [kind for kind, pattern in BINDS.items() if re.search(pattern, fold(part), re.I)
                         and not (kind in ("sent", "average", "test") and line.startswith("#"))]
                if kinds:
                    binds.append({"kinds": kinds, "line": source, "text": part})
    return {"amounts": [{**item, "id": f"A{i}"} for i, item in enumerate(amounts, start=1)],
            "dates": [{**item, "id": f"D{i}"} for i, item in enumerate(dates, start=1)],
            "binds": [{**item, "id": f"B{i}"} for i, item in enumerate(binds, start=1)],
            "lines": {f"{name}:{number}": line[:400] for name, lines in files.items() for number, line in enumerate(lines, start=1)
                      if line and not line.startswith(("|", "#"))},
            "senders": senders, "numbers": sorted({m.group(1) for lines in files.values() for line in lines for m in NUMBER.finditer(fold(line))}),
            "rows": [row for row in rows if row["title"] and row["count"]]}


def near_words(line, shown):
    plain = fold(line)
    spot = plain.find(shown)
    return line if len(line) <= 90 else ("…" if spot > 45 else "") + line[max(0, spot - 45):spot + 50].strip() + "…"
