#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Open a piece of work with one command, and close it with one.

open   reads the project and writes a short worksheet of questions about it, with
       file and line: actions on the same records, limits, cut-offs, jobs, people
       to tell, readers of a status, rules in the documents, and known edge cases.
       It also keeps a copy of the project to compare with.
close  reads the answers, checks each proof, compares the project with the copy,
       and prints the commands that still have to run. It passes only when no row
       is empty.

It writes only in the work folder, runs no project code, and uses no network.
"""

import argparse
from collections import OrderedDict, defaultdict
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cases  # noqa: E402
import finish  # noqa: E402
import impact  # noqa: E402
import scout  # noqa: E402

HERE = Path(__file__).resolve().parent
MODES = ("build", "fix", "prove", "plan")
MAX_ROWS = 24
NOT_RUN_LIMIT = 3
CODE = scout.CODE | {".mjs", ".cjs"}

ACTIONS = OrderedDict([
    ("two records become one. What happens to what the dropped one waits for, and to what it HOLDS, such as an open offer or a reservation? Does each follow, once, without doubles", "merge combine dedupe join_records unify"),
    ("the record goes away. What happens to the new data that points to it, and who is told", "delete remove destroy archive close deactivate disable purge clear leave unsubscribe terminate"),
    ("it ends early. What happens to those who wait or hold something, and who is told", "cancel calloff call_off end expire abort withdraw release void reject decline stop suspend"),
    ("it changes. Is the new data still right, and who must know", "move transfer reassign reschedule swap change update edit rename replace postpone shift split promote"),
    ("the limit goes up or down. What happens to those already in, and to those who wait", "resize setcapacity set_capacity setlimit set_limit increase decrease raise lower limit capacity"),
    ("it comes back. Is the new data restored, or wrongly alive twice", "undo restore reopen reactivate reset"),
    ("many records arrive or are handled at once. Do they obey the new rule", "import sync bulk batch"),
])
ACTION_OF = {word: meaning for meaning, words in ACTIONS.items() for word in words.split()}
CREATES = set("add create join reserve accept claim book offer confirm assign approve start finish register order send submit take redeem apply enroll enrol pay issue".split())
LIMIT_NOUNS = set("capacity limit seats seat places spots slots quota stock size max maximum".split())
SCREEN_WORDS = set("dialog menu modal panel tab popup drawer tooltip toast view page form row button list label text style class theme focus state handler listener message screen cell".split())
TIME_RULE = re.compile(r"\b\w*(?:[cC][uU][tT]_?[oO][fF][fF]|[dD]eadline|DEADLINE|[qQ]uiet|QUIET|[gG]race|GRACE|[eE]xpir|EXPIR|(?:[nN]otice|NOTICE|[mM]in|[mM]ax|[wW]ithin|[hH]old|[oO]ffer|[bB]efore|[aA]fter|[rR]emind\w*)_?(?:[hH]ours|[dD]ays|[mM]inutes)|_HOURS|_DAYS|_MINUTES)\w*"
                       r"|\bgetHours\(|\.hour\b|\b86_?400(?:_?000)?\b|\b3_?600(?:_?000)?\b|60\s*\*\s*60\b|\btimedelta\(\s*(?:hours|days|minutes)|\.(?:hours|days|minutes)\.(?:ago|from_now)|\b(?:add|plus|minus|sub)(?:Hours|Days|Minutes)\(")
LIMIT = re.compile(r"\b[\w.$\[\]'\"]*(?:capacity|seats?|places?|spots?|slots?|stock|quota|balance|remaining|available|left|quantity|limit|max[A-Z_]?\w*)\b[^\n=<>]{0,30}(?:<=?|>=?)(?!=?>)|(?:<=?|>=?)\s*[\w.$\[\]'\"(]*(?:capacity|seats?|places?|spots?|slots?|stock|quota|balance|remaining|available|limit|MAX_\w+)\b", re.I)
TELLS = re.compile(r"\b(?:send\w*(?:mail|email|sms|push|message|notice|notification)\w*|notify\w*|notification\w*\(|outbox\w*|mailer\b|queue_?(?:mail|message)\w*|enqueue\w*|deliver_(?:now|later))", re.I)
JOB = re.compile(r"(^|/)(jobs?|cron|tasks|workers?|schedul\w*)(/|\.\w+$)|(^|/)[\w-]*(reminder|nightly|daily|hourly|cleanup|sweep|expire)[\w-]*\.\w+$", re.I)
JOB_LINE = re.compile(r"\bsetInterval\(|\bcron\b|@Scheduled|\bshared_task\b|\bevery\(\d", re.I)
RULE_LINE = re.compile(r"\b(must|only|never|may|cannot|can't|at least|at most|within|before|after|until|no one|nobody|not allowed|always|hours?|days?|minutes?|every)\b|يجب|فقط|لا يجوز|قبل|بعد|خلال|ساع|يوم", re.I)
KEPT = re.compile(r"(^|/)(data|db|storage|store|outbox|statements?|invoices?|payouts?|exports?|sent|archive)[^/]*(/[^/]+)*\.(json|jsonl|ndjson|csv|db|sqlite3?)$", re.I)
SCREENS = scout.MARKUP | {".jsx", ".tsx", ".vue", ".svelte", ".dart", ".swift", ".css"}

NEW_THING = re.compile(r"\b(?:add|new|create|join|book|reserv|request|submit|sign.?up|enrol|register|offer|wait|order|claim|apply|invite|subscri|upload|save)|اضاف|إضاف|ضيف|جديد|يعمل|طلب|حجز|يحجز|تسجيل|انتظار|يقدم|يحفظ", re.I)
CLOCK = re.compile(r"\b\d{1,2}:\d{2}\b|[\u0660-\u0669]{1,2}:[\u0660-\u0669]{2}|\b\d{1,2}\s*(?:am|pm)\b", re.I)
KIND_WORDS = OrderedDict([
    ("import", r"\bimport|upload .*(csv|excel|sheet)|استيراد"), ("export", r"\bexport|csv|excel|xlsx|pdf|print|download|تصدير|تنزيل|طباع"),
    ("money", r"\bpric|cost|\bpay|paid|invoice|refund|\bfee|amount|payout|salary|سعر|مبلغ|دفع|فاتور"),
    ("datetime", r"\bdate|\bday\b|\bdays\b|time ?zone|deadline|due|late|overdue|expire|week|month|calendar|until|morning|night|تاريخ|يوم|ساع|موعد|شهر|متأخر"),
    ("approval", r"approv|review|sign.?off|accept|declin|reject|يوافق|موافق|اعتماد|رفض"), ("role", r"\brole|permission|access|manager|admin|supervisor|allowed|صلاحي|مدير|مشرف"),
    ("status", r"\bstatus|\bstate\b|cancel|call off|on hold|pause|archiv|wait|expire|إلغاء|يلغي|حالة|انتظار|معلق"), ("notify", r"notif|e-?mail|sms|push|remind|\btell\b|message|اشعار|إشعار|رسال|تذكير|بلغ"),
    ("schedule", r"\bjob|cron|schedul|nightly|automatic|every (day|night|hour|morning)|تلقائ|كل يوم"), ("delete", r"\bdelet|remov|undo|restore|حذف|مسح|استرجاع"),
    ("bulk", r"\bbulk|select all|all at once|many .* at once|دفعة"), ("search", r"\bsearch|filter|sort\b|بحث|فلتر"), ("upload", r"upload|attach|photo|image|\bfile\b|صور|مرفق"),
    ("report", r"report|dashboard|\btotal|average|\brate\b|percent|chart|count|summary|overview|تقرير|إجمالي|نسبة|متوسط|عدد"), ("form", r"\bform\b|\bedit|\bfield|\bfill|تعديل|نموذج"),
    ("webhook", r"webhook"), ("external", r"\bapi of|third.?party|integrat|gateway|provider|تكامل"), ("ai", r"\bai\b|\bllm\b|language model|chatbot|generated|ذكاء"), ("tenant", r"tenant|each (company|customer|branch)|workspace"),
    ("offline", r"offline|sync"), ("realtime", r"live|real.?time|instantly|لحظ"), ("settings", r"setting|preference|configur|إعداد"),
])
# The cases worth a row of their own. The others stay one command away.
KEY_CASES = {
    "status": ("A jump that is not allowed", "Existing records from before"), "money": ("0.1 + 0.2", "Price changes after"), "datetime": ("A calendar day saved", '"Today" and "overdue"', "Clock changes"),
    "delete": ("Other records point to it", "A soft-deleted row", "Undo after"), "import": ("The same file twice", "3 bad rows", "Encodings"), "export": ("Filter on", "A role that sees", "A cell that starts"),
    "report": ("A rate over groups", "Nothing eligible", "Click a number"), "list": ("The row that needs", "Rows with the same date", "The count beside"), "search": ("Search covers only", "Search, then page 3", "Fast typing"),
    "form": ("Double click", "Someone else saved first", "The server refuses"), "upload": ("A page or script", "Too large", "The link of a private"), "bulk": ("10 chosen", "It fails in the middle", "Rights differ"),
    "settings": ("Nobody has set it", "A saved value"), "language": ("Sentences built",), "realtime": ("The connection drops", "The same event twice"), "offline": ("Send again", "Edited on two"),
    "role": ("The same data by other doors", "Fields the role"), "approval": ("Approving one's own", "The screen is old", "The item changed after", "No approver"), "tenant": ("A query without", "Cache keys"),
    "notify": ("The save fails after", "Retry", "Text and time"), "schedule": ("It runs twice", "The server was off", "Records changed since"), "external": ("No answer to", "Retry", "Slow answer"),
    "webhook": ("A fake event", "The same event twice", "\"Paid\" comes before"), "ai": ("Instructions hidden", "Not the expected shape", "Actions such as"),
}
SUSPECTS = OrderedDict([  # Fix mode: patterns that often explain wrong numbers and behavior.
    ("a calendar day read as a moment, or a day taken in UTC", r"new Date\(\s*[\w.$\[\]]+\s*\)|Date\.parse\(|toISOString\(\)\s*\.(?:slice|split|substring)|getUTC(?:Date|Day|Month)|utcnow\(|fromisoformat\(|strptime\(|\.toordinal\("),
    ("a range that leaves out or counts twice its last day", r"\w*(?:end|until|to|due|last)\w*['\"\])]*\s*(?:<=?|>=?)|(?:<=?|>=?)\s*[\w.$\[\]'\"]*(?:end|until|due|last)\w*|\bbetween\b"),
    ("rounding in the wrong place, or on parts instead of the total", r"Math\.(?:round|floor|ceil|trunc)\(|toFixed\(|\bround\(|\bparseInt\(|\bint\(|(?<!:)//(?=\s*\w+\s*$)|\.quantize\("),
    ("money or hours in numbers that are not exact", r"\*\s*0?\.\d+|/\s*100\b|\*\s*1\.\d+|\bfloat\(|parseFloat\("),
    ("an average of averages, or a wrong denominator", r"\baverage\w*|\bavg\w*|\bmean\w*|/\s*[\w.$]+\.length\b|/\s*len\("),
    ("zero, empty, or missing replaced by a default", r"\|\|\s*(?:\d|['\"\[{])|\bor\s+(?:\d+|['\"\[{])|\.get\([^()\n]*,\s*[^()\n]+\)"),
    ("today's value used for a past record, such as a price, rate, team, or role", r"\b(?:current|latest|today)\w*\b|\.(?:rate|price|team|role|plan|level|tariff)\b(?!\s*[:=][^=])"),
    ("only part of the rows, or a wrong order", scout.LIST_CAP.pattern + r"|\.sort\(\s*\)|\bsorted\([\w.]+\)"),
    ("rows counted twice by a join or a second list", r"\bJOIN\b|\.flatMap\(|\.concat\(|\bextend\("),
    ("an old saved or cached copy that wins", r"localStorage|sessionStorage|\bcache\w*|\bmemo\w*|lru_cache"),
    ("one name in two spellings", r"toLowerCase\(|\.lower\(|\.trim\(|\.strip\(|casefold"),
    ("shared data changed in place", r"\.splice\(|^\s*[\w.]+\.(?:reverse|sort)\(|\.pop\(|\bdel\s+\w+\["),
])
PEOPLE = re.compile(r"\bid['\"]?\s*[:=]\s*['\"]([\w.@-]+)['\"](?=[^{}\n]{0,200}?\brole['\"]?\s*[:=]\s*['\"](\w+)['\"])")
ANSWER = re.compile(r"^\s*(done|n/?a|not run|planned)\b\s*[:|-]\s*(.*)$", re.I | re.S)
COMMAND = re.compile(r"`[^`]{4,}`|\b(?:python3?|node|npm|npx|pnpm|yarn|curl|pytest|go|cargo|dotnet|bundle|rails|php|mvn|gradle|flutter|swift|make|git|psql|sqlite3)\s+\S+|\b(?:probe|walk|reconcile|impact)\.py\b")
PLACE = re.compile(r"([\w\u0080-\uffff./ -]*[\w-]\.\w{1,10}):(\d+)")
FILLER = re.compile(r"^(?:ok|yes|done|works?|fine|handled|n/?a|not applicable|does not apply|see above|same as above|checked|tested|verified|it works|no|none|todo|tbd)[.!]?$", re.I)
INTERNAL = re.compile(r"\b(?:worksheet|scout\.py|impact\.py|finish\.py|cases\.py|work\.py|probe\.py|walk\.py|build mode|fix mode|SKILL\.md)\b", re.I)


def words_of(name):
    return [w.lower() for w in scout.split_words(name)]


class Row:
    def __init__(self, key, title, places=(), proof="any", fixed=False):
        self.title, self.places, self.proof = title, list(places), proof
        plain = re.sub(r"\d+", "", title + "".join(self.places))
        self.key = key if fixed else f"{key}-{hashlib.sha1(plain.encode()).hexdigest()[:4]}"

    def data(self):
        return {"key": self.key, "title": self.title, "places": self.places, "proof": self.proof}


class Project:
    """The files of one project, read once."""

    def __init__(self, root, request):
        self.root, self.request = root, request
        self.sources, self.unread, _, _ = impact.load(root, [])
        self.code = [s for s in self.sources if s.ext in CODE and impact.group_of(s.rel, s.ext) == "code"]
        self.server = [s for s in self.code if not re.search(r"(^|/)(public|static|client|web|frontend|components|pages|ui)/", s.rel)] or self.code
        nouns = {w for w in re.findall(r"[a-z]{4,}", request.lower())}
        self.nouns = {re.sub(r"(?:ies|es|s)$", "", w) for w in nouns} - set("with that when they their this from have want make please should would like also into only them then some what which there were been about after before user users page screen feature change check".split())

    def near(self, text):
        """How many nouns of the request a text shares."""
        low = text.lower()
        return sum(1 for noun in self.nouns if noun in low)

    def scan(self, pattern, sources=None):
        for src in self.code if sources is None else sources:
            for n, line in enumerate(src.lines):
                if len(line) < 1000 and "</" not in line and not impact.COMMENT_ONLY.match(line) and not scout.IMPORT.search(line):
                    m = pattern.search(line)
                    if m:
                        yield src, n, line, m

    def actions(self, wanted):
        """Functions, routes, and commands whose name says that they change a record."""
        found = OrderedDict()
        for src in self.server:
            names = [(m.group(g), src.line_no(m.start(g))) for m in scout.DECLARE.finditer(src.text) for g in ("name", "var", "method")
                     if m.group(g) and (g != "var" or re.search(r"=>|\bfunction\b|\blambda\b", src.line(m.start(g))))]
            names += [(m.group(1), src.line_no(m.start())) for m in re.finditer(r"(?:add_parser\(|\bcase\s+|\.command\(|command\s*===?\s*)['\"]([\w-]{3,30})['\"]", src.text)]
            names += [(label, int(where.rsplit(":", 1)[1])) for label, where in scout.code_routes(src) if not label.startswith("GET")]
            for name, line in names:
                parts = words_of(re.sub(r"^(?:POST|PUT|PATCH|DELETE|ALL) ", "", name))
                verb = next((w for w in ["".join(parts[:2]), "_".join(parts[:2]), *(parts if "/" in name else parts[:1])] if w in wanted), None)
                if parts and parts[0] in {"set", "change", "update", "adjust", "edit", "put"} and set(parts) & LIMIT_NOUNS and "capacity" in wanted:
                    verb = "capacity"
                if not verb and name.startswith("DELETE ") and "delete" in wanted:
                    verb = "delete"
                if verb and not set(parts) & SCREEN_WORDS and len(src.lines[line - 1]) < 1000:
                    found.setdefault((verb, tuple(p for p in parts if p not in {verb, "id", "api"})), (name, src, line, verb))
        return sorted(found.values(), key=lambda row: -self.near(row[0] + " " + row[1].rel + " " + row[1].lines[row[2] - 1]))


# --- values that stand for a state --------------------------------------------

FIELD_VALUE = re.compile(r"\b(\w*(?:status|state|stage|phase|decision))\b['\"\])]*\s*(?:===?|!==?|:|=>|=|\bin\b|\bIN\b|\beq\()\s*[\[({]?\s*((?:['\"][\w -]{2,24}['\"](?!\s*[\])]?\s*:)\s*,?\s*)+)", re.I)


def value_sets(sources):
    """Return {field: {value: count}} for fields such as status, from code and from saved records."""
    found = defaultdict(lambda: defaultdict(int))
    for src in sources:
        if src.ext in scout.DOCS | {".css"} or impact.group_of(src.rel, src.ext) == "translation":
            continue
        weight = 1 if impact.group_of(src.rel, src.ext) == "code" else 0.2
        for m in FIELD_VALUE.finditer(src.text):
            for value in re.findall(r"['\"]([\w -]{2,24})['\"]", m.group(2)):
                found[m.group(1).lower()][value] += weight
    return {f: dict(v) for f, v in found.items() if len(v) >= 2 and sum(v.values()) >= 2}


def main_values(project, given):
    if given:
        return None, impact.parse_values(given)
    sets = value_sets(project.sources)
    if not sets:
        return None, []
    field = max(sets, key=lambda f: (sum(project.near(v) for v in sets[f]), sum(sets[f].values())))
    return field, sorted(sets[field], key=lambda v: -sets[field][v])[:12]


def silent_readers(root, values, added=None):
    result = impact.scan(root, values, added, None, [])
    decide, _, _, _ = impact.split_places(result["places"], values, added)
    reads = [f"{s.rel}:{n + 1} reads {impact.snippet(s, n, 70)}" for s, n, _ in result["reads"]]
    return decide, reads, impact.shared_companions(result, added) if added else []


# --- rows ---------------------------------------------------------------------

def at(src, line):
    return f"{src.rel}:{line}"


def shown(src, n):
    return f"{src.rel}:{n + 1}  {impact.snippet(src, n, 90)}"


def distinct(hits, cap, by=lambda src, n, line, m: src.rel):
    out = OrderedDict()
    for hit in hits:
        out.setdefault(by(*hit), hit)
    return list(out.values())[:cap]


def common_rows(project):
    """Rows for build, prove, and plan. The order is the order of harm."""
    rows, p = [], project
    acts = p.actions(ACTION_OF)
    for name, src, line, verb in acts[:7]:
        rows.append(Row("action", f"`{name}` acts on the same records: {ACTION_OF[verb]}?", [shown(src, line - 1)], "changed"))
    if len(acts) > 7:
        rows.append(Row("actions", "The same question for these other actions", [f"{name}  {at(src, line)}" for name, src, line, _ in acts[7:19]]))
    if NEW_THING.search(p.request):
        rows.append(Row("own", "The new thing that a person makes or joins: can they SEE where it stands, CHANGE it, and TAKE IT BACK, each from the normal screen or command? Can staff do each of these for them? Answer for all of them"))
    limits = distinct(sorted((h for h in p.scan(LIMIT, p.server) if not re.search(r"\bnow\b|Date\b|\w+At\b|_at\b|timedelta", h[2])), key=lambda h: -p.near(h[2] + h[0].rel)), 3, lambda s, n, line, m: (s.rel, n // 12))
    if limits:
        rows.append(Row("limit", "This limit is checked and then used. Two requests at the same moment: does only one get the last one, also if the old code already had the hole?", [shown(s, n) for s, n, _, _ in limits], "run"))
    time_words = r"deadline|expire|hour|minute|until|within|before|late|offer|hold|wait|remind|ساع|مهلة|موعد|خلال"
    times = distinct(p.scan(TIME_RULE), 5, lambda s, n, line, m: (m.group().lower() if re.search(r"[A-Za-z]{4}", m.group()) else s.rel))
    if times:
        rows.append(Row("time", "Time rules that exist. Does a new or changed deadline ever end after a cut-off, inside quiet hours, or after the thing itself begins? Take the worst case, made just before the cut-off, at night. Write the LATEST moment that the new code can print or accept, beside the start and the cut-off. A test of an answer after the end is not enough", [shown(s, n) for s, n, _, _ in times], "latest" if re.search(time_words, p.request, re.I) else "any"))
    jobs = distinct([(s, 0, s.lines[0], None) for s in p.code if JOB.search(s.rel)] + list(p.scan(JOB_LINE)), 5)
    if jobs:
        rows.append(Row("job", "A job may run late, twice, or not at all. Does the rule still hold when it does, for example an offer that ended an hour ago but was not cleaned up?", [at(s, n + 1) for s, n, _, _ in jobs], "run"))
    tells = distinct(sorted(p.scan(TELLS), key=lambda h: -p.near(h[2] + h[0].rel)), 5)
    if tells or re.search(r"wait|approv|request|offer|book|reserv|cancel|reject|انتظار|موافق|إلغاء|حجز", p.request, re.I):
        rows.append(Row("tell", "Who waits for something here, and is told when it ends, is refused, runs out, or is taken over? Name each person and the message", [shown(s, n) for s, n, _, _ in tells]))
    field, values = p.values
    if values:
        decide, reads, _ = silent_readers(p.root, values)
        silent = [f"{d.at}  {d.risk}" for d in decide if d.group == "code"][:8] + reads[:4]
        if silent:
            rows.append(Row("values", f"`{field or 'status'}` has {', '.join(values)}. If you add a value, each of these places must know it. If you add none, say so", silent))
    rows += document_rows(p) + role_rows(p) + saved_rows(p) + screen_rows(p)
    return rows


def document_rows(p):
    rows = []
    for src in p.sources:
        if src.ext not in scout.DOCS or re.search(r"changelog|license|contributing", src.rel, re.I):
            continue
        lines = [n for n, line in enumerate(src.lines) if RULE_LINE.search(line) and len(line.strip()) > 20 and not line.lstrip().startswith(("#", "```", "npm ", "node "))]
        if len(lines) >= 2:
            lines = sorted(sorted(lines, key=lambda n: -p.near(src.lines[n]))[:8])
            rows.append((sum(p.near(src.lines[n]) for n in lines), Row("rules", f"Does each of these written rules in {src.rel} still hold? Name the ones that this work touches", [shown(src, n) for n in lines])))
    return [row for _, row in sorted(rows, key=lambda r: -r[0])[:3]]


def role_rows(p):
    hits = distinct((h for h in p.scan(scout.STRONG, p.server) if re.search(r"role|admin|owner|permission|authoriz", h[2], re.I)), 4)
    return [Row("access", "The wrong role, and the right role with someone else's record, call the server directly. Is each refused, and does no answer or export show them more?", [shown(s, n) for s, n, _, _ in hits], "run")] if hits else []


def saved_rows(p):
    kept = saved_data(p.root)
    return [Row("saved", "Records that exist already do not have the new data. What does its absence mean, and does an old record still work?", kept)] if kept else []


def saved_data(root):
    out = []
    for rel, full in finish.inventory(root).items():
        if not KEPT.search(rel) or scout.TEST.search(rel):
            continue
        count = ""
        if rel.endswith((".json", ".csv", ".jsonl", ".ndjson")):
            text = scout.read(root, rel) or ""
            with contextlib.suppress(ValueError):
                data = json.loads(text) if rel.endswith(".json") else [line for line in text.splitlines() if line.strip()][rel.endswith(".csv"):]
                if isinstance(data, dict):
                    lists = {k: len(v) for k, v in data.items() if isinstance(v, (list, dict))}
                    count = "  " + ", ".join(f"{k} {n}" for k, n in list(lists.items())[:6])
                else:
                    count = f"  {len(data)} records" if isinstance(data, list) else ""
        out.append(rel + count)
    return out[:8]


def screen_rows(p):
    rows = []
    langs = finish.translations([s.rel for s in p.sources], lambda rel: scout.read(p.root, rel) or "")
    if langs:
        names = sorted({lang for table in langs.values() for lang in table})
        rows.append(Row("language", f"The app speaks {', '.join(names)}. Is every new text there in each of them, errors and exports included?", list(langs)[:3]))
    else:
        native = [s.rel for s in p.code if s.ext in scout.JS | scout.MARKUP and (lambda a, b: a >= 3 and a >= 0.6 * b)(*finish.language_share(s.text, s.ext))]
        if native:
            rows.append(Row("language", "People read this app in another script than Latin. Is every new text in their language, errors and exports included?", native[:4]))
    caps = [(s, m.start()) for s in p.server for m in scout.LIST_CAP.finditer(s.text) if next(g for g in m.groups() if g) not in {"0", "1", "2", "3"}]
    if caps:
        rows.append(Row("list", "This list shows only some rows. Can a person reach and act on the first row after the cut?", [f"{s.at(o)}  {scout.quote(s.line(o), 80)}" for s, o in caps[:4]], "run"))
    if any(s.ext in SCREENS for s in p.sources):
        rows.append(Row("screen", "The changed screen at 360 pixels, with a long name, an empty list, an error, and a page that was open before the change", [s.rel for s in p.sources if s.ext in SCREENS and s.ext != ".css"][:4], "run"))
    return rows


def case_rows(project, kinds):
    table, rows = cases.load(), []
    for kind in kinds:
        for line in table[kind]["lines"]:
            cells = [c.strip() for c in line.strip("|").split(" | ")]
            if line.startswith("| ") and any(cells[0].startswith(k) for k in KEY_CASES.get(kind, ())):
                rows.append(Row(f"case-{kind}", f"{cells[0]}. Expected: {cells[1]}"))
    return rows


def kinds_for(request, given):
    if given:
        return [cases.pick(w, cases.load()) for w in re.split(r"[,\s]+", given) if w]
    return [kind for kind, words in KIND_WORDS.items() if re.search(words, request, re.I)][:4]


def fix_rows(project):
    p = project
    rows = [Row("see", "Before any edit: the exact steps or command that show the fault, and the wrong result", proof="run"),
            Row("right", "The right result, worked out by hand from the rows. Give the figures")]
    near = sorted(p.code, key=lambda s: -(2 * p.near(s.rel) + p.near(s.text)))
    chosen = [s for s in near if p.near(s.rel + s.text)][:12] or near[:12]
    for title, pattern in SUSPECTS.items():
        hits = distinct(p.scan(re.compile(pattern, re.I if "JOIN" not in pattern else 0), chosen), 5, lambda s, n, line, m: (s.rel, n))
        if hits:
            rows.append(Row("guess", f"Is it {title}? A yes in one place is a question for the other places", [shown(s, n) for s, n, _, _ in hits], "guess"))
    rows = rows[:2] + rows[2:11]
    names = [(name, s, line) for s in p.code for name, line in [(m.group(g), s.line_no(m.start(g))) for m in scout.DECLARE.finditer(s.text) for g in ("name", "var", "method") if m.group(g)] if p.near(name) and len(name) > 4]
    if len(names) > 1:
        rows.append(Row("twice", "These work with the same thing. Which of them give the same number or decision by another way, and do they agree now?", [f"{name}  {at(s, line)}" for name, s, line in names[:12]]))
    rows.append(Row("causes", "Every separate cause, one per line: `cause: <one sentence> | test: <name of the new test>`. Do they explain the whole difference, to the last unit?", proof="causes"))
    kept = saved_data(p.root)
    rows.append(Row("stored", "What was already saved, sent, closed, or paid with the fault? Say how many and which, with the wrong and the right figure. Do not change them", kept, "run" if kept else "any"))
    rows.append(Row("still-open", "Which page, total, or period is still OPEN and uses the same old rule, such as this month's pay? Repair it in this work, or name it first in the reply"))
    rows.append(Row("repair", "If saved records need repair: the new code goes live first, then this exact command, then this check. Write the command. It must be safe to run twice, and it is not yours to run on live data", proof="command"))
    rows.append(Row("old-state", "The person's old state: browser storage, a cached copy, a record made before the fix. Does it show the right result too?"))
    return rows


def build_rows(project, mode, kinds):
    if mode == "fix":
        return fix_rows(project)
    rows = common_rows(project)
    covered = {"status": "A new value"}
    tests = Row("tests", "One test for each new rule and each refusal. Name them. Each fails without the change", proof="test")
    return rows[:MAX_ROWS - 1 - min(6, 3 * len(kinds))] + [r for r in case_rows(project, kinds) if r.title not in covered][:6] + ([tests] if mode == "build" else [])


# --- proof commands -----------------------------------------------------------

def running(project):
    """How to start this app on another port, as far as the files tell."""
    text = "\n".join(s.text for s in project.code)
    port = re.search(r"PORT\w*['\"\]) ,]*(?:\?\?|\|\||,|or)?\s*['\"]?(\d{4,5})\b", text) or re.search(r"\blisten\(\s*(\d{4,5})|\bport\s*[=:]\s*(\d{4,5})", text)
    _, declared, _, _ = scout.read_manifests(project.root, [r for r in finish.inventory(project.root) if "/" not in r])
    start = next((f"{tool} {name}" for tool, name, folder in declared if name in {"start", "dev", "serve"}), None)
    with contextlib.suppress(OSError, ValueError, AttributeError):
        own = json.loads((project.root / "package.json").read_text("utf-8")).get("scripts", {}).get(start.split()[-1], "")
        start = own if re.fullmatch(r"(?:node|python3?|deno|bun)\s[\w ./:=-]+", own) else start  # Without npm between, the saved process id is the server's own.
    test = next((f"{tool} {name}" for tool, name, folder in declared if name.startswith("test")), None)
    if not test:
        told = [m for s in project.sources if s.ext in scout.DOCS for m in re.findall(r"`([^`\n]*(?:unittest|pytest|\btest\b)[^`\n]*)`", s.text)]
        test = next((t for t in told if COMMAND.search(t)), "python3 -m unittest" if any(s.ext == ".py" and scout.TEST.search(s.rel) for s in project.sources) else None)
    return start, test, next((g for g in port.groups() if g), None) if port else None, "PORT" in text


def identity(project):
    text = "\n".join(s.text for s in project.server)
    header = re.search(r"headers?(?:\.get)?\s*[\[(.]\s*['\"](x-[\w-]*(?:user|id|person|account|role)[\w-]*)['\"]", text, re.I)
    people = OrderedDict()
    for src in project.sources:
        for name, role in PEOPLE.findall(src.text) if not scout.TEST.search(src.rel) and src.ext not in SCREENS else []:
            people.setdefault(role, []).append(name)
    chosen = [n for role, names in people.items() for n in OrderedDict.fromkeys(names)][:0]
    for names in people.values():
        chosen += list(OrderedDict.fromkeys(names))[:2]
    return header.group(1).lower() if header else None, chosen[:6]


def sample_id(project, route):
    stem = next((re.sub(r"s$", "", part) for part in route.split(" ", 1)[-1].split("/") if part and not part.startswith(":") and part != "api"), "")
    for src in project.sources:
        if stem and stem in (src.rel + src.text[:4000]).lower() and (src.ext == ".json" or "store" in src.rel or "data" in src.rel or "seed" in src.rel):
            ids = re.findall(r"\bid['\"]?\s*:\s*['\"]([\w-]*\d[\w-]*)['\"]", src.text)
            if ids:
                return ids[len(ids) // 2]
    return "<id of a test record>"


def write_probe(project, folder, routes):
    header, people = identity(project)
    if not routes or not header or not people:
        return None
    _, _, port, _ = running(project)
    roles = {name: {"headers": {header: name}} for name in people}
    fill = {route: re.sub(r":\w+", sample_id(project, route), route.split(" ", 1)[-1], count=1) for route in routes}
    verb = lambda route: route.split(" ")[0] if " " in route else "POST"  # noqa: E731
    spec = {"base": f"http://localhost:{4999 if port else '<port>'}", "roles": {**roles, "visitor": {}},
            "access": [{"name": route, "method": verb(route), "path": fill[route], "json": {}, "expect": {"<who may>": "allow", "*": "refuse"}} for route in routes[:4]],
            "race": [{"name": f"twice at once: {route}", "as": people[0], "times": 10, "method": verb(route), "path": fill[route], "json": {}, "succeed": 1} for route in routes[:4]]}
    path = folder / "probe.json"
    path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def proof_commands(project, folder, routes, functions):
    start, test, port, by_setting = running(project)
    quoted, copy = shlex.quote(str(project.root)), shlex.quote(str(folder / "try"))
    out = [f"rm -rf {copy} && cp -R {quoted} {copy}      # try things in this copy, never in the project"]
    if test:
        out.append(f"cd {quoted} && {test}")
    if start:
        out.append(f"cd {copy}")
        out.append(f"{'PORT=4999 ' if by_setting else ''}{start} > ../server.log 2>&1 & echo $! > ../server.pid")
        probe = write_probe(project, folder, routes)
        if probe:
            out.append(f"python3 {shlex.quote(str(HERE / 'probe.py'))} {shlex.quote(str(probe))}      # first fill in who may, the ids, and the body")
        if any(s.ext in SCREENS for s in project.sources):
            out.append(f"python3 {shlex.quote(str(HERE / 'walk.py'))} http://localhost:{4999 if by_setting else port or '<port>'}/ --out {shlex.quote(str(folder / 'pictures'))}")
        out.append(f"kill $(cat {shlex.quote(str(folder / 'server.pid'))})      # only this process, never pkill or killall")
    for name, src, line, _ in functions[:2]:
        path = None if start and routes else write_race(folder, name, src, line)
        if path:
            out.append(f"{'python3' if src.ext == '.py' else 'node'} {shlex.quote(str(path))}      # {name}, 8 at once. First fill in ARGS and the count")
    return out


RACE_PY = """import sys, threading
sys.dont_write_bytecode = True
sys.path.insert(0, {root!r})
from {module} import {name} as act

