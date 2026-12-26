# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Read a draft before it is sent: length, tool talk, untraced numbers, leaks, and promises."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of check.py. Run: check.py draft --help")
    raise SystemExit(0)

from fractions import Fraction
import re
import unicodedata

KINDS = {"quick": 120, "reply": 320, "file": 450, "message": 180}
NUMBER = re.compile(r"(?<![\w.,/-])\d[\d,]*(?:\.\d+)?(?![\w/-])")
YEARS = range(1990, 2101)
SMALL = 31          # days of a month, counts, and list numbers

TOOL_TALK = (r"\w+\.py\b", r"\bJSON\b", r"\bheredoc\b", r"\bstdin\b", r"\bexit code\b", r"\bSKILL\.md\b", r"/tmp/\S*",
             r"\b(?:the|a|my) (?:calculator|script|skill|input file|temp(?:orary)? file)\b", r"\breferences?/\w+",
             r"\bfor the answer\b", r"\bguided[- ]decisions\b", r"الحاسبه", r"السكريبت", r"السكيل")
PROMISES = (
    r"\bwe(?:'ll| will| shall)? (?:accept|agree|approve|confirm|commit|choose|chose|sign|order|buy|pay)\b",
    r"\bwe(?:'re| are) (?:happy|ready|glad|pleased) to (?:accept|sign|go ahead|proceed|move forward|confirm|commit)\b",
    r"\bwe(?:'ve| have) (?:decided|chosen|selected|agreed|accepted|approved)\b", r"\bplease (?:proceed|go ahead)\b",
    r"\b(?:we|i)(?:'d| would) like to (?:accept|go ahead|proceed|sign|order|confirm)\b",
    r"\bi (?:accept|agree|confirm|commit|will sign|'ll sign)\b", r"\bconsider this (?:our|an?) (?:acceptance|order|approval)\b",
    r"\byou are our (?:choice|preferred|first choice)\b", r"\bwe(?:'ll| will| are going to) go with\b",
    r"\b[وف]?(?:هنمضي|هنوقع|سنوقع|سنمضي|نوافق|موافقين|وافقنا|اعتمدنا|اخترناكم|اخترنا عرضكم|نلتزم|هنلتزم|سنلتزم|نوكد الطلب|"
    r"هنمشي معاكم|هنكمل معاكم|هنتعاقد|سنتعاقد|ابداوا التنفيذ)\b")
UNSAID = re.compile(r"(?:\bnot\b|\bn't\b|\bnever\b|\bno\b|\bbefore\b|\bwithout\b|\buntil\b|\bif and when\b|\bwhether\b|"
                    r"\bلا\b|\bلم\b|\bلن\b|\bمش\b|\bقبل ما\b|\bقبل ان\b)[^.!?؟\n]{0,24}$")
# "if we order 100", "what would we pay": a question about a case, not a promise
CASE = re.compile(r"\b(?:if|when|once|should|do|does|would|could|can|must|may|to|that|what|how much|unless|لو|اذا) $")
WILL = re.compile(r"\bwe(?:'ll| will| shall)\b", re.I)
PRESSURE = (r"\bbudget\b", r"\bour (?:limit|ceiling|cap|maximum)\b", r"\bmost we can (?:pay|spend)\b",
            r"\b(?:other|another|competing|cheaper) (?:offers?|quotes?|vendors?|suppliers?|bidders?)\b",
            r"\b(?:running out of time|in a hurry|under pressure|urgent(?:ly)?|as soon as possible|asap)\b",
            r"\bapproved (?:amount|budget|limit)\b", r"\bout of (?:our|the) price range\b", r"ميزاني\w*", r"\bو?السقف\b", r"\bاقصي\b", r"\bحدنا\b", r"عروض? (?:تاني|اخر|ارخص)\w*",
            r"مستعجل\w*", r"\bالوقت ضيق\b", r"\bضروري جدا\b")
# Verbs that only address one woman. The adjectives count only after "you", "if", or at the start of a sentence,
# because "the number is sure" uses the same word.
FEMININE = ("انتي", "ابعتي", "اختاري", "خدي", "تقدري", "اطلبي", "اتصلي", "هتدفعي", "تختاري", "تدفعي", "تاخدي")
FEMININE_IS = ("عايزه", "محتاجه", "شايفه", "متاكده", "محتاره")
MASCULINE_IS = ("عايز", "محتاج", "شايف", "متاكد", "محتار")
SPOKEN_TO = r"(?:^|[.!؟?\n]\s*|\b(?:انت|انتي|لو|طالما|مادام|لانك|كنت|كنتي)\s+)"


def normal(text):
    """Lower case, plain digits and separators, one form for each Arabic letter family."""
    kept = "".join(char for char in unicodedata.normalize("NFKC", text) if unicodedata.category(char) not in {"Mn", "Cf"})
    digits = "".join(str(unicodedata.digit(char)) if char.isdigit() and not char.isascii()
                     and unicodedata.digit(char, None) is not None else char for char in kept)
    swaps = str.maketrans({"٬": ",", "٫": ".", "’": "'", "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"})
    return digits.translate(swaps)


def numbers_in(text):
    return [(match.group(), Fraction(match.group().replace(",", ""))) for match in NUMBER.finditer(text)]


