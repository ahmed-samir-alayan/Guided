#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Find every place that depends on a set of values, then prove none was missed.

Give the values that already exist, for example the statuses of an order or the
roles of an app. Before the edit it lists each place that reads them, by kind.
After the edit, --added names the new value and it lists the places that still
do not handle it. It reads text with simple rules. It never writes a file, runs
project code, or uses the network.
"""

import argparse
import difflib
import fnmatch
import json
import os
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scout  # noqa: E402

STYLE = {".css", ".scss", ".sass", ".less", ".styl"}
DATA = {".json", ".arb", ".strings", ".po", ".yml", ".yaml", ".xml", ".properties", ".toml", ".csv", ".resx", ".xcstrings"}
EXTRA = {".proto", ".feature", ".liquid", ".mustache", ".ftl", ".jsp", ".pug", ".slim", ".vb", ".fs", ".dart", ".sh", ".avsc", ".m", ".mm", ".cshtml"}
READS = scout.CODE | scout.DOCS | scout.MARKUP | STYLE | DATA | EXTRA
SKIP_FILE = re.compile(r"(^|/)(package|package-lock|composer|composer\.lock|tsconfig[\w.-]*|\.eslintrc)\.json$|\.lock$|-lock\.ya?ml$|(^|/)CHANGELOG", re.I)

# Words that programs use for many other things. Alone, they need better evidence.
COMMON = set("""open closed close new active inactive done read unread start started end ended on off all none default
error success ok high low normal medium small large draft public private user users guest basic free text image file
other live test ready running stopped failed paid main left right yes no true false admin email en ar fr de es""".split())

NEGATIVE = re.compile(r"!==?|<>|\bnot[_ ]?in\b|\bnotIn\b|\bnin\b|\bis not\b|\bisNot\b|\bnot_eq\b|\bexclude\(|\.not\(|\bwhereNot\w*|\bne\(|"
                      r"\bunless\b|\bexcept\b|![\w.$\[\]'\"]*\.(?:includes|contains|has|some)\(|!\s*\[[^\]]*\]\.includes|!in\b|\breject\s*\{", re.I)
SUBTRACT = re.compile(r"(?:[-−]\s*|[-−]=\s*)[\w.$\['\"(]*$")
COMPARE = re.compile(r"===?|!==?|<>|\bin\b|\bcase\b|\bwhen\b|\bincludes\(|\bcontains\(|\bwhere\w*\b|\bfilter\w*\b|\bhas\(|=>|\bmatch\b|\bin_\(|\bequals\(", re.I)
CLOSED_SET = re.compile(r"\benum\b|\bcheck\s*\(|\bchoices\b|\boneOf\b|\bLiteral\[|\binclusion\b|\bvalidates\b|\bisIn\(|\ballowed\w*|\bvalid\w*\b|"
                        r"\bsealed\b|\bcreate type\b|^\s*(?:export\s+)?type\s+\w+\s*=|'\s*\|\s*'|\"\s*\|\s*\"|\bin:\w+,\w+|\biota\b|\bTextChoices\b", re.I | re.M)
REFUSES = re.compile(r"!\s*[\[(].*\]?\)?\.(?:includes|contains|has)\(.*(?:throw|raise|return|error|abort|fail|refuse|reject)|\bnot in\b.*\n?.*\b(?:raise|abort|error)\b", re.I)
SWITCH = re.compile(r"^\s*(?:case\b|when\b|\}?\s*else if\b|elif\b|elsif\b|\|\s|[\w.:]*\.?[A-Z]\w+(?:\(\w*\))?\s*(?:->|=>))", re.M)
FALLBACK = re.compile(r"^\s*(?:default\b|else\b(?!\s*if)|\}\s*else\b(?!\s*if)|case _\b|_\s*(?:=>|->)|when others)", re.M)
MAP_ENTRY = re.compile(r"^\s*[\[(]?['\"`:]?[\w.]+['\"`]?\]?\s*(?::|=>|=|\bto\b)\s*\S", re.M)
KINDS = [  # (kind, path pattern, text pattern). The first match names the place.
    ("export", re.compile(r"export|csv|xlsx|download|invoice|pdf", re.I), re.compile(r"\bcsv\b|\bxlsx\b|\bexport(?:_|[A-Z]|er\b|s?\()|\bdownload\w*\(|\bto_csv\b", re.I)),
    ("message", re.compile(r"mail|notif|sms|push|webhook|slack", re.I), re.compile(r"\bsend_?(?:mail|email|sms|push)\w*|\bnotif(?:y|ication)\w*|\bmailer\b|\bdeliver_(?:now|later)\b", re.I)),
    ("schedule", re.compile(r"cron|jobs?(/|\.|$)|schedul|workers?(/|\.)|(^|/)tasks\.py|reminder|cleanup", re.I), re.compile(r"\bcron\b|\bsetInterval\(|@Scheduled|\bshared_task\b|\bperform_later\b|\breminder\w*\(", re.I)),
    ("access", re.compile(r"polic(y|ies)|permission|access|guard|abilit(y|ies)|authoriz", re.I), re.compile(r"\bcan(?:[A-Z_]\w*|\?|\()|\bauthoriz\w*|\bpermission\w*|\bforbid\w*|\b403\b|\bis_?(?:owner|admin)\w*", re.I)),
    ("count or total", None, re.compile(r"\bcount\w*\b|\w*Counts?\b|\w+_count\b|\.length\b|\.size\b|\blen\(|\bsum\w*\(|\breduce\(|\btotals?\b|\w+Total\b|\bpercent\w*|\brate\b|\bgroup(?:\s+by|By|_by)\b|\btally\b|\baggregate\b", re.I)),
    ("list or filter", re.compile(r"scope|quer(y|ies)|filter", re.I), re.compile(r"\bfilter\w*\b|\bwhere\w*\b|\bfind\w*\(|\bselect\b|<option\b|\bscope\b|\btabs?\b|\border\s+by\b|\bsort\w*\(|\bexclude\(|\bquery\b", re.I)),
    ("label or color", None, re.compile(r"\blabels?\b|\bcolou?rs?\b|\bbadge\w*|\bicons?\b|\bclass(?:Name|List)?\s*=|\bvariants?\b|\btitles?\b|\btext\b|\btone\b|['\"]#[0-9a-f]{3,8}['\"]", re.I)),
]
WRITE = re.compile(r"\bset\b|\bupdate\w*\b|\binsert\b|\bcreate\w*\(|\bsave\w*\(", re.I)
COMPANION = re.compile(r"\b(?!created|updated|deleted|modified)([a-z]\w*?(?:At|_at|By|_by|On|_on|Date|_date|Reason|_reason|Note|_note|Until|_until))\b(?=\s*(?:[:=](?!=)|=>|,|\s*\)|\}))")
TERNARY = re.compile(r"\?(?![.?:])[^:]*:(?!:)")
STRONG = {"quoted", "symbol", "member", "constant", "key", "style"}


class Hit:
    """One mention of a value."""
    __slots__ = ("value", "form", "line", "col", "end")

    def __init__(self, value, form, line, col, end):
        self.value, self.form, self.line, self.col, self.end = value, form, line, col, end


class Place:
    """Neighbouring lines that treat the values as one group."""

    def __init__(self, src, hits):
        self.src, self.hits = src, hits
        self.first, self.last = hits[0].line, hits[-1].line
        self.values = {h.value for h in hits}
        self.text = "\n".join(src.lines[self.first:self.last + 1])
        self.kind, self.risk, self.group = "", "", ""

    @property
    def at(self):
        return f"{self.src.rel}:{self.first + 1}" + (f"-{self.last + 1}" if self.last > self.first else "")


# --- finding the values -------------------------------------------------------

def value_pattern(value):
    words = scout.split_words(value)
    if not words:
        raise scout.BadInput(f"not a usable value: {value!r}")
    return re.compile(r"[\s_\-.]?".join(re.escape(w) for w in words), re.I)


def form_of(line, start, end, ext):
    """Say how a value is written at this spot. None means it is part of another word."""
    before, after = line[:start], line[end:]
    prev, nxt = before[-1:] or " ", after[:1] or " "
    word = line[start:end]
    inner = (prev.isalnum() or prev == "_" or nxt.isalnum() or nxt == "_")
    if inner:
        if not scout.on_edges(line, start, end) or prev.isdigit():
            return None
        left = re.search(r"[A-Za-z0-9_]*$", before).group()
        if left.isupper() and word.isupper() and not re.match(r"_?[a-z0-9]", after):
            return "constant"
        return "style" if ext in STYLE else "compound"
    if prev in "'\"`" and nxt in "'\"`":
        return "key" if re.match(r"['\"`]\]?\s*(:|=>|=(?!=))", after) else "quoted"
    if re.search(r"['\"`][\w.\-:/ ]*[.\-_:/ ]$", before) and re.match(r"['\"`]", after):
        return "quoted"
    if prev == ":" and re.search(r"(^|[^:\w]):$", before) and ext in {".rb", ".erb", ".ex", ".exs", ".slim", ".haml"}:
        return "symbol"
    if ext in STYLE:
        return "style" if prev in ".-_\"'" else "text"
    if prev in ".:" and re.search(r"(?:\w|\)|\]|::|\bcase |[(\[,=:?] ?)[.:]$|^\s*\.$", before) and nxt != "(":
        return "member"
    if re.match(r"\??\s*(:(?!:)|=>|->|=(?!=))", after) and ext not in scout.DOCS:
        return "key"
    if len(word) > 2 and word.isupper():
        return "constant"
    if nxt == "?" and ext in {".rb", ".erb", ".slim", ".haml"}:
        return "member"
    if re.search(r"\b(?:in|IN)[:(][\w,\- ]*$", before) or re.search(r"^\s*-\s*$", before) and ext in {".yml", ".yaml"}:
        return "quoted"
    return "text"


COMMENT_ONLY = re.compile(r"^\s*(//|\*|/\*|#(?!\[|include|define)|<!--|--\s|;;)")


def hits_in(src, patterns):
    """Every mention in one file, in order. Comment lines in code are left out."""
    found = []
    is_doc = src.ext in scout.DOCS
    for number, line in enumerate(src.lines):
        if len(line) > 2000 or (not is_doc and COMMENT_ONLY.match(line)):
            continue
        for value, pattern in patterns.items():
            for m in pattern.finditer(line):
                form = form_of(line, m.start(), m.end(), src.ext)
                if form:
                    found.append(Hit(value, form, number, m.start(), m.end()))
    # A longer value wins over a shorter one inside it: "partially paid" is not "paid".
    kept = [h for h in found if not any(o is not h and o.line == h.line and o.col <= h.col and o.end >= h.end
                                        and o.end - o.col > h.end - h.col for o in found)] if len(found) < 4000 else found
    return sorted(kept, key=lambda h: (h.line, h.col))


def indent(line):
    return len(line) - len(line.lstrip())


def shape(line, hits):
    out, last = "", 0
    for h in hits:
        out += line[last:h.col] + "§"
        last = h.end
    return (out + line[last:]).strip()[:60]


def joined(src, a, b, by_line):
    """Do lines a and b belong to one place?"""
    if a == b:
        return True
    lines, gap = src.lines, b - a
    if gap > 14:
        return False
    level = min(indent(lines[a]), indent(lines[b]))
    if any(lines[n].strip() and indent(lines[n]) < level for n in range(a + 1, b)):
        return False
    if gap == 1 and (re.search(r"[,(\[{|&+?=]\s*$|\breturn\s*$", lines[a]) or re.match(r"\s*[)\]}|&+?:.,]", lines[b])):
        return True
    if gap == 1 and indent(lines[b]) > indent(lines[a]) and re.search(r"(?:[:{]|->|=>|\bthen|\bdo)\s*$", lines[a]):
        return True  # The body of a branch.
    if gap == 1 and re.match(r"\s*(?:else|default|_)\s*(?::|->|=>)", lines[b]):
        return True
    if indent(lines[a]) != indent(lines[b]) and not re.match(r"\s*\}", lines[b]):
        return False
    if re.match(r"\s*(?:(?:export|public|private|static|async|default)\s+)*(?:(?:scope|def|fun|func|function|class)\b|(?:const|let|var|val)\s+\w+\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>)", lines[b]):
        return False
    one, two = shape(lines[a], by_line[a]), shape(lines[b], by_line[b])
    # The text up to and just after the value decides, because labels and colors differ from row to row.
    one, two = (s[:max(s.find("§") + 3, 8)] for s in (one, two))
    strip = re.compile(r"^(?:\}\s*)?(?:else\s*|el(?=s?if))?")
    return difflib.SequenceMatcher(None, strip.sub("", one), strip.sub("", two)).ratio() >= 0.72


def places_in(src, hits):
    by_line = defaultdict(list)
    for h in hits:
        by_line[h.line].append(h)
    numbers, out, group = sorted(by_line), [], []
    for n in numbers:
        if group and not any(joined(src, g, n, by_line) for g in reversed(group)):
            out.append(Place(src, [h for g in group for h in by_line[g]]))
            group = []
        group.append(n)
    if group:
        out.append(Place(src, [h for g in group for h in by_line[g]]))
    return out


# --- what the values belong to ------------------------------------------------

FIELD_BEFORE = re.compile(r"([A-Za-z_$][\w$]*)[?!]?(?:['\"`\])]|\(\))*\s*(?:===?|!==?|<>|=>|[:=]|\bnot in\b|\bin\b|\bin_\(|\.eq\()\s*[\[({]?\s*(?:[\w$]+(?:\.|::))*['\"`:.]*$", re.I)
NOT_FIELDS = set("""const let var return case when if else and or not in type class classname value key name default label data
true false null none string end id export where select from set text""".split())


def field_votes(sources, siblings):
    """Names that are compared with, or set to, two or more of the values. Usually one field, such as status."""
    votes, seen = Counter(), defaultdict(set)
    for src, hits in sources:
        for h in hits:
            if h.value not in siblings or h.form not in {"quoted", "member", "constant", "symbol"} or src.ext in scout.DOCS:
                continue
            m = FIELD_BEFORE.search(src.lines[h.line][:h.col])
            if m and m.group(1).lower() not in NOT_FIELDS:
                name = m.group(1)
                votes[name] += 1
                seen[name].add(h.value)
    need = min(2, len(siblings))
    good = [(n, c) for n, c in votes.most_common() if len(seen[n]) >= need]
    top = good[0][1] if good else 0
    good = [(n, c) for i, (n, c) in enumerate(good) if n.lower() not in {m.lower() for m, _ in good[:i]}]
    return [n for n, c in good if c >= max(2, top * 0.25)][:4] or [n for n, _ in votes.most_common(1)]


def credible(place, fields, rich, touched):
    """Drop places where a value is only an ordinary word."""
    strong = {h.value for h in place.hits if h.form in STRONG}
    every = place.values
    names_field = any(re.search(rf"(?<![A-Za-z]){re.escape(f)}(?![a-z])", place.text) for f in fields)
    rare = {v for v in every if v.lower() not in COMMON}
    if place.src.ext in scout.DOCS:
        return len(every) >= 2 or (names_field and bool(rare))
    if len(strong) >= 2:
        return True
    if rare and any(negative_near(place.src.lines[h.line], h) == "subtracted" for h in place.hits):
        return True
    if len(every) >= 2 and (names_field or rare):
        return True
    if strong:
        if any(h.form == "member" and place.src.lines[h.line][h.end:h.end + 1] == "?" for h in place.hits) and rare:
            return True  # A Ruby question method such as approved?
        ordinary = strong <= {v for v in every if v.lower() in COMMON}
        return names_field or (not ordinary and (bool(COMPARE.search(place.text)) or place.src.rel in rich)) or (
            place.src.rel in rich and place.src.ext in DATA | STYLE)
    if any(h.form == "compound" for h in place.hits):
        return bool(rare) and (place.src.rel in touched or bool(re.search(r"(?:\b(?:is|was|num|total|all)_?[A-Z]?\w*|(?:Count|Total|At|By|_count|_total|_at|_by|s)\b)", " ".join(
            re.search(r"\w*$", place.src.lines[h.line][:h.col]).group() + re.match(r"\w*", place.src.lines[h.line][h.col:]).group() for h in place.hits))))
    return bool(rare) and (place.src.rel in rich or names_field) and place.src.ext in scout.MARKUP | scout.JS


# --- kind and risk ------------------------------------------------------------

def group_of(rel, ext):
    if scout.TEST.search(rel):
        return "test"
    if ext in scout.DOCS:
        return "document"
    if ext in scout.LABELS | {".resx", ".xcstrings"} and scout.LABEL_DIR.search(rel) or ext in {".arb", ".po", ".strings", ".resx", ".xcstrings"}:
        return "translation"
    if scout.SAMPLE.search(rel) or ext == ".csv" or ext in {".json", ".yml", ".yaml", ".xml"} and re.search(r"(^|/)(data|db|storage|store)/", rel):
        return "sample data"
    return "style" if ext in STYLE else "code"


def negative_near(line, hit):
    """Is this value itself in a negative test? Another test on the same line does not count."""
    before = line[max(0, hit.col - 60):hit.col]
    if SUBTRACT.search(before) and re.search(r"[\w)\]]\s*[-−]=?\s*[\w.$\['\"(]*$", before) and re.search(r"\s[-−]=?\s|[-−]=", before[-30:] + " "):
        return "subtracted"
    if re.search(r"!\s*(?:new Set\(|\w*[lL]istOf\(|\w*[sS]etOf\()?[\[(]?[\w\s.,'\"]*$", before) and re.match(r"[\w\s.,'\"]*[\])]+\.(?:includes|contains|has|indexOf|include\?)\b", line[hit.end:]) and re.search(r"!\s*\w*(?:\s\w+)?[\[(]", before):
        return "negative"
    last = [m.end() for m in NEGATIVE.finditer(before)]
    if last and not re.search(r"&&|\|\||\band\b|\bor\b|;|\?|(?<![!=])===?", before[last[-1]:], re.I):
        return "negative"
    return ""


def takes_the_rest(place):
    """Does an else branch or the last part of a ternary take every other value?"""
    lines, line = place.src.lines, place.src.lines[place.last]
    tests = [h for h in place.hits if h.form != "text" and re.match(r"['\"`)\]\s]*\?(?![.?:])", place.src.lines[h.line][h.end:])]
    if tests:
        rest = re.sub(r"^['\"`)\]\s]*", "", place.src.lines[tests[-1].line][tests[-1].end:])
        below = [text.lstrip()[:1] for text in lines[tests[-1].line + 1:tests[-1].line + 3]]
        if TERNARY.search(rest) or (re.fullmatch(r"\?\s*", rest) and rest.strip() and ":" in below) or ":" in below[:1]:
            return True
    if place.last + 2 < len(lines) and re.match(r"\s*\?\s", lines[place.last + 1]) and re.match(r"\s*:\s", lines[place.last + 2]):
        return True
    line = next((lines[n] for n in range(place.last, place.first - 1, -1) if indent(lines[n]) == indent(lines[place.first])), line)
    if not re.match(r"\s*(?:<%-?|\{%-?)?\s*(?:\}?\s*(?:else\s*)?if\b|elif\b|elsif\b)", line) or re.search(r"\bif\b.*\b(return|continue)\b", line):
        return False
    level = indent(line)
    for n in range(place.last + 1, min(place.last + 30, len(lines))):
        text = lines[n]
        if not text.strip():
            continue
        if indent(text) <= level:
            return bool(re.match(r"\s*(?:<%-?|\{%-?)?\s*(?:\}\s*)?else\b(?!\s*if)", text))
    return False


def after_block(place, reach=16):
    """The rest of the same block below a place."""
    level, out = indent(place.src.lines[place.first]), []
    for text in place.src.lines[place.last + 1:place.last + 1 + reach]:
        if text.strip() and indent(text) < level:
            break
        out.append(text)
    return "\n".join(out)


def header(place):
    """The line that opens the block around a place, such as an enum or a class."""
    level = indent(place.src.lines[place.first])
    for n in range(place.first - 1, max(-1, place.first - 12), -1):
        line = place.src.lines[n]
        if line.strip() and indent(line) < level:
            return line
    return ""


def describe(place, siblings):
    """Set the kind, and say how the new value would behave in this place."""
    src, text = place.src, place.text
    place.group = group_of(src.rel, src.ext)
    old = {h.value for h in place.hits if h.value in siblings}
    around = "\n".join(src.lines[max(0, place.first - 2):place.last + 2])
    closed = bool(CLOSED_SET.search(header(place) + "\n" + text)) and len(old) >= 2
    matched = [k for k, path, body in KINDS if (path and path.search(src.rel)) or body.search(text)] or \
              [k for k, _, body in KINDS if body.search(around)]
    is_switch = len(old) >= 2 and len(SWITCH.findall(text)) >= 2
    is_map = len(old) >= 2 and not is_switch and place.last > place.first and len(MAP_ENTRY.findall(text)) >= 2
    place.kind = {"code": "allowed values" if closed else matched[0] if matched else "branch" if is_switch else
                  "write" if WRITE.search(text) else "other"}.get(place.group, place.group)
    signs = [negative_near(src.lines[h.line], h) for h in place.hits if h.value in siblings]
    if len(old) >= 2 and REFUSES.search(text):
        closed, signs = True, []
        place.kind = "allowed values"
    elif closed and any(signs):
        place.kind = matched[0] if matched else "other"
    if place.group in {"document", "test", "sample data"}:
        return
    if "subtracted" in signs:
        place.risk = "by subtraction, so the new value lands in the rest"
    elif "negative" in signs:
        place.risk = "negative test, so the new value passes it"
    elif place.group == "translation":
        place.risk = "text for these values lives here"
    elif place.group == "style":
        place.risk = "style per value"
    elif closed:
        place.risk = "closed set, so the new value is refused or untyped"
    elif takes_the_rest(place):
        place.risk = "the last branch takes every other value"
    elif is_switch:
        place.risk = "default branch takes it" if FALLBACK.search(text + "\n" + after_block(place)) else "no branch for other values"
    elif is_map:
        place.risk = "lookup by value, so a missing key gives nothing"
    elif len(old) >= 2:
        place.risk = "lists several values"


def negated_name(src, line, name):
    return bool(re.search(rf"!\s*[\w.$]*\b{re.escape(name)}\b", src.lines[line]))


# --- readers that never name the value ----------------------------------------

def companions(sources, places, fields):
    """Fields written beside the values, such as decidedAt. Code may read those instead of the value."""
    found = OrderedDict()
    setter = [re.compile(rf"(?<!\w){re.escape(f)}['\"]?\s*(?::|=(?!=)|=>)\s*(?!string\b|number\b)") for f in fields]
    for src, _ in sources:
        if group_of(src.rel, src.ext) != "code":
            continue
        for n, line in enumerate(src.lines):
            if COMMENT_ONLY.match(line) or not any(s.search(line) for s in setter) and not re.search(r"\bset\b.*\b(" + "|".join(map(re.escape, fields)) + r")\s*=", line, re.I):
                continue
            block = "\n".join(src.lines[max(0, n - 3):n + 5])
            for m in COMPANION.finditer(block):
                found.setdefault(m.group(1), []).append((src, n))
    return found


def companion_reads(sources, names):
    if not names:
        return []
    group = "|".join(map(re.escape, names))
    reads = re.compile(rf"\b(?:{group})\b['\"\])]*\s*(?:(?:===?|!==?|is|<>)\s*(?:not\s+)?(?:null|undefined|none|nil)\b|\?(?![.?:])|&&|\|\||\)\s*(?:return|continue|\?|\{{))"
                       rf"|![\w.$]*\b(?:{group})\b|\b(?:{group})(?:__isnull|\.(?:isNull|isNotNull|nil\?|present\?|blank\?|is_\())"
                       rf"|\bif\s*\(?\s*!?[\w.$]*\b(?:{group})\b|\bif\s+(?:not\s+)?[\w.]*\b(?:{group})\b"
                       rf"|\b(?:filter|some|every|find)\([^\n]*\b(?:{group})\b|\b(?:order by|orderBy|sort\w*)\b[^\n]*\b(?:{group})\b"
                       rf"|\bwhereN(?:ull|otNull)\(\s*['\"](?:{group})", re.I)
    out = []
    for src, _ in sources:
        if group_of(src.rel, src.ext) != "code":
            continue
        out += [(src, n, line) for n, line in enumerate(src.lines) if len(line) < 2000 and not COMMENT_ONLY.match(line) and reads.search(line)]
    return out


def built_from(sources, fields):
    """Labels, classes, and keys made from the value itself, and groups by it."""
    if not fields:
        return []
    f = "(?:" + "|".join(map(re.escape, fields)) + ")"
    made = re.compile(rf"\$\{{[^}}\n]*\b{f}\b[^}}\n]*\}}|#\{{[^}}\n]*\b{f}\b[^}}\n]*\}}|\bf['\"][^'\"\n]*\{{[^}}\n]*\b{f}\b"
                      rf"|['\"`]\s*[+.]\s*[\w$.>-]*\b{f}\b|\[[\w$.?>-]*\b{f}\]|\{{\{{-?\s*[\w.$>-]*\b{f}\b|\bgroup(?:\s+by|_?by)\b[^\n]*\b{f}\b"
                      rf"|\bget_{f}_display\b|\bhumanize\b[^\n]*\b{f}\b|\b{f}\.(?:humanize|titleize|capitalize|rawValue|name\b)", re.I)
    out = []
    for src, _ in sources:
        if group_of(src.rel, src.ext) == "code":
            out += [(src, n, line) for n, line in enumerate(src.lines) if len(line) < 2000 and not COMMENT_ONLY.match(line) and made.search(line)]
    return out


NAMED = re.compile(r"^\s*(?:export\s+|default\s+|public\s+|private\s+|protected\s+|internal\s+|static\s+|final\s+|readonly\s+|async\s+|override\s+)*"
                   r"(?:(?:const|let|var|val|def|fun|func|function|scope)\s+:?(?:self\.|\([^)]*\)\s*)?(?P<a>[A-Za-z_]\w*[?]?)|(?P<b>[A-Z][A-Z0-9_]{2,})\s*(?::[^=]+)?=|"
                   r"[\w<>\[\],.?]+\s+(?P<c>[a-z]\w*)\s*\([^;]*\)\s*\{)")


GENERIC = set("text label title color status state type kind name value main render show list items index".split())


def same_language(one, two):
    return one == two or any(one in group and two in group for group in (scout.JS | scout.MARKUP, scout.JVM, {".rb", ".erb", ".haml", ".slim"}, {".py", ".html", ".j2", ".jinja"}, {".php", ".twig", ".html"}, {".cs", ".cshtml", ".razor"}))


def through_names(sources, places, siblings):
    """Constants and small functions that hold the values, with the places that use them."""
    names = OrderedDict()
    for p in places:
        if p.group != "code" or not p.values & set(siblings) or not (p.risk or any(h.form in STRONG for h in p.hits)):
            continue
        for n in range(p.first, max(-1, p.first - 4), -1):
            line = p.src.lines[n]
            m = NAMED.match(line)
            if m and (n == p.first or indent(line) < indent(p.src.lines[p.first])):
                if indent(line) and re.match(r"\s*(?:const|let|var|val|final)\b", line) and not re.search(r"=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>", line) and not (m.group("a") or "").isupper():
                    break  # A local variable is read in the same function.
                name = m.group("a") or m.group("b") or m.group("c")
                known = any(value_pattern(v).fullmatch(name) for v in siblings)
                if len(name) > 3 and name not in names and not known and name.lower() not in NOT_FIELDS | GENERIC:
                    names[name] = (p, n)
                break
    out = []
    for name, (place, line_no) in names.items():
        word = re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")
        uses = []
        for src, _ in sources:
            if name not in src.text or group_of(src.rel, src.ext) != "code" or not same_language(src.ext, place.src.ext):
                continue
            uses += [f"{src.rel}:{n + 1}" for n, line in enumerate(src.lines) if word.search(line) and not (src is place.src and n == line_no)
                     and not scout.IMPORT.search(line) and not COMMENT_ONLY.match(line)]
        if 0 < len(uses) <= 40:
            out.append((name, place, uses))
    return out


# --- scan and print -----------------------------------------------------------

def load(root, ignore):
    files, skipped, capped = scout.walk(root)
    sources, unread = [], []
    for rel in files:
        ext = os.path.splitext(rel)[1].lower()
        if ext not in READS or SKIP_FILE.search(rel) or scout.GENERATED.search(rel) or any(fnmatch.fnmatch(rel, g) for g in ignore):
            continue
        text = scout.read(root, rel)
        if text is None:
            unread.append(rel)
            continue
        src = scout.Source(rel, text)
        src.lines = text.split("\n")
        sources.append(src)
    return sources, unread, skipped, capped


def scan(root, siblings, added, field, ignore):
    sources, unread, skipped, capped = load(root, ignore)
    patterns = OrderedDict((v, value_pattern(v)) for v in siblings + ([added] if added else []))
    rows = [(src, hits_in(src, patterns)) for src in sources]
    fields = [field] if field else field_votes(rows, siblings)
    rich = {src.rel for src, hits in rows if len({h.value for h in hits if h.form in STRONG and h.value in siblings}) >= 2}
    touched = {src.rel for src, hits in rows if any(h.form in STRONG and h.value in siblings for h in hits)}
    places = [p for src, hits in rows for p in places_in(src, hits)]
    places = [p for p in places if credible(p, fields, rich, touched)]
    for p in places:
        describe(p, siblings)
    named = companions(rows, places, fields) if fields else {}
    noted = {(p.src.rel, n) for p in places for n in range(p.first, p.last + 1)}
    return dict(places=places, fields=fields, companions=named, unread=unread, skipped=skipped, capped=capped, files=len(sources),
                reads=[r for r in companion_reads(rows, list(named)) if (r[0].rel, r[1]) not in noted],
                built=built_from(rows, fields),
                through=through_names(rows, places, siblings))


def snippet(src, line, width=96):
    return scout.quote(src.lines[line].strip(), width)


def place_line(p, risk=True):
    note = f"  [{p.risk}]" if risk and p.risk else ""
    shown = next((h.line for h in p.hits if negative_near(p.src.lines[h.line], h)), p.first)
    return f"{p.at}  {p.kind}{note}  {snippet(p.src, shown)}"


def shared_companions(result, added):
    """Companion fields that the new value writes too. The same date may now mean two things."""
    out = []
    lines = {(p.src.rel, n) for p in result["places"] if added in p.values for n in range(p.first, p.last + 1)}
    for name, spots in result["companions"].items():
        if all((src.rel, n) in lines for src, n in spots):
            continue  # Only the new value writes it.
        for src, n in spots:
            own = "\n".join(src.lines[max(0, n - 3):n + 5])
            if (src.rel, n) in lines and re.search(rf"\b{re.escape(name)}\b", own):
                out.append(f"{name} is written with {added} at {src.rel}:{n + 1}. Check that its readers still mean the same thing")
                break
    return out


def by_file(places):
    """One line per file, for tests, documents, and records."""
    grouped = OrderedDict()
    for p in places:
        grouped.setdefault(p.src.rel, []).append(p)
    return [place_line(rows[0], False) if len(rows) == 1 else f"{rel}  {rows[0].kind}  {len(rows)} places, first at line {rows[0].first + 1}: {snippet(rows[0].src, rows[0].first, 70)}"
            for rel, rows in grouped.items()]


def section(title, rows, cap):
    return scout.section(title, rows, cap) if rows else []


def split_places(places, siblings, added):
    """Return (decide, single, side, handled). A place that names the new value counts as handled."""
    decide, single, side, handled = [], [], [], []
    for p in places:
        if added and added in p.values:
            handled.append(p)
        elif p.group in {"test", "document", "sample data"}:
            side.append(p)
        elif p.risk or p.kind == "other" and len(p.values) > 1:
            decide.append(p)
        else:
            single.append(p)
    order = {"by sub": 0, "negati": 1, "the la": 2, "closed": 3, "no bra": 4, "lookup": 5, "defaul": 6}
    return sorted(decide, key=lambda p: (order.get(p.risk[:6], 7), p.src.rel, p.first)), single, side, handled


def limits(result):
    rows = ["Text rules only. Values kept as numbers, built at run time, or stored in a database are not seen."]
    if result["unread"]:
        rows.append(f"Not read (binary, minified, or large): {', '.join(result['unread'][:5])}" + (f" +{len(result['unread']) - 5} more" if len(result["unread"]) > 5 else ""))
    if result["skipped"]:
        rows.append("Skipped folders: " + ", ".join(result["skipped"][:6]))
    if result["capped"]:
        rows.append(f"Stopped at {scout.MAX_FILES} files. Pass a smaller folder.")
    return rows


def render(name, siblings, added, result, cap):
    decide, single, side, handled = split_places(result["places"], siblings, added)
    new = added or "a new value"
    out = [f"IMPACT {scout.clean(name)}: {', '.join(siblings)}" + (f"; new value {added}" if added else "") + f". {result['files']} files read."]
    if result["fields"]:
        out.append("Field: " + ", ".join(result["fields"]) + (". Written with it: " + ", ".join(list(result["companions"])[:6]) if result["companions"] else "."))
    if added and not handled:
        out.append(f"LOOK  {added} is not in the code yet. Check the spelling, or run this again after the edit.")
    title = f"DECIDE ({len(decide)}): these handle the old values and never name {new}" if added else f"DECIDE ({len(decide)}): {new} reaches or breaks these"
    out += section(title, [place_line(p) for p in decide], cap)
    reads = [f"{s.rel}:{n + 1}  {snippet(s, n)}" for s, n, _ in result["reads"]]
    out += section(f"READS A FIELD WRITTEN WITH IT ({len(reads)}): is this still true for {new}?", reads, 14)
    if added:
        out += section("SAME FIELD, SECOND MEANING?", shared_companions(result, added), 6)
    built = [f"{s.rel}:{n + 1}  {snippet(s, n)}" for s, n, _ in result["built"]]
    out += section(f"BUILT FROM THE VALUE ({len(built)}): needs a label, key, or style for {new}", built, 12)
    through = [f"{n} ({p.at}) used in " + ", ".join(uses[:6]) + (f" +{len(uses) - 6} more" if len(uses) > 6 else "") for n, p, uses in result["through"]]
    out += section("READ THROUGH A NAME: these change when the name does", through, 12)
    out += section(f"ONE VALUE ONLY ({len(single)}): {new} is left out. Right if that is meant", [place_line(p) for p in single], cap if not added else 12)
    out += section(f"TESTS, DOCUMENTS, SAMPLES ({len(side)})", by_file(side), 12)
    if added:
        out += section(f"HANDLED ({len(handled)})", [", ".join(p.at for p in handled[:30])] if handled else [], 1)
    out += section("LIMITS", limits(result), 5)
    kinds = Counter(p.kind for p in decide)
    tally = ", ".join(f"{k} {c}" for k, c in kinds.most_common())
    out += ["", f"{len(decide)} to decide" + (f" ({tally})" if tally else "") + f", {len(reads)} indirect readers, {len(single)} on one value." +
            (" Each one needs an edit or a reason." if decide or reads else "")]
    return "\n".join(out), bool(added and decide)


def as_json(siblings, added, result):
    decide, single, side, handled = split_places(result["places"], siblings, added)

    def row(p):
        return {"at": p.at, "kind": p.kind, "risk": p.risk, "values": sorted(p.values), "line": snippet(p.src, p.first)}
    data = {"fields": result["fields"], "companions": list(result["companions"]), "decide": [row(p) for p in decide],
            "one_value": [row(p) for p in single], "tests_docs": [row(p) for p in side], "handled": [row(p) for p in handled],
            "reads_companion": [f"{s.rel}:{n + 1}" for s, n, _ in result["reads"]], "built_from": [f"{s.rel}:{n + 1}" for s, n, _ in result["built"]],
            "through": {n: uses for n, _, uses in result["through"]}}
    return json.dumps(data, ensure_ascii=False, indent=1), bool(added and decide)


def parse_values(text):
    values = list(OrderedDict.fromkeys(v.strip() for v in re.split(r"[,،]", text) if v.strip()))
    if not 1 <= len(values) <= 15:
        raise scout.BadInput("--siblings needs 1 to 15 values, such as: --siblings submitted,approved,rejected")
    if any(len(re.sub(r"\W", "", v)) < 2 for v in values):
        raise scout.BadInput("each value needs at least 2 letters or digits")
    return values


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="examples:\n"
               "  python3 scripts/impact.py . --siblings submitted,approved,rejected\n"
               "  python3 scripts/impact.py . --siblings submitted,approved,rejected --added cancelled\n"
               "Name every existing value, also the first one (pending, draft). Works for statuses, types, roles, languages,\n"
               "payment methods, and fields that travel together. Any naming style matches: inProgress, IN_PROGRESS, in-progress.\n"
               "exit codes: 0 listed, or nothing left to decide; 1 with --added, places are left to decide; 2 bad input")
    parser.add_argument("repo", help="repository or package folder to read")
    parser.add_argument("--siblings", required=True, metavar="A,B,C", help="the values that exist now")
    parser.add_argument("--added", metavar="VALUE", help="the new value, to list what does not handle it yet")
    parser.add_argument("--field", metavar="NAME", help="the field that holds them, when the guess is wrong")
    parser.add_argument("--ignore", action="append", default=[], metavar="GLOB", help="leave out paths, such as 'legacy/*'")
    parser.add_argument("--max", type=int, default=40, metavar="N", help="places to show per section (default 40)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        root = Path(args.repo).expanduser().resolve()
        if not root.is_dir():
            raise scout.BadInput(f"not a folder: {args.repo}")
        if not 1 <= args.max <= 400:
            raise scout.BadInput("--max must be between 1 and 400")
        siblings = parse_values(args.siblings)
        added = args.added.strip() if args.added else None
        if added is not None and (not added or added.lower() in {s.lower() for s in siblings}):
            raise scout.BadInput("--added must be a new value that is not in --siblings")
        result = scan(root, siblings, added, args.field, args.ignore)
        text, left = as_json(siblings, added, result) if args.json else render(root.name, siblings, added, result, args.max)
    except scout.BadInput as error:
        print(f"impact: {error}", file=sys.stderr)
        return 2
    except Exception as error:  # Exit 1 means places are left, so a failure must not use it.
        print(f"impact: could not finish ({type(error).__name__}: {scout.clean(str(error))})", file=sys.stderr)
        return 2
    print(text)
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