ARGS = lambda i: ({params})  # fill in: a different person for each i, the same limited thing
results, gate = [], threading.Barrier(8)

def one(i):
    gate.wait()
    try:
        results.append(("ok", act(*ARGS(i))))
    except Exception as error:
        results.append(("refused", repr(error)))

threads = [threading.Thread(target=one, args=(i,)) for i in range(8)]
[t.start() for t in threads]; [t.join() for t in threads]
print(sum(r[0] == "ok" for r in results), "of 8 succeeded", results)
# fill in: load the data and print how many places are taken now
"""
RACE_JS = """import {{ {name} as act }} from {file!r}

const args = (i) => [{params}] // fill in: a different person for each i, the same limited thing
const results = await Promise.allSettled(Array.from({{ length: 8 }}, async (_, i) => act(...args(i))))
console.log(results.filter((r) => r.status === 'fulfilled').length, 'of 8 succeeded', results.map((r) => r.reason?.message ?? 'ok'))
// fill in: read the data and print how many places are taken now
"""


def write_race(folder, name, src, line):
    """A small script that calls one function eight times at the same moment."""
    params = re.search(re.escape(name) + r"\s*(?::[^=(]*)?=?\s*(?:async\s*)?\(([^)]*)\)", " ".join(src.lines[line - 1:line + 6]))
    names = [re.sub(r"[:=].*", "", p).strip() for p in params.group(1).split(",")] if params else []
    names = [p for p in names if re.fullmatch(r"[A-Za-z_]\w*", p) and p != "self"]
    copy = folder / "try"
    if src.ext == ".py":
        text = RACE_PY.format(root=str(copy), module=re.sub(r"\.py$", "", src.rel).replace("/", "."), name=name, params=", ".join(names) + ("," if names else ""))
    elif src.ext in {".js", ".mjs"} and re.search(rf"\bexport\b[^\n]*\b{re.escape(name)}\b", src.text):
        text = RACE_JS.format(file=str(copy / src.rel), name=name, params=", ".join(names))
    else:
        return None
    path = folder / f"race-{name}{'.py' if src.ext == '.py' else '.mjs'}"
    if not path.exists():
        path.write_text(text, encoding="utf-8")
    return path


def limited(project):
    """Functions that hold a limit check, for a race when the change adds no action of its own."""
    out = []
    for src, n, line, _ in project.scan(LIMIT, project.server):
        above = [(m.group("name") or m.group("var") or m.group("method"), src.line_no(m.start())) for m in scout.DECLARE.finditer(src.text) if src.line_no(m.start()) <= n + 1]
        if above and not re.search(r"\bnow\b|Date\b", line):
            out.append((above[-1][0], src, above[-1][1], "limit"))
    return out[:2]


# --- open ---------------------------------------------------------------------

def worksheet(rows, mode, request, folder):
    how = "done: <what proves it: the name of a test, a command -> what you saw, or file:line>"
    out = [f"# Worksheet: {mode}", "", f"Request: {scout.clean(request, 400)}", "", "Answer each row after its `answer:`, as one of these:", f"  {how}",
           "  n/a: <why it cannot happen here>", "  not run: <what stopped you>"] + (["  planned: <where the plan covers it>"] if mode == "plan" else [])
    out += [f"Then write the reply to the user in {folder / 'reply.md'} and close.", ""]
    return "\n".join(out + [text for number, row in enumerate(rows, 1) for text in row_text(number, row)])


def row_text(number, row):
    need = {"run": " (needs a test or a command)", "test": " (needs test names)", "command": " (needs the command, or n/a)", "guess": " (answer yes: or no: and how you know)",
            "latest": " (needs a test or a command, and the latest moment as a clock time, such as 09:59)",
            "changed": " (needs a test, or the changed line. If it needs no change, answer n/a: and why)"}.get(row.proof, "")
    return [f"{number}. [{row.key}] {row.title}{need}"] + [f"   - {scout.printable(place)}" for place in row.places] + ["   answer:", ""]


def summary(project):
    """The few lines of the map that are always worth reading."""
    result = scout.scan(project.root, [scout.Term(n) for n in sorted(project.nouns, key=len, reverse=True)[:12]])
    out = [f"PROJECT {scout.clean(project.root.name)}: " + "; ".join(result["stack"][:2] or ["no known manifest"])]
    out += scout.section("COMMANDS", scout.command_rows(result["declared"] or result["usual"]), 4)
    out += scout.section("READ FIRST", scout.guidance(result["files"]), 6)
    out += scout.section("CODE THAT MATCHES THE REQUEST", scout.candidate_rows(scout.code_first(result["candidates"], 8)), 8)
    return out


def open_work(args):
    root = folder_of(args.repo)
    request = args.request.strip()
    if len(request) < 8:
        raise scout.BadInput("--request needs the user's own words")
    folder = Path(args.out).expanduser().resolve() if args.out else Path(tempfile.mkdtemp(prefix="guided-work-"))
    if folder == root or root in folder.parents:
        raise scout.BadInput("--out must be a folder outside the project")
    if folder.exists() and any(folder.iterdir()):
        raise scout.BadInput(f"{folder} is not empty. Name a new folder")
    folder.mkdir(parents=True, exist_ok=True)
    project = Project(root, request)
    project.values = main_values(project, args.siblings)
    kinds = kinds_for(request, args.kinds)
    rows = build_rows(project, args.mode, kinds)
    with contextlib.redirect_stdout(io.StringIO()):
        finish.start(root, folder / "before")
    changed = [[name, line.rel, at_line] for name, line, at_line, _ in project.actions({**ACTION_OF, **dict.fromkeys(CREATES)})]
    job = {"repo": str(root), "mode": args.mode, "request": request, "values": project.values[1], "kinds": kinds, "actions": sorted({c[0] for c in changed}),
           "sets": {f: sorted(v) for f, v in value_sets(project.sources).items()}, "rows": [r.data() for r in rows]}
    (folder / "job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    text = worksheet(rows, args.mode, request, folder)
    (folder / "worksheet.md").write_text(text, encoding="utf-8")
    print("\n".join(summary(project)))
    print(f"\nWORKSHEET, {len(rows)} rows, saved in {folder / 'worksheet.md'}. A copy of the project is in {folder / 'before'}.\n")
    print(text)
    print("MORE CASES: " + (f"python3 {shlex.quote(str(HERE / 'cases.py'))} {' '.join(kinds)}" if kinds else f"python3 {shlex.quote(str(HERE / 'cases.py'))}"))
    print(f"CLOSE WITH: python3 {shlex.quote(str(HERE / 'work.py'))} close {shlex.quote(str(folder))}")
    return 0


# --- close --------------------------------------------------------------------

def folder_of(name):
    root = Path(name).expanduser().resolve()
    if not root.is_dir():
        raise scout.BadInput(f"not a folder: {name}")
    return root


def read_answers(text):
    found = {}
    for block in re.split(r"(?m)^(?=\d+\. \[)", text):
        m = re.match(r"\d+\. \[([\w-]+)\]", block)
        if m and "answer:" in block:
            found[m.group(1)] = re.split(r"(?m)^## ", block.split("answer:", 1)[1])[0].strip()
    return found


class Judge:
    """Decides whether an answer holds up."""

    def __init__(self, change, mode):
        self.change, self.mode, self.uses = change, mode, defaultdict(list)
        self.tests = {r: change.new(r) for r in change.after if scout.TEST.search(r)}
        self.fresh_tests = {r: "\n".join(t for _, t in change.lines(r)[0]) for r in self.tests if r in change.touched}

    def names_test(self, text, fresh=False):
        pool = "\n".join((self.fresh_tests if fresh else self.tests).values())
        parts = re.findall(r"['\"`\u201c]([^'\"`\u201d]{6,})['\"`\u201d]", text) + re.findall(r"\b(?:test_\w+|Test\w+|test\w*[A-Z]\w+)\b", text) + [text.strip(" .")]
        parts += [p.strip(" .") for p in re.split(r"[;,]|\btest:", text)]
        return any(len(p) >= 6 and p in pool for p in parts)

    def bad_place(self, text):
        """Return (has a real place, message for a wrong one)."""
        real = False
        for name, line in PLACE.findall(text):
            name = name.strip().split(" ")[-1] if name.strip() not in self.change.after else name.strip()
            match = next((r for r in self.change.after if r == name or r.endswith("/" + name)), None)
            if match is None:
                continue
            lines = self.change.new(match).split("\n")
            if not 0 < int(line) <= len(lines) or not lines[int(line) - 1].strip():
                return False, f"{name}:{line} is not a line with code"
            real = True
        return real, ""

    def near_change(self, text):
        """Is a named line within 12 lines of something this work changed?"""
        for name, line in PLACE.findall(text):
            for rel in self.change.touched:
                if rel.endswith(name.strip().split(" ")[-1]) and any(abs(n - int(line)) <= 12 for n, _ in self.change.lines(rel)[0]):
                    return True
        return False

    def problem(self, row, answer):
        """Say what is wrong with one answer, or return an empty string."""
        if row["proof"] == "causes":
            return self.causes(answer)
        if row["proof"] == "guess":
            m = re.match(r"\s*(?:done:\s*)?(yes|no)\b\W*(.*)", answer, re.I | re.S)
            return "" if m and len(m.group(2).split()) >= 5 else self.bad_place(answer)[1] or "answer yes: or no: and how you know, in five words or more"
        m = ANSWER.match(answer)
        if not m:
            return "no answer" if not answer.strip() else "start with done:, n/a:, or not run:"
        kind, text = m.group(1).lower().replace("/", ""), " ".join(m.group(2).split())
        tested = kind == "done" and self.names_test(text)
        named = re.findall(r"\btest_\w+", text) if kind == "done" else []
        ghost = next((n for n in named if not any(re.search(rf"\b{n}\b", body) for body in self.tests.values()) and not any(n in rel for rel in self.tests)), None)
        if ghost:
            return f"there is no test named {ghost} in this project"
        if not text or not tested and (FILLER.match(text) or re.search(r"<[^>]*>$|^<", text) or len(text.split()) < (2 if kind == "done" else 4)):
            return "say it in words that fit this app"
        same = self.uses[(kind, re.sub(r"\W+", " ", text.lower()))]
        same.append(row["key"])
        if len(same) > 3:
            return "the same words answer more than three rows. Answer this one for itself"
        if kind == "planned":
            return "" if self.mode == "plan" else "planned is only for a plan"
        if kind != "done":
            return "each change needs its tests" if row["proof"] == "test" and kind == "na" else ""
        place, wrong = self.bad_place(text)
        if wrong:
            return wrong
        command = COMMAND.search(text) and len(re.split(r"->|→|: |\bgave\b|\bshows?\b|\bshowed\b|\bprinted\b|\bsaw\b", text, maxsplit=1)[-1].split()) >= 2 and re.search(r"->|→|: |\bgave\b|\bshow|\bprinted\b|\bsaw\b", text)
        if row["proof"] == "command":
            return "" if COMMAND.search(text) else "write the exact command"
        if row["proof"] == "test":
            return "" if self.names_test(text, True) else "name tests that this work added. None of these words are in a changed test file"
        if row["proof"] == "latest" and not CLOCK.search(text):
            return "write the latest moment that the new code can print or accept, as a clock time, beside the start and the cut-off"
        if tested or command:
            return ""
        if row["proof"] == "changed" and self.mode == "build" and place and not self.near_change(text):
            return "this work changed nothing there. Name a test that covers it, or answer n/a: and why it needs no change"
        if row["proof"] in {"run", "latest"}:
            return "reading the code is not enough here. Name a test, or a command -> what you saw"
        return "" if place else "add the proof: a test name, a command -> what you saw, or file:line"

    def causes(self, answer):
        lines = [line for line in answer.splitlines() if re.match(r"\s*[-*]?\s*cause\s*:", line, re.I)]
        if not lines:
            return "write one line per cause: cause: ... | test: ..."
        for line in lines:
            cause, _, test = re.sub(r"^\s*[-*]?\s*cause\s*:", "", line, flags=re.I).partition("|")
            if len(cause.split()) < 4:
                return "say each cause in one sentence"
            if not self.names_test(re.sub(r"^\s*tests?\s*:", "", test, flags=re.I), True):
                return f"the cause \"{scout.clean(cause, 50)}\" has no new test. Each separate cause needs its own"
        return ""


def late_rows(project, job, change):
    """Rows that only the finished change can raise."""
    rows, routes = [], []
    before = set(job["actions"])
    new = [a for a in project.actions({**ACTION_OF, **dict.fromkeys(CREATES)}) if a[0] not in before and a[1].rel in change.touched]
    for rel in change.touched:
        old = finish.routes_of(rel, change.old(rel)) if rel not in change.added else set()
        routes += [r for r in sorted(finish.routes_of(rel, change.new(rel)) - old) if not r.startswith("GET")]
    if new and job["mode"] == "build":
        rows.append(Row("new-twice", "New actions. Each one twice at the same moment, and against its opposite: one effect, and a true message for the second?", [f"{name}  {at(src, line)}" for name, src, line, _ in new[:8]], "run", True))
    for field, values in value_sets(project.sources).items():
        old = job["sets"].get(field, [])
        for value in [v for v in values if v not in old][:3] if old else []:
            decide, reads, shared = silent_readers(project.root, old[:15], value)
            places = [f"{d.at}  {d.risk or d.kind}" for d in decide][:10] + reads[:5] + shared
            if places:
                rows.append(Row("left-" + re.sub(r"\W+", "-", value), f"`{value}` is new in `{field}`. These places know the old values and not this one. Change each, or say why it is right", places, fixed=True))
    return rows, routes, new


def look_rows(look):
    return [Row("look", scout.clean(text, 300)) for text in OrderedDict.fromkeys(look) if not text.startswith("the project has tests")][:8]


def check_reply(folder, job, open_rows):
    path = folder / "reply.md"
    text = path.read_text("utf-8", "replace").strip() if path.is_file() else ""
    if not text:
        return [f"write the reply to the user in {path}, then send exactly that"], []
    problems, look = [], []
    count = len(text.split())
    if count > 230 and job["mode"] != "plan":
        problems.append(f"the reply has {count} words. Say it in 200")
    asked, answered = len(re.findall(r"[\u0600-\u06ff]", job["request"])), len(re.findall(r"[\u0600-\u06ff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if asked > 10 and answered < latin / 2:
        problems.append("the user wrote in Arabic, and the reply does not")
    elif asked < 3 and answered > latin:
        problems.append("the user did not write in Arabic, and the reply does")
    words = sorted(set(m.group().lower() for m in INTERNAL.finditer(text)))
    if words:
        problems.append(f"the reply uses words of this skill: {', '.join(words)}")
    if len(set(name for name, _ in PLACE.findall(text)) | set(re.findall(r"\b[\w/-]+\.(?:js|ts|tsx|jsx|py|rb|php|java|kt|cs|go|swift|dart|css|html)\b", text))) > 4 and job["mode"] != "prove":
        problems.append("the reply lists files. Say what people can do now")
    if not re.search(r"not (?:run|checked|tested|tried)|untested|(?:did|have|has|was|were)(?: not|n't) (?:\w+ )?(?:run|check|test|tri)|لم |ما اتجرب|متجرب|ما جرب|مجربتش|ماجربتش|ما اتأكد|غير مجرب", text, re.I):
        (problems if open_rows else look).append("the reply does not say what was not run")
    return problems, look


def reply_shape(mode, waiting):
    shapes = {"fix": "right answer first, with the figure, and anything still open that is wrong now | what to do now, in order, with the exact command | each cause in one line | what else it affected: saved, sent, or paid, with figures | not run",
              "prove": "finished or not | each finding: who is hurt, how to see it, where | what held up, one line | not run", "plan": "the parts and their order | open decisions, each with your recommendation"}
    print("REPLY SHAPE, at most 200 words: " + shapes.get(mode, "what each person can do now | proof, observed | not run | open, with your recommendation"))
    if waiting:
        print("Name as not run: " + "; ".join(waiting[:6]))


def close_work(args):
    folder = Path(args.repo).expanduser().resolve()
    try:
        job = json.loads((folder / "job.json").read_text("utf-8"))
        text = (folder / "worksheet.md").read_text("utf-8")
    except (OSError, ValueError):
        raise scout.BadInput(f"{args.repo} is not a work folder. Pass the folder that open printed") from None
    change = finish.since_copy(folder_of(job["repo"]), folder / "before")
    project = Project(change.root, job["request"])
    fail, look, added = finish.review(change)
    quiet = job["mode"] in {"prove", "plan"}
    if quiet:
        fail, look, added = [f"this request allows no change: {d}" for d in finish.differences(change)], [], []
    late, routes, functions = ([], [], []) if quiet else late_rows(project, job, change)
    if not routes and functions:  # One route may serve several actions: /requests/:id/:action.
        known = [label for src in project.server for label, _ in scout.code_routes(src) if not label.startswith("GET") and ":" in label]
        routes = [re.sub(r"(:\w+)/:\w+$", rf"\1/{scout.split_words(name)[0]}", label) for name, *_ in functions[:2] for label in known if re.search(r":\w+/:\w+$", label) or name.lower() in label.lower()]
    functions = functions or limited(project)
    known = {row["key"] for row in job["rows"]}
    fresh = [row for row in late + look_rows(look) if row.key not in known]
    if fresh:
        text = text.rstrip() + ("\n\n" if "## Raised by" in text else "\n\n## Raised by the change itself\n\n") + "\n".join(t for i, row in enumerate(fresh, len(job["rows"]) + 1) for t in row_text(i, row))
        job["rows"] += [row.data() for row in fresh]
        (folder / "worksheet.md").write_text(text, encoding="utf-8")
        (folder / "job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    current = {row.key: row.places for row in late + look_rows(look)}
    answers, judge, wrong, waiting = read_answers(text), Judge(change, job["mode"]), [], []
    for number, row in enumerate(job["rows"], 1):
        if row["key"].startswith(("look-", "left-", "new-")) and row["key"] not in current:
            continue  # The code changed and the question is gone.
        answer = answers.get(row["key"], "")
        if re.match(r"\s*not run\b", answer, re.I):
            waiting.append(scout.clean(row["title"], 90))
        problem = judge.problem(row, answer)
        if problem:
            wrong.append((number, row, problem))
    if len(waiting) > NOT_RUN_LIMIT:
        wrong.append(("-", None, f"{len(waiting)} rows are not run. Run more of them with the commands below. If something really stops you, leave them and name each in the reply"))
    replies, notes = check_reply(folder, job, waiting)
    for row in dict.fromkeys(fail):
        print(f"FIX    {scout.printable(row)}")
    for number, row, problem in wrong[:40]:
        print(f"ROW {number}  {problem}" + (f": {scout.clean(row['title'], 110)}" if row else ""))
        for place in current.get(row["key"], [])[:10] if row else []:
            print(f"        {scout.printable(place)}")
    for row in replies:
        print(f"REPLY  {row}")
    for row in notes:
        print(f"LOOK   {row}")
    for row in added:
        print(f"ADDED  {scout.printable(row)}. Remove what nobody asked for")
    if fail or wrong or replies:
        if any(row and row["proof"] in {"run", "latest", "causes", "test"} for _, row, _ in wrong) or len(waiting) > NOT_RUN_LIMIT:
            print("\nPROOF COMMANDS for this app")
            for line in proof_commands(project, folder, routes, functions):
                print("  " + scout.printable(line))
        print()
        reply_shape(job["mode"], waiting)
        print(f"NOT CLOSED: {len(fail)} to fix, {len(wrong)} rows, {len(replies)} in the reply. Answer in {folder / 'worksheet.md'}, then run close again.")
        return 1
    print(f"CLOSED: {len(job['rows'])} rows answered, {len(waiting)} not run. Send {folder / 'reply.md'} as it is.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="examples:\n  python3 scripts/work.py open . --mode build --request 'Let staff cancel their own claim'\n"
                                            "  python3 scripts/work.py open . --mode fix --request 'The overview says 5, the list shows 3'\n"
                                            "  python3 scripts/work.py close /tmp/guided-work-ab12\n"
                                            "exit codes: 0 opened or closed, 1 rows or faults are left, 2 bad input")
    parser.add_argument("action", choices=("open", "close"))
    parser.add_argument("repo", help="open: the project folder. close: the work folder that open printed")
    parser.add_argument("--mode", choices=MODES, default="build", help="default build")
    parser.add_argument("--request", default="", metavar="TEXT", help="open: the user's own words, in any language. Add English nouns from the code if they differ")
    parser.add_argument("--siblings", metavar="A,B", help="open: the statuses or roles that exist, when the guess is wrong")
    parser.add_argument("--kinds", metavar="A,B", help="open: kinds of change, as cases.py lists them")
    parser.add_argument("--out", metavar="DIR", help="open: a new work folder outside the project (default: a temporary one)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        return open_work(args) if args.action == "open" else close_work(args)
    except (scout.BadInput, SystemExit) as error:
        print(f"work: {error}", file=sys.stderr)
        return 2
    except Exception as error:  # Exit 1 means work is left, so a failure must not use it.
        print(f"work: could not finish ({type(error).__name__}: {scout.clean(str(error))})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