def all_numbers(value):
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float, Fraction)):
        return {Fraction(str(value)) if isinstance(value, float) else Fraction(value)}
    if isinstance(value, str):
        return {number for _, number in numbers_in(value)}
    items = value.values() if isinstance(value, dict) else value
    return set().union(*(all_numbers(item) for item in items)) if items else set()


def traced(text, number, known):
    """True when the number is in the sums, allowing for rounding to the digits shown."""
    places = len(text.partition(".")[2])
    if any(round(item, places) == number for item in known):
        return True
    zeros = len(text.replace(",", "")) - len(text.replace(",", "").rstrip("0"))
    return zeros >= 1 and "." not in text and any(
        abs(item - number) <= Fraction(10 ** zeros, 2) and number >= 100 for item in known)


def secrets(data, to):
    """Names and numbers the other side should not learn, taken from a comparison file."""
    names, numbers, theirs = [], {}, set()
    options = data.get("options")
    for name, fields in (options.items() if isinstance(options, dict) else ()):
        if to and normal(name).casefold() in normal(to).casefold() or to and normal(to).casefold() in normal(name).casefold():
            theirs |= all_numbers(fields)
        else:
            names.append(name)
    inputs, measures = data.get("inputs") or {}, data.get("measures") or {}
    for name, spec in measures.items():
        for kind in ("min", "max"):
            limit = spec.get(kind) if isinstance(spec, dict) else None
            limit = (inputs.get(limit) or {}).get("base") if isinstance(limit, str) else limit
            if isinstance(limit, Fraction):
                numbers[limit] = f"your {kind} for {name}"
    approval = data.get("approval") or {}
    on_file = approval.get("on_file") or {}
    if isinstance(on_file.get("limit"), Fraction):
        numbers[on_file["limit"]] = "the approved limit"
    for rule in approval.get("needed") or []:
        if isinstance(rule.get("up_to"), Fraction):
            numbers[rule["up_to"]] = "an approval level"
    return names, {number: what for number, what in numbers.items() if number not in theirs}


def matches(patterns, text):
    return [(match.group(), match.start()) for pattern in patterns for match in re.finditer(pattern, text, re.I)]


def check_draft(text, kind, known=None, data=None, to="", allow=(), address="unknown", words=None):
    """Return a list of findings, each one line with the fix."""
    plain, found = normal(text), []
    allowed = [normal(word).casefold() for word in allow]
    skip = lambda hit: any(word in hit.casefold() or hit.casefold() in word for word in allowed)  # noqa: E731
    count, top = len(re.findall(r"\S*\w\S*", plain)), words or KINDS[kind]
    if count > top:
        found.append(f"LONG: {count} words, aim for {top}. Cut what the reader did not ask for")
    if kind == "quick" and re.search(r"^\s*(?:#|\||[-*] |\d+\. )", plain, re.M):
        found.append("SHAPE: a quick answer has no heading, table, or list. Write 2 to 4 sentences")
    for hit in dict.fromkeys(hit for hit, _ in matches(TOOL_TALK, plain) if not skip(hit)):
        found.append(f"TOOL TALK: '{hit}'. The reader never sees the tools. Say what was compared or summed")
    if known is not None:
        for shown, number in dict.fromkeys(numbers_in(plain)):
            if number <= SMALL and number.denominator == 1 or number in YEARS or traced(shown, number, known):
                continue
            found.append(f"NUMBER: {shown} is not in the sums. Work it out with compare.py, quote its source, or drop it")
    if kind == "message":
        found += check_message(plain, data, to, skip)
    elif re.search(r"[\u0600-\u06ff]", plain):
        said = {word: rf"\b[وف]?{word}\b" for word in FEMININE if address != "f"}
        said.update({word: rf"{SPOKEN_TO}{word}\b" for word in (*FEMININE_IS, *MASCULINE_IS)
                     if not (address == "f" and word in FEMININE_IS or address == "m" and word in MASCULINE_IS)})
        for word, pattern in said.items():
            if re.search(pattern, plain) and not skip(word):
                found.append(f"ADDRESS: '{word}' gives the reader a gender. Follow the user's own words about themselves, "
                             "or use a neutral form")
    return found


def check_message(plain, data, to, skip):
    found = []
    for hit, start in matches(PROMISES, plain):
        before = plain[:start].casefold()
        asked = CASE.search(before) and not WILL.search(hit)
        if not skip(hit) and not asked and not UNSAID.search(before):
            found.append(f"PROMISE: '{hit}'. Ask or propose. Only the user can accept, sign, or commit")
    for hit in dict.fromkeys(hit for hit, _ in matches(PRESSURE, plain) if not skip(hit)):
        found.append(f"LEAK: '{hit}' tells the other side about your limits, choices, or time. Take it out")
    if data:
        names, numbers = secrets(data, to)
        for name in names:
            if len(name) > 2 and normal(name).casefold() in plain.casefold() and not skip(normal(name)):
                found.append(f"LEAK: '{name}' is another option. Do not name it")
        for shown, number in dict.fromkeys(numbers_in(plain)):
            if number in numbers and not skip(shown):
                found.append(f"LEAK: {shown} is {numbers[number]}. Take it out")
    return found
