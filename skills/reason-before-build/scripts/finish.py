#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Check a finished change for the faults that slip through a passing build.

Run "start" before the first edit to keep a copy of the project outside it.
Run "check" before the reply. It compares the two and reports files left behind,
missing or untranslated text, shared styles changed for one page, weakened tests,
assumptions under confirmed rules, and everything the change added. It writes
only to the folder given with --save, and never uses the network.
"""

import argparse
import difflib
import hashlib
import json
import os
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scout  # noqa: E402

SKIP = {".git", ".hg", ".svn", "node_modules", "bower_components", ".venv", "venv", "Pods", "Carthage", ".next", ".nuxt", ".turbo", ".dart_tool",
        ".gradle", "DerivedData", ".build", "site-packages", ".terraform", ".angular", ".expo", ".svelte-kit", ".parcel-cache"}
MAX_FILES = 20000
MAX_HASH = 20_000_000
STYLE = {".css", ".scss", ".less"}
TEXT = scout.CODE | scout.DOCS | scout.MARKUP | scout.LABELS | STYLE | {".toml", ".ini", ".cfg", ".env", ".sh", ".snippet", ".mod", ".csv", ".lock", ""}
LEFT = re.compile(r"(^|/)(__pycache__|playwright-report|test-results|\.nyc_output|\.pytest_cache|\.playwright-mcp|\.mypy_cache|\.ruff_cache|screenshots?)/|\.(log|pid|tmp|temp|bak|orig|rej|swp|pyc|trace)$"
                  r"|(^|/)(nohup\.out|\.DS_Store|core|\.coverage)$|(^|/)(tmp|temp|scratch|debug|screenshot|shot|before|after)[-_\w]*\.(png|jpe?g|webp|gif|pdf|txt|json|html|js|mjs|cjs|py|sh|zip|csv)$", re.I)
SHOT = re.compile(r"\.(png|jpe?g|webp|webm|mp4)$", re.I)
STORE = re.compile(r"\.(db|sqlite3?|sqlite3?-(wal|shm|journal)|db-(wal|shm|journal))$|(^|/)(data|db|storage|store|uploads?)/[^/]+\.(json|csv|ndjson|jsonl)$", re.I)
STOP = re.compile(r"^(<{7}|>{7}) |\bdebugger\b\s*;?\s*$|\b(?:describe|it|test|context)\.only\(|\bfdescribe\(|\bfit\(|\bbreakpoint\(\)|\bpdb\.set_trace\(|\bbinding\.pry\b|\bbyebug\b|\bvar_dump\(|\bdd\(")
TALK = re.compile(r"\bconsole\.(?:log|debug)\(|^\s*print\(|\bSystem\.out\.print|\bNSLog\(|\bdebugPrint\(")
UNDONE = re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b|lorem ipsum|not implemented|coming soon", re.I)
ASSERT = re.compile(r"\bassert\w*\b|\bexpect\(|\bshould\b|\brequire\.\w+\(|#expect\b", re.I)
SKIPPED = re.compile(r"\b(?:it|test|describe)\.(?:skip|todo)\(|\bx(?:it|describe|test)\(|@(?:unittest|pytest\.mark)\.skip|@pytest\.mark\.xfail|\bt\.Skip\(|@Disabled\b|@Ignore\b|\bskip:\s*true|\bXCTSkip\b", re.I)
SETTLED = re.compile(r"confirm|decid|decision|\brules?\b|polic|requirement|agreed|approved|مؤكد|قرار|قواعد|سياس|متفق", re.I)
UNSURE = re.compile(r"assum|open question|to confirm|not confirmed|unconfirmed|pending|\?|افتراض|غير مؤكد|سؤال", re.I)
LANGS = set("""ar en fr de es it pt nl sv da nb no fi pl cs sk hu ro bg el ru uk tr fa he ur hi bn ta te ml mr gu pa th vi id ms zh ja ko sw am az
hy ka kk uz ky sq sr hr sl lt lv et is ga ca eu gl af zu fil tl ku ps sd ne si my km lo mn""".split())
NATIVE = {"ar": "\u0600-\u06ff\u0750-\u077f", "fa": "\u0600-\u06ff", "ur": "\u0600-\u06ff", "ku": "\u0600-\u06ffA-Za-z", "ps": "\u0600-\u06ff", "he": "\u0590-\u05ff", "ru": "\u0400-\u04ff",
          "uk": "\u0400-\u04ff", "bg": "\u0400-\u04ff", "el": "\u0370-\u03ff", "hi": "\u0900-\u097f", "bn": "\u0980-\u09ff", "th": "\u0e00-\u0e7f", "ta": "\u0b80-\u0bff",
          "zh": "\u4e00-\u9fff", "ja": "\u3040-\u30ff\u4e00-\u9fff", "ko": "\uac00-\ud7af", "am": "\u1200-\u137f", "hy": "\u0530-\u058f", "ka": "\u10a0-\u10ff"}
FOREIGN = re.compile("[" + "".join(OrderedDict.fromkeys(v.replace("A-Za-z", "") for v in NATIVE.values())) + "]")
PLURAL = re.compile(r"[._](zero|one|two|few|many|other)$")
AR_FORMS = ("zero", "one", "two", "few", "many", "other")
HOLE = re.compile(r"\{\{\s*[\w.]+\s*\}\}|\$\{\s*[\w.]+\s*\}|%\{\w+\}|%\(\w+\)[sd]|\{\s*[\w.]*\s*\}|%(?:\d+\$)?[sd@]|(?<![\w:]):[a-z_]{2,}\b")
CALL = re.compile(r"(?<![\w.])(?:i18n\.t|I18n\.t|i18next\.t|intl\.t|\$t|\$_|t|__|trans|translate)\(\s*(['\"])([A-Za-z][\w\-]*(?:\.[\w\-]+)+)\1")
CAP = 12


# --- the two states -----------------------------------------------------------

def inventory(root):
    """Return {relative path: absolute path} for the files of a project, junk folders included."""
    out = OrderedDict()
    for here, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not os.path.islink(os.path.join(here, d)))
        for name in sorted(files):
            full = os.path.join(here, name)
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            if len(out) >= MAX_FILES:
                raise scout.BadInput(f"more than {MAX_FILES} files. Pass the folder of one package.")
            out[os.path.relpath(full, root).replace(os.sep, "/")] = full
    return out


def digest(path):
    size = os.path.getsize(path)
    if size > MAX_HASH:
        return f"{size}:{os.stat(path).st_mtime_ns}"
    with open(path, "rb") as source:
        return hashlib.sha256(source.read()).hexdigest()


def is_text(rel):
    return os.path.splitext(rel)[1].lower() in TEXT


def start(root, save):
    target = Path(save).expanduser().resolve()
    if target == root or root in target.parents:
        raise scout.BadInput("--save must be a folder outside the project")
    if target.exists() and any(target.iterdir()):
        raise scout.BadInput(f"{save} is not empty. Name a new folder.")
    (target / "files").mkdir(parents=True, exist_ok=True)
    marks = {}
    for rel, full in inventory(root).items():
        marks[rel] = digest(full)
        raw = scout.read_bytes(full) if is_text(rel) and not re.search(r"(^|/)\.env", rel) else None
        if raw is not None:
            copy = target / "files" / rel
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(raw)
    (target / "marks.json").write_text(json.dumps(marks), encoding="utf-8")
    print(f"Kept a copy of {len(marks)} files. Before the reply, run: check <repo> --since {save}")
    return 0


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=60)
    return done.stdout if done.returncode == 0 else None


class Change:
    """What differs between the two states."""

    def __init__(self, root, before, after, old_text, note):
        self.root, self.after, self.note = root, after, note
        self.added = [r for r in after if r not in before]
        self.removed = [r for r in before if r not in after]
        self.edited = [r for r in after if r in before and before[r] != after[r]]
        self._old_text, self._cache = old_text, {}

    def old(self, rel):
        return self._old_text(rel) or ""

    def new(self, rel):
        if rel not in self._cache:
            self._cache[rel] = (scout.read(self.root, rel) or "") if is_text(rel) else ""
        return self._cache[rel]

    def lines(self, rel):
        """Return ([(line number, added line)], [removed line])."""
        if ("d", rel) not in self._cache:
            old, new = self.old(rel).split("\n") if rel not in self.added else [], self.new(rel).split("\n") if rel in self.after else []
            plus, minus = [], []
            for tag, a, b, c, d in difflib.SequenceMatcher(None, old, new, autojunk=len(old) > 3000).get_opcodes():
                if tag != "equal":
                    minus += old[a:b]
                    plus += [(n + 1, new[n]) for n in range(c, d)]
            self._cache[("d", rel)] = ([(n, t) for n, t in plus if t.strip()], [t for t in minus if t.strip()])
        return self._cache[("d", rel)]

    @property
    def touched(self):
        return [r for r in self.added + self.edited if is_text(r) and not LEFT.search(r) and not re.search(r"(lock\.(json|ya?ml)|\.lock|\.min\.\w+)$", r)]


def since_copy(root, folder):
    base = Path(folder).expanduser().resolve()
    try:
        before = json.loads((base / "marks.json").read_text("utf-8"))
    except (OSError, ValueError):
        raise scout.BadInput(f"{folder} holds no copy made by start") from None
    after = {rel: digest(full) for rel, full in inventory(root).items()}
    return Change(root, before, after, lambda rel: scout.read(base / "files", rel), "compared with the copy made at the start")


def since_commit(root):
    top = git(root, "rev-parse", "--show-prefix")
    if top is None or git(root, "rev-parse", "HEAD") is None:
        raise scout.BadInput("no starting point. Run start before the edit and pass --since, or use a git repository with a commit.")
    prefix = top.decode().strip()
    raw = (git(root, "status", "--porcelain=v1", "-z", "-uall", "--no-renames", "--", ".") or b"").decode("utf-8", "replace")
    before, after = {}, {}
    for row in raw.split("\0"):
        if len(row) < 4:
            continue
        state, rel = row[:2], row[3:][len(prefix):] if row[3:].startswith(prefix) else row[3:]
        if (root / rel).is_file():
            after[rel] = "new"
        if state != "??" and "A" not in state:
            before[rel] = "old"
    tracked = (git(root, "ls-files", "-z") or b"").decode("utf-8", "replace").split("\0")
    for rel in tracked:
        if rel and rel not in before and rel not in after and (root / rel).is_file():
            before[rel] = after[rel] = "same"

    def old_text(rel):
        body = git(root, "show", f"HEAD:{prefix}{rel}")
        return body.decode("utf-8", "replace").replace("\r\n", "\n") if body is not None and b"\0" not in body[:4096] else None
    return Change(root, before, after, old_text, "compared with the last commit, so earlier uncommitted edits are included")


# --- translations -------------------------------------------------------------

STRING = re.compile(r"'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`", re.S)
TOKEN = re.compile(r"(?P<note>//[^\n]*|/\*.*?\*/|(?m:^\s*#[^\n]*))|(?P<str>" + STRING.pattern + r")|(?P<word>[A-Za-z_$][\w$-]*)|(?P<mark>[{}\[\](),:;])|\n", re.S)


def literal_entries(text):
    """Read nested keys from object literals in JSON, JS, TS, or Python. Returns [(path, value or None, line)]."""
    out, stack, key, line, last = [], [], None, 1, 0
    ready = False
    for m in TOKEN.finditer(text):
        line += text.count("\n", last, m.start())
        last = m.start()
        kind, body = m.lastgroup, m.group()
        if kind in {None, "note"}:
            continue
        if body == "{":
            path = (stack[-1][1] if stack else ()) + ((key,) if key is not None else ())
            stack.append(("{", path))
            key, ready = None, True
        elif body in "[(":
            stack.append((body, stack[-1][1] if stack else ()))
            key, ready = None, False
        elif body in "}])":
            if stack:
                stack.pop()
            key, ready = None, False
        elif body == ",":
            key, ready = None, bool(stack) and stack[-1][0] == "{"
        elif body == ";":
            key, ready = None, bool(stack) and stack[-1][0] == "{"
        elif ready and kind in {"str", "word"} and re.match(r"\s*:(?!:)", text[m.end():m.end() + 20]):
            key, ready = (body[1:-1] if kind == "str" else body), False
        elif kind == "str" and key is not None and stack and stack[-1][0] == "{":
            out.append((stack[-1][1] + (key,), body[1:-1], line))
            key = None
    return out


def yaml_entries(text):
    out, stack = [], []
    for number, line in enumerate(text.split("\n"), 1):
        m = re.match(r"^(\s*)(['\"]?)([\w.\- ]+)\2:\s*(.*)$", line)
        if not m or line.lstrip().startswith("#"):
            continue
        depth = len(m.group(1))
        stack = [s for s in stack if s[0] < depth] + [(depth, m.group(3))]
        value = m.group(4).strip()
        if value and value not in "|>" and not value.startswith("#"):
            out.append((tuple(s[1] for s in stack), value.strip("'\""), number))
    return out


def entries(rel, text):
    ext = os.path.splitext(rel)[1].lower()
    if ext in {".yml", ".yaml"}:
        return yaml_entries(text)
    if ext in {".properties", ".strings"}:
        return [((m.group(1),), m.group(2), text.count("\n", 0, m.start()) + 1) for m in re.finditer(r"^\s*\"?([\w.\- ]+?)\"?\s*=\s*\"?([^\n]*?)\"?;?$", text, re.M)]
    if ext == ".po":
        return [((m.group(1),), m.group(2), text.count("\n", 0, m.start()) + 1) for m in re.finditer(r'^msgid "(.+)"\nmsgstr "(.*)"', text, re.M)]
    if ext == ".xml":
        return [((m.group(1),), m.group(2), text.count("\n", 0, m.start()) + 1) for m in re.finditer(r'<string name="([^"]+)"[^>]*>(.*?)</string>', text, re.S)]
    return [(p, v, n) for p, v, n in literal_entries(text) if not p[-1].startswith("@")]


def language_in(rel):
    """Return (language, path with the language replaced) when a file path names one."""
    if rel.endswith("values/strings.xml"):
        return "base", rel.replace("/values/", "/values-*/")
    found = [m for m in re.finditer(r"(?<![A-Za-z])([a-z]{2,3})(?:[-_](?:r?[A-Z]{2}|[A-Z][a-z]{3}))?(?=[/_.\-])", rel) if m.group(1) in LANGS]
    return (found[-1].group(1), rel[:found[-1].start()] + "*" + rel[found[-1].end():]) if found else (None, None)


def translations(files, read):
    """Return {group: {language: {key: (value, file, line)}}} for files per language and for objects that hold languages."""
    groups = defaultdict(lambda: defaultdict(dict))
    for rel in files:
        ext = os.path.splitext(rel)[1].lower()
        if scout.TEST.search(rel) or ext not in scout.LABELS | scout.JS | {".py", ".php"}:
            continue
        lang, group = language_in(rel)
        if lang and scout.LABEL_DIR.search(rel):
            rows = entries(rel, read(rel))
            if rows and all(p[0] == rows[0][0][0] for p, _, _ in rows) and rows[0][0][0] in LANGS and len(rows[0][0]) > 1:
                rows = [(p[1:], v, n) for p, v, n in rows]  # Rails puts the language at the top.
            groups[group][lang].update({".".join(p): (v, rel, n) for p, v, n in rows})
        elif ext in scout.JS | {".json", ".py"} and not lang:
            text = read(rel)
            if len(re.findall(r"\b(?:" + "|".join(sorted(LANGS)) + r")['\"]?\s*:", text)) < 2:
                continue
            for path, value, line in literal_entries(text):
                spot = next((i for i, part in enumerate(path) if part in LANGS), None)
                if spot is not None:
                    groups[f"{rel}#{'.'.join(path[:spot]) if spot + 1 < len(path) else 'pairs'}"][path[spot]][".".join(path[:spot] + path[spot + 1:])] = (value, rel, line)
    return {g: langs for g, langs in groups.items() if len(langs) > 1}


def plain_key(key):
    return PLURAL.sub("", key)


def check_translations(change, fail, look):
    now = translations(change.after, change.new)
    then = translations([r for r in change.after if r not in change.added] + change.removed, change.old) if now else {}
    known = {plain_key(k) for langs in now.values() for table in langs.values() for k in table}
    for group, langs in now.items():
        old = then.get(group, {})
        every = OrderedDict.fromkeys(k for table in langs.values() for k in table)
        bases = {plain_key(k) for k in every}
        gaps = 0
        for lang, table in langs.items():
            have = {plain_key(k) for k in table}
            missing = [k for k in bases - have]
            fresh = sorted(k for k in missing if not any(plain_key(o) == k for t in old.values() for o in t))
            gone = sorted(k for k in missing if k not in fresh and any(plain_key(o) == k for o in old.get(lang, {})))
            gaps += len(missing) - len(fresh) - len(gone)
            where = next(iter(table.values()), (None, group))[1]
            if fresh:
                fail.append(f"text added without its {lang} version in {where}: {', '.join(fresh[:6])}" + (f" +{len(fresh) - 6} more" if len(fresh) > 6 else ""))
            if gone:
                fail.append(f"text removed only from {lang} in {where}: {', '.join(gone[:6])}")
            check_values(lang, table, old.get(lang, {}), langs, fail, look)
        if gaps:
            look.append(f"{gaps} older translation gaps in {group}, not caused by this change")
    if not known:
        return
    for rel in change.touched:
        if os.path.splitext(rel)[1].lower() in scout.ROUTED and not scout.TEST.search(rel):
            used = OrderedDict((m.group(2), n) for n, line in change.lines(rel)[0] for m in CALL.finditer(line))
            for key, number in used.items():
                if plain_key(key) not in known and not any(k.startswith(key + ".") or k.endswith("." + key) for k in known):
                    fail.append(f"text key used but not defined: {key} at {rel}:{number}")


def check_values(lang, table, old, langs, fail, look):
    script = NATIVE.get(lang)
    for key, (value, rel, line) in table.items():
        if value is None or (key in old and old[key][0] == value):
            continue
        if script and re.search(r"[A-Za-z]{3}", HOLE.sub("", re.sub(r"https?://\S+|\b[A-Z]{2,}\b", "", value))) and not re.search(f"[{script}]", value):
            look.append(f"{lang} text is still in Latin letters: {key} = {scout.quote(value, 50)} ({rel}:{line})")
        for other, rows in langs.items():
            if other != lang and key in rows and rows[key][0] is not None and not PLURAL.search(key):
                mine, theirs = Counter(re.sub(r"\s", "", h) for h in HOLE.findall(value)), Counter(re.sub(r"\s", "", h) for h in HOLE.findall(rows[key][0]))
                if set(mine) != set(theirs):
                    sides = sorted([(lang, mine), (other, theirs)], key=lambda s: s[0])
                    fail.append(f"placeholders differ for {key} in {re.sub('#.*', '', rel) if rel == rows[key][1] else 'the language files'}: "
                                + ", ".join(f"{name} has {' '.join(sorted(holes)) or 'none'}" for name, holes in sides))
    if lang == "ar":
        forms = defaultdict(set)
        for key in table:
            if PLURAL.search(key) and key not in old:
                forms[plain_key(key)].add(PLURAL.search(key).group(1))
        for key, have in forms.items():
            if len(have) > 1 and set(AR_FORMS) - have:
                look.append(f"Arabic plural forms missing for {key}: {', '.join(f for f in AR_FORMS if f not in have)}")


# --- text in the wrong language -----------------------------------------------

BETWEEN = re.compile(r">([^<>{}]+)<|>([^<>{}=;()]+)$|^\s*([^<>{}=;()'\"`]+)<")
NOT_SHOWN = re.compile(r"\bimport\b|\brequire\(|\bconsole\.|\blog(?:ger)?\.|querySelector|getElementById|createElement\(|addEventListener|classList|className\s*=\s*['\"`][^'\"`]*$|setAttribute\(\s*['\"](?!aria-label|title|placeholder)|\bfetch\(|content-type|headers", re.I)
ATTR = re.compile(r"\b(?:class|className|id|href|src|type|name|for|htmlFor|role|rel|method|action|data-[\w-]+|key|style|value|viewBox|d|fill|stroke|lang|dir)\s*=\s*\{?\s*$|\bcase\s+$|[!=]==?\s*$")


def shown_text(line, ext):
    """Pieces of a line that a person would probably read on screen."""
    if NOT_SHOWN.search(line) or scout.COMMENT.match(line):
        return []
    out = []
    if ext in scout.MARKUP | {".jsx", ".tsx", ".vue", ".svelte", ".php", ".js", ".ts"}:
        out += [next(g for g in m.groups() if g) for m in BETWEEN.finditer(line)] if "<" in line or ext in scout.MARKUP else []
    for m in STRING.finditer(line):
        body = m.group()[1:-1]
        if ATTR.search(line[:m.start()]) or "<" in body:
            out += [t for t in re.findall(r">([^<>]+)<", body)] if "<" in body else []
            continue
        if FOREIGN.search(body) or re.match(r"[A-Z][a-z]+(?:[ .!?…]|$)", body) or re.fullmatch(r"[a-z]+(?: [a-z']+){2,}[.!?]?", body):
            out.append(body)
    return [t.strip() for t in out if re.search(r"[^\W\d_]{2}", re.sub(r"\$\{[^}]*\}|\{\{.*?\}\}|<%.*?%>|&\w+;", "", t))]


def language_share(text, ext):
    pieces = [t for line in text.split("\n")[:4000] if len(line) < 2000 for t in shown_text(line, ext)]
    return sum(1 for t in pieces if FOREIGN.search(t)), len(pieces)


def check_language(change, fail):
    """New Latin text on a page that people read in another script."""
    screens = scout.JS | scout.MARKUP | {".php", ".dart", ".swift", ".kt", ".py", ".rb"}
    totals = [0, 0]
    for rel in change.after:
        ext = os.path.splitext(rel)[1].lower()
        if ext in screens and not scout.TEST.search(rel) and rel not in change.added:
            a, b = language_share(change.old(rel) or change.new(rel), ext)
            totals = [totals[0] + a, totals[1] + b]
    project = totals[0] >= 5 and totals[0] >= 0.6 * totals[1]
    for rel in change.touched:
        ext = os.path.splitext(rel)[1].lower()
        if ext not in screens or scout.TEST.search(rel) or language_in(rel)[0] and scout.LABEL_DIR.search(rel):
            continue
        native, every = language_share(change.old(rel), ext) if rel not in change.added else (0, 0)
        if not (native >= 3 and native >= 0.6 * every or project and every < 3):
            continue
        other = {n for p, _, n in literal_entries(change.new(rel)) if any(part in LANGS and part not in NATIVE for part in p)} if re.search(r"\ben['\"]?\s*:", change.new(rel)) else set()
        bad = [(n, t) for n, line in change.lines(rel)[0] if n not in other and not re.search(r"\ben['\"]?\s*[:=]", line)
               for t in shown_text(line, ext) if not FOREIGN.search(t) and (rel in change.added or t not in change.old(rel)) and not re.fullmatch(r"[A-Z0-9 ._/:%+-]+|[\w.+-]+@[\w.-]+|https?://\S+", t)]
        for n, t in bad[:6]:
            fail.append(f"Latin text on a page written in another script: \"{scout.quote(t, 60)}\" at {rel}:{n}")


# --- styles, tests, documents, additions --------------------------------------

def css_rules(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return {re.sub(r"\s+", " ", m.group(1)).strip(): re.sub(r"\s+", " ", m.group(2)).strip()
            for m in re.finditer(r"([^{};@]+)\{([^{}]*)\}", text) if m.group(1).strip()}


def check_styles(change, look):
    pages = {r: change.new(r) for r in change.after if os.path.splitext(r)[1].lower() in scout.MARKUP | scout.JS and not scout.TEST.search(r)}
    for rel in change.touched:
        if os.path.splitext(rel)[1].lower() not in STYLE:
            continue
        old, new = css_rules(change.old(rel)) if rel not in change.added else {}, css_rules(change.new(rel))
        for selector, body in new.items():
            if old.get(selector) == body or rel in change.added:
                continue
            names = re.findall(r"\.([A-Za-z][\w-]*)", selector)
            if selector in old and names:
                users = [p for p, text in pages.items() if p not in change.touched and any(re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text) for n in names)]
                if users:
                    look.append(f"shared style changed: {selector} in {rel} is also used by {', '.join(users[:4])}" + (f" +{len(users) - 4} more" if len(users) > 4 else ""))
            elif not names and not re.search(r"[#\[]|^(from|to|\d+%)$", selector) and len(pages) > 1:
                look.append(f"{'changed' if selector in old else 'new'} style for every {selector} in {rel}. Every page that loads it changes")


def check_tests(change, look):
    code = [r for r in change.touched if os.path.splitext(r)[1].lower() in scout.CODE and not scout.TEST.search(r)]
    if sum(len(change.lines(r)[0]) for r in code) > 12 and any(scout.TEST.search(r) for r in change.after) and not any(scout.TEST.search(r) for r in change.touched):
        look.append("the project has tests, and none was added or changed for this")
    for rel in change.removed:
        if scout.TEST.search(rel):
            look.append(f"test file removed: {rel}")
    for rel in change.edited:
        if scout.TEST.search(rel):
            plus, minus = change.lines(rel)
            lost, gained = [t for t in minus if ASSERT.search(t)], [t for _, t in plus if ASSERT.search(t)]
            if len(lost) > len(gained):
                look.append(f"{rel} has {len(lost) - len(gained)} fewer checks than before")
            elif lost:
                look.append(f"an existing check changed in {rel}: {scout.quote(lost[0].strip(), 80)}. Say why its rule is no longer right")
    for rel in change.touched:
        if scout.TEST.search(rel):
            look += [f"a test is skipped at {rel}:{n}" for n, t in change.lines(rel)[0] if SKIPPED.search(t)][:3]


def check_documents(change, look):
    for rel in change.touched:
        if os.path.splitext(rel)[1].lower() not in scout.DOCS or rel in change.added and not SETTLED.search(change.new(rel)):
            continue
        fresh, heading, shown = {n for n, _ in change.lines(rel)[0]}, "", 0
        for n, line in enumerate(change.new(rel).split("\n"), 1):
            if re.match(r"#{1,6}\s|^\*\*.+\*\*:?$", line):
                heading = line.strip("#* :")
            elif n in fresh and SETTLED.search(heading) and not UNSURE.search(line) and not UNSURE.search(heading) and len(line.strip()) > 12 and shown < 4:
                look.append(f"written as settled under \"{scout.quote(heading, 40)}\": {scout.quote(line.strip(), 90)} ({rel}:{n}). Keep it only if the user or a source settled it")
                shown += 1


def packages(rel, text):
    name = os.path.basename(rel)
    if name in {"package.json", "composer.json"}:
        try:
            data = json.loads(text)
        except ValueError:
            return set()
        if not isinstance(data, dict):
            return set()
        return {k for part in ("dependencies", "devDependencies", "peerDependencies", "require", "require-dev") if isinstance(data.get(part), dict) for k in data[part]}
    if name == "requirements.txt":
        return set(re.findall(r"^\s*([A-Za-z][\w.\-]*)", text, re.M))
    if name == "go.mod":
        return set(re.findall(r"^\s*(?:require\s+)?([\w.\-]+\.\w+/\S+)\s+v", text, re.M))
    if name == "Gemfile":
        return set(re.findall(r"^\s*gem\s+['\"]([^'\"]+)", text, re.M))
    if name in {"pubspec.yaml", "Cargo.toml", "pyproject.toml", "Pipfile", "build.gradle", "build.gradle.kts", "pom.xml", "Podfile", "Package.swift"}:
        return {line.strip() for line in text.split("\n") if re.search(r"^\s+[\w-]+:\s*\^?[\d\"]|^[\w-]+\s*=\s*[\"{]|^\s*\"[\w\[\]-]+\s*[><=~]|implementation|<artifactId>|\bpod\b|\.package\(", line)}
    return None


def routes_of(rel, text):
    return {label for label, _ in scout.code_routes(scout.Source(rel, text))}


def additions(change, look):
    """List what the change adds, so extras nobody asked for are easy to see."""
    rows, routes, settings = [], [], []
    new_files = [r for r in change.added if not LEFT.search(r)]
    if new_files:
        rows.append("files: " + ", ".join(new_files[:10]) + (f" +{len(new_files) - 10} more" if len(new_files) > 10 else ""))
    for rel in change.added + change.edited:
        found = packages(rel, change.new(rel))
        if found is not None:
            extra = found - (packages(rel, change.old(rel)) or set() if rel not in change.added else set())
            if extra and rel not in change.added:
                look.append(f"new dependency in {rel}: {', '.join(sorted(extra)[:6])}. It needs a reason and the user's yes")
            continue
        if rel in change.touched and not scout.TEST.search(rel):
            before = change.old(rel) if rel not in change.added else ""
            routes += sorted(routes_of(rel, change.new(rel)) - routes_of(rel, before))
            pattern = r"process\.env\.(\w+)|os\.environ(?:\.get)?[\[(]['\"](\w+)|\bENV\[['\"](\w+)|getenv\(['\"](\w+)"
            settings += sorted({"".join(m) for m in re.findall(pattern, change.new(rel))} - {"".join(m) for m in re.findall(pattern, before)})
            lost = routes_of(rel, before) - routes_of(rel, change.new(rel))
            if lost:
                look.append(f"routes or screens no longer found in {rel}: {', '.join(sorted(lost)[:5])}. Removing one needs a yes")
    if routes:
        rows.append("routes or screens: " + ", ".join(list(OrderedDict.fromkeys(routes))[:10]))
    if settings:
        rows.append("settings: " + ", ".join(list(OrderedDict.fromkeys(settings))[:10]))
    return rows


def check_lines(change, fail, look):
    for rel in change.touched:
        is_test, doc = bool(scout.TEST.search(rel)), os.path.splitext(rel)[1].lower() in scout.DOCS
        plus, minus = change.lines(rel)
        for n, line in plus:
            if not doc and STOP.search(line):
                fail.append(f"left in the code: {scout.quote(line.strip(), 60)} at {rel}:{n}")
            elif not doc and not is_test and TALK.search(line) and not re.search(r"(^|/)(cli|bin|scripts?|tools?)/|server\.\w+$|main\.\w+$", rel):
                look.append(f"debug output at {rel}:{n}")
            elif not doc and UNDONE.search(line):
                look.append(f"unfinished note at {rel}:{n}: {scout.quote(line.strip(), 70)}")
            if scout.KNOWN_KEY.search(line):
                fail.append(f"a key or token is written at {rel}:{n}")
        if rel in change.edited and len(plus) > 30:
            def squash(rows):
                return Counter(re.sub(r"\s|['\";,]", "", t) for t in rows)
            same = sum((squash(t for _, t in plus) & squash(minus)).values())
            if same > 0.6 * len(plus):
                look.append(f"{rel} was mostly reformatted: {same} of {len(plus)} changed lines differ only in spacing or quotes")


def check_leftovers(change, fail, look):
    left = [r for r in change.added if LEFT.search(r)]
    pictures = [r for r in change.added if r not in left and SHOT.search(r) and (r.count("/") == 0 or not re.search(r"(^|/)(public|static|assets|images?|img|media|docs?|res|resources|icons?)/", r))]
    if left:
        fail.append("files left behind by the work: " + ", ".join(left[:8]) + (f" +{len(left) - 8} more" if len(left) > 8 else ""))
    if pictures:
        look.append("new pictures outside an assets folder: " + ", ".join(pictures[:6]))
    stored = [r for r in change.edited + change.added + change.removed if STORE.search(r)]
    if stored:
        look.append("saved data changed: " + ", ".join(stored[:6]) + ". If a test run did this, put the first copy back")
    gone = [r for r in change.removed if not scout.TEST.search(r) and not STORE.search(r)]
    if gone:
        look.append("files removed: " + ", ".join(gone[:8]) + ". Removing something people use needs a yes")


def differences(change):
    return [f"added {r}" for r in change.added] + [f"edited {r}" for r in change.edited] + [f"removed {r}" for r in change.removed]


def review(change):
    """Return (must be fixed, needs a decision, what the change added). work.py uses this too."""
    fail, look = [], []
    check_leftovers(change, fail, look)
    check_translations(change, fail, look)
    check_language(change, fail)
    check_lines(change, fail, look)
    check_styles(change, look)
    check_tests(change, look)
    check_documents(change, look)
    return fail, look, additions(change, look)


def check(root, since, read_only):
    change = since_copy(root, since) if since else since_commit(root)
    if read_only:
        touched = differences(change)
        for row in touched[:30]:
            print(f"FAIL  {scout.printable(row)}")
        print(f"{len(touched)} differences in a request that allows none, {change.note}." if touched else f"No differences, {change.note}.")
        return 1 if touched else 0
    fail, look, added = review(change)
    for word, rows in (("FAIL", fail), ("LOOK", look)):
        rows = list(OrderedDict.fromkeys(rows))
        for row in rows[:CAP * 2]:
            print(f"{word}  {scout.printable(row)}")
        if len(rows) > CAP * 2:
            print(f"      +{len(rows) - CAP * 2} more")
    for row in added:
        print(f"ADDED {scout.printable(row)}")
    if added:
        print("      Remove any part that nobody asked for.")
    plus, minus = (sum(len(change.lines(r)[i]) for r in change.touched) for i in (0, 1))
    print(f"{len(set(fail))} to fix, {len(set(look))} to look at. {len(change.added)} files added, {len(change.edited)} edited, {len(change.removed)} removed, +{plus} -{minus} lines, {change.note}.")
    return 1 if fail else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="examples:\n  python3 scripts/finish.py start . --save /tmp/before-change\n"
                                            "  python3 scripts/finish.py check . --since /tmp/before-change\n"
                                            "  python3 scripts/finish.py check . --since /tmp/before-change --read-only\n"
                                            "Without --since, check compares with the last git commit.\n"
                                            "FAIL needs a fix. LOOK needs a yes or no from you. ADDED lists new surface.\n"
                                            "exit codes: 0 nothing to fix, 1 findings, 2 bad input")
    parser.add_argument("action", choices=("start", "check"))
    parser.add_argument("repo", help="project folder")
    parser.add_argument("--save", metavar="DIR", help="start: new folder outside the project")
    parser.add_argument("--since", metavar="DIR", help="check: the folder that start filled")
    parser.add_argument("--read-only", action="store_true", help="check: any difference is a failure")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        root = Path(args.repo).expanduser().resolve()
        if not root.is_dir():
            raise scout.BadInput(f"not a folder: {args.repo}")
        if args.action == "start":
            if not args.save:
                raise scout.BadInput("start needs --save with a new folder outside the project")
            return start(root, args.save)
        return check(root, args.since, args.read_only)
    except scout.BadInput as error:
        print(f"finish: {error}", file=sys.stderr)
        return 2
    except Exception as error:  # Exit 1 means findings, so a failure must not use it.
        print(f"finish: could not finish ({type(error).__name__}: {scout.clean(str(error))})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
