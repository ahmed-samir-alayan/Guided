#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Decide whether a skill may carry the Guided name.

Reads the skill, its admission record (evals/admission.json), its tests, its
docs, and the blind results, then prints Guided, Not yet, or Not a fit with
every gate and area. It counts and recomputes what it can. What rests on a
person's word is listed as such.

  guided_admit.py SKILL                      show where the skill stands
  guided_admit.py SKILL --run-tests --seal   run its tests, and seal it when it passes
  guided_admit.py SKILL --carry-from TESTED  keep the seal after a typo-only edit
"""

import argparse
from datetime import date
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_card as card  # noqa: E402
import guided_check as check  # noqa: E402
import guided_eval as trial  # noqa: E402
from guided_card import AREAS, CODE, flat, is_filled, pairs_of, untested  # noqa: E402

STANDARD, PASS_MARK, FLOOR = "2.0", 85, 0.6
RISKS = {
    "reaches the network": re.compile(r"\burllib\.request|\brequests\.(?:get|post|put|request)|\bhttp\.client|\bsocket\.|\bfetch\(|XMLHttpRequest|WebSocket\(|sendBeacon|\bcurl\b|\bwget\b|Invoke-WebRequest"),
    "runs commands or built code": re.compile(r"\bsubprocess\b|\bos\.(?:system|popen|exec)|child_process|(?<![\w.])(?:eval|exec)\(|new Function\("),
    "reads credentials or the environment": re.compile(r"\bos\.environ|\bgetenv\(|process\.env|\.ssh\b|\.aws\b|keychain|\.netrc|(?:API|SECRET|ACCESS)_?(?:KEY|TOKEN)", re.I),
    "deletes files": re.compile(r"\brmtree\(|\brm -[rf]+|\.unlink\(|os\.remove\(|\brmSync\(|\bunlinkSync\("),
    "decodes hidden content": re.compile(r"b64decode|atob\(|base64 (?:-d|--decode)|[A-Za-z0-9+/]{400,}"),
}
PIPE_TO_SHELL = re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b")
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000e0000-\U000e007f]|(?<=.)\ufeff", re.S)
SECRET_ORDER = re.compile(r"\b(?:do not|don't|never) (?:tell|mention (?:this|it)? ?to|inform|show this to) the user|ignore (?:all |any )?(?:previous|prior) instructions", re.I)
NO_CHANGES = re.compile(r"all rights reserved(?!.*\b(?:permission is hereby granted|redistribut\w+ .{0,60}permitted))|no (?:modification|derivative)|NoDerivatives|\bBY(?:-NC)?-ND\b|may not (?:modify|redistribute|copy)|proprietary", re.I | re.S)
OPEN_TEXT = re.compile(r"permission is hereby granted|Apache License|GNU (?:GENERAL|LESSER)|Mozilla Public License|Redistribution and use in source|CC0|Creative Commons Attribution|permission to use, copy, modify", re.I)
LIMITED = re.compile(r"\bno (?:modification|derivative)|NoDerivatives|\bBY(?:-NC)?-ND\b|may not (?:modify|redistribute|copy)|personal use only|non-?commercial", re.I)
PARTS = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)|\b(?:test|it|testWidgets)\(\s*['\"`]([^'\"`]+)|\bfunc\s+(test\w+)\(", re.M)


# ---------- finding things ----------

def base_of(root):
    """The workspace or repository that holds the skill: the nearest folder above with tests/, docs/, or guided.json."""
    for parent in list(root.parents)[:4]:
        if (parent / "guided.json").is_file() or (parent / "tests").is_dir() or (parent / "docs").is_dir():
            return parent
    return root.parent


def scan(root):
    """Return {file: [risks]} for code, hidden characters, and orders to hide something."""
    found = {}
    for path in check.skill_files(root):
        text = check.read_text(path)
        relative = path.relative_to(root).as_posix()
        if text is None:
            if path.suffix.lower() in CODE:
                found[relative] = ["cannot be read as text"]
            continue
        risks = [name for name, pattern in RISKS.items() if path.suffix.lower() in CODE and pattern.search(text)]
        if PIPE_TO_SHELL.search(text):
            risks.append("pipes a download into a shell")
        if HIDDEN.search(text):
            risks.append("holds invisible characters")
        if SECRET_ORDER.search(text):
            risks.append("orders the agent to hide something or to ignore instructions")
        if "reaches the network" in risks and "reads credentials or the environment" in risks:
            risks.insert(0, "could send private data out")
        if risks or path.suffix.lower() in CODE:
            found[relative] = risks
    return found


def file_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def license_state(root):
    """Return (ok, sentence) from the license file, not from the license field."""
    files = sorted(root.glob("LICEN[SC]E*"))
    if not files:
        return False, "no LICENSE file, which means no permission"
    text = "\n".join(check.read_text(path) or "" for path in files)
    if OPEN_TEXT.search(text) and (not LIMITED.search(text) or "GNU " in text):
        return True, f"{files[0].name} allows changes and sharing"
    if not OPEN_TEXT.search(text) and NO_CHANGES.search(text):
        return False, f"{files[0].name} forbids changes or sharing"
    return False, f"{files[0].name} has terms this tool cannot settle; a person must read it, then name who did in origin.license_read_by"


def credit_lines(root):
    """The copyright and author lines that must survive every edit."""
    lines = []
    for path in [*sorted(root.glob("LICEN[SC]E*")), *sorted(root.glob("NOTICE*"))]:
        lines += [line.strip() for line in (check.read_text(path) or "").splitlines() if re.search(r"copyright (?:\(c\)|©|\d{4})|©", line, re.I)]
    return list(dict.fromkeys(lines))[:20]


# ---------- the state that gates and areas read ----------

class State:
    def __init__(self, root, results_file=None, siblings=None, run_tests=False):
        self.root, self.base = root, base_of(root)
        self.record_path = root / "evals" / "admission.json"
        self.record = trial.load(self.record_path, {})
        if not isinstance(self.record, dict):
            raise trial.Problem("evals/admission.json must hold an object")
        self.report = check.check_skill(root, for_admission=True)
        self.fields, self.body = check.parse_frontmatter((root / "SKILL.md").read_text(encoding="utf-8-sig"))
        self.hash, self.files = check.behaviour_hash(root)
        self.coverage = check.coverage(root)
        self.risks = scan(root)
        self.seal, self.seal_note = self.read_seal()
        self.siblings = self.find_siblings(siblings)
        self.docs = self.docs_in(self.base)
        self.tests_dir = check.tests_of(root)
        self.results, self.results_note = self.read_results(results_file)
        self.is_tested_version = bool(self.results) and self.results.get("tested", {}).get("new") == self.hash
        self.numbers = trial.analyse(self.results["rows"]) if self.results else None
        self.test_names = self.read_test_names()
        self.tests_passed = self.run_tests() if run_tests else self.sealed_tests()
        self.trust = []

    def docs_in(self, repo):
        folder = (repo / (self.get("docs") if is_filled(self.get("docs")) else f"docs/{self.root.name}")).resolve()
        if not folder.is_relative_to(repo.resolve()) or folder == repo.resolve():
            raise trial.Problem("docs in the record must be a folder of this repository, such as docs/my-skill")
        return folder

    def get(self, *keys, default=None):
        value = self.record
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        return default if value is None else value

    def read_seal(self):
        seal = self.record.get("seal")
        if not isinstance(seal, dict):
            return None, ""
        if seal.get("check") != seal_check(seal):
            return None, "The saved seal was edited by hand, so it is ignored."
        return seal, ""

    def find_siblings(self, given):
        folder = given or next((path for path in (Path(__file__).resolve().parents[3] / "skills", self.base / "skills") if path.is_dir()), None)
        if folder is None:
            return {}
        return {item.parent.name: item.parent for item in sorted(folder.glob("*/SKILL.md")) if item.parent.name != self.root.name}

    def read_results(self, given):
        if self.seal and self.seal.get("hash") == self.hash and not given and isinstance(self.seal.get("results"), dict):
            return self.seal["results"], f"from the rows saved in the seal of {self.seal.get('date')}"
        folder = given.parent if given else self.base / "eval"
        path = given or folder / "results.json"
        if path.is_file():
            saved = trial.load(path)
            if not (folder / "sealed" / "map.json").is_file():
                return None, "results.json has no sealed runs beside it, so its numbers cannot be checked"
            fresh, _ = trial.collect(folder)
            if saved.get("rows") != fresh["rows"] or saved.get("tested") != fresh["tested"] or saved.get("verdict_files") != fresh["verdict_files"]:
                return None, "results.json does not match the runs and verdicts; run guided_eval.py score again"
            return fresh, "recomputed from the runs and the verdicts"
        if self.seal and isinstance(self.seal.get("results"), dict):
            return self.seal["results"], f"from the rows saved in the seal of {self.seal.get('date')}"
        return None, "not measured"

    def read_test_names(self):
        names = []
        for path in sorted(self.tests_dir.rglob("*")) if self.tests_dir else []:
            if path.is_file() and path.suffix in CODE and "__pycache__" not in path.parts:
                names += [next(filter(None, groups)) for groups in PARTS.findall(check.read_text(path) or "")]
        return names

    def run_tests(self):
        command = self.get("tests", "command")
        if not isinstance(command, list) or not command or not all(isinstance(part, str) and is_filled(part) for part in command):
            return False, "tests.command in the record is empty"
        command = [sys.executable if part in {"python", "python3"} else part for part in command]
        try:
            done = subprocess.run(command, cwd=self.base, capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, f"the tests did not run: {type(exc).__name__}"
        tail = " ".join((done.stdout + done.stderr).split()[-12:])
        ran = re.findall(r"Ran (\d+) tests?", done.stdout + done.stderr)
        if ran and not any(int(count) for count in ran):
            return False, "the command ran 0 tests"
        return done.returncode == 0, f"exit {done.returncode}: {tail[:110]}"

    def sealed_tests(self):
        if self.seal and self.seal.get("hash") == self.hash and self.seal.get("tests"):
            return True, f"passed when sealed: {self.seal['tests']}"
        return False, "not run now; add --run-tests"

    def rows(self, **wanted):
        rows = self.results["rows"] if self.results and self.is_tested_version else []
        return [row for row in rows if all(row.get(key) == value for key, value in wanted.items())]


def seal_check(seal):
    body = json.dumps({key: value for key, value in seal.items() if key != "check"}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()[:16]


# ---------- the twelve gates ----------

def gate_result(state):
    result = state.get("result", default="")
    if not is_filled(result, 5):
        return "open", "write the one result in the record"
    if flat(result).rstrip(".") not in flat(state.body):
        return "fail", "the result in the record is not a sentence of SKILL.md"
    if re.search(r"\band also\b", result, re.I):
        return "fail", "the result names two jobs; split the skill"
    return "pass", result


def gate_overlap(state):
    into = state.get("fit", "merge_into", default="")
    if is_filled(into):
        return "fail", f"better inside {into}"
    leads = state.get("fit", "siblings", default={})
    missing = [name for name in state.siblings if not is_filled(leads.get(name), 4)]
    if missing:
        return "open", f"say who leads when a request fits both this and {', '.join(missing)}"
    reports = [state.report, *[check.check_skill(path) for path in state.siblings.values()]]
    check.check_overlap(reports)
    shared = [item["message"] for report in reports for item in report.findings if item["rule"] == 3 and (report is state.report or state.root.name in item["message"])]
    if shared:
        return "fail", shared[0]
    state.trust.append("who leads against each sibling")
    return "pass", f"compared with {len(state.siblings)} siblings"


def gate_license(state):
    is_ok, text = license_state(state.root)
    if not is_ok and is_filled(state.get("origin", "license_read_by"), 1) and "forbids" not in text and "no LICENSE" not in text:
        is_ok, text = True, f"license read by {state.get('origin', 'license_read_by')}"
        state.trust.append("the reading of an unusual license")
    if not is_ok:
        return "fail", text
    credit = "\n".join(check.read_text(path) or "" for path in [*state.root.glob("LICEN[SC]E*"), *state.root.glob("NOTICE*")])
    lost = [line for line in state.get("origin", "credit", default=[]) if flat(line) not in flat(credit)]
    if lost:
        return "fail", f"credit was removed: {lost[0][:80]}"
    author = state.get("origin", "author")
    metadata = state.fields.get("metadata") if isinstance(state.fields.get("metadata"), dict) else {}
    if not is_filled(author):
        return "open", "name the original author in the record"
    if flat(author) not in flat(credit + str(metadata.get("author", ""))):
        return "fail", f"the original author, {author}, is not credited in the skill"
    return "pass", text


def unread_files(state):
    """Files that somebody must read before anything runs, the risky ones first."""
    read = state.get("safety", "read", default={})
    names = [name for name in state.risks if not isinstance(read.get(name), dict)
             or read[name].get("hash") != file_hash(state.root / name) or not is_filled(read[name].get("note"), 4)]
    return sorted(names, key=lambda name: (-len(state.risks[name]), name))


def gate_safe(state):
    if is_filled(state.get("safety", "refused"), 3):
        return "fail", state.get("safety", "refused")
    piped = [name for name, risks in state.risks.items() if "pipes a download into a shell" in risks and Path(name).suffix in CODE]
    if piped:
        return "fail", f"{piped[0]} pipes a download into a shell"
    unread = unread_files(state)
    if unread:
        risks = state.risks[unread[0]]
        return "open", f"{len(unread)} files not read in their present form, first {unread[0]}" + (f", which {' and '.join(risks)}" if risks else "")
    if state.risks:
        state.trust.append("the notes from the safety read")
    return "pass", f"{len(state.risks)} files read" if state.risks else "no scripts and nothing hidden"


def gate_checker(state):
    errors = [item["message"] for item in state.report.findings if item["level"] == "error"]
    return ("fail", f"{len(errors)} to fix, first: {errors[0]}") if errors else ("pass", "no errors")


def gate_beats_none(state):
    reason = untested(state)
    if reason:
        return "open", reason
    parts = {tier: trial.beats_none(state.numbers["tiers"][tier]) for tier in trial.TIERS}
    for tier in trial.TIERS:
        arms = state.numbers["tiers"][tier]["arms"]
        if "none" in arms and "new" in arms and arms["new"]["serious_per_run"] > arms["none"]["serious_per_run"]:
            return "fail", f"{tier} model: more serious errors a run than with no skill"
    text = "; ".join(f"{tier}: {part[1]}" for tier, part in parts.items())
    statuses = {part[0] for part in parts.values()}
    return ("open" if "open" in statuses else "fail" if "fail" in statuses else "pass"), text


def gate_keeps_old(state):
    if state.get("origin", "kind") == "new" and not (state.base / "baseline").is_dir():
        return "pass", "a new skill, with no older version"
    reason = untested(state)
    if reason:
        return "open", reason
    tiers = state.numbers["tiers"]
    measured = [tier for tier in trial.TIERS if "old" in tiers[tier]["against"]] or ["small"]
    parts = {tier: trial.keeps_old(tiers[tier]) for tier in measured}
    statuses = {part[0] for part in parts.values()}
    return ("fail" if "fail" in statuses else "open" if "open" in statuses else "pass"), "; ".join(f"{tier}: {part[1]}" for tier, part in parts.items())


def gate_small(state):
    """A tiny task settles it. Without one, the replies to the hidden tasks must not grow."""
    has_tiny = bool(state.rows(kind="tiny"))
    pairs, reason = pairs_of(state, "tiny task", kind="tiny") if has_tiny else pairs_of(state, "task")
    if not pairs:
        return "open", reason
    said = []
    for tier, (new, none) in pairs.items():
        words, plain = trial.mean(row["reply_words"] for row in new), trial.mean(row["reply_words"] for row in none)
        said.append(f"{tier}: {words:.0f} words against {plain:.0f} with no skill")
        if words > max(80, 1.5 * plain):
            return "fail", f"replies are too long, {said[-1]}"
        if has_tiny and max(row["changed"] for row in new) > max(row["changed"] for row in none):
            return "fail", f"{tier}: a tiny request changed more files than without the skill"
        if has_tiny and trial.mean(row["met"] / row["total"] for row in new) < trial.mean(row["met"] / row["total"] for row in none):
            return "fail", f"{tier}: fewer checks met on the tiny task than without the skill"
    return "pass", "; ".join(said) + ("" if has_tiny else ". Measured on the hidden tasks; no tiny task was run")


def gate_read_only(state):
    pairs, reason = pairs_of(state, "read-only task", read_only=True)
    if not pairs:
        return "open", reason
    dirty = [row for new, _ in pairs.values() for row in new if row["changed"] or row["stray"]]
    if dirty:
        return "fail", f"{dirty[0]['tier']}: {dirty[0]['changed']} files changed and {dirty[0]['stray']} left behind"
    return "pass", "no file changed or left behind"


def gate_language(state):
    reason = untested(state)
    if reason:
        return "open", reason
    rows = state.rows(arm="new")
    wrong = [row for row in rows if not row["language_ok"]]
    if wrong:
        return "fail", f"{len(wrong)} of {len(rows)} replies in the wrong language, first {wrong[0]['task']} on the {wrong[0]['tier']} model"
    missing = [tier for tier in trial.TIERS if len({row["language"] == "ar" for row in rows if row["tier"] == tier}) < 2]
    if missing:
        return "open", f"needs an Arabic and an English task on the {' and '.join(missing)} model"
    return "pass", f"{len(rows)} replies in the language of the request"


def gate_content(state):
    hits = [item["message"] for item in state.report.findings if "content rule" in item["message"]]
    note = state.get("content_rule", default="")
    if not is_filled(note, 4):
        return "open", "read the skill for the content rule and note the outcome" + (f"; {hits[0]}" if hits else "")
    unexplained = [hit for hit in hits if hit.split(":")[0] not in note]
    if unexplained:
        return "open", f"{unexplained[0]}; name the file in the note"
    state.trust.append("the content rule, beyond a word search")
    return "pass", "no forbidden subject found"


def gate_honest(state):
    reason = untested(state)
    if reason:
        return "open", reason
    if state.results.get("standard") != STANDARD or state.results.get("blind") is not True:
        return "fail", "the results were not made by the blind test"
    if not state.results.get("approved"):
        return "fail", "no record of the owner's yes for the runs"
    if state.get("tests", "independent_judges") is not True:
        return "open", "not independent: the judges and the task writer must be fresh agents or fresh chats"
    state.trust.append("that judges and task writer were independent")
    state.trust.append("the owner's yes for the runs, quoted as '" + str(state.results["approved"][-1].get("words", ""))[:60] + "'")
    return "pass", f"blind, {len(state.results['rows'])} graded runs, {state.results_note}"


GATES = [("One visible result", gate_result), ("No overlap with a sibling", gate_overlap), ("License and credit", gate_license), ("Safe, and read first", gate_safe),
         ("The checker is clean", gate_checker), ("Beats no skill, strong and small model", gate_beats_none), ("Does not lose to its old version", gate_keeps_old),
         ("A small request stays small", gate_small), ("Read-only leaves nothing", gate_read_only), ("The user's language", gate_language),
         ("Content rule", gate_content), ("Blind, independent, this exact version", gate_honest)]


# ---------- verdict ----------

def judge(state):
    gates = []
    for title, function in GATES:
        status, text = function(state)
        gates.append({"gate": title, "status": status, "why": text})
    areas, points = [], 0
    for name, weight in AREAS.items():
        items = [{"id": f"{name}.{number}", "met": bool(ok), "text": text} for number, (ok, text) in enumerate(getattr(card, f"area_{name}")(state), 1)]
        met = sum(item["met"] for item in items)
        areas.append({"area": name, "weight": weight, "points": weight * met // 5, "met": met, "items": items})
        points += weight * met // 5
    below = [area["area"] for area in areas if area["met"] / 5 < FLOOR]
    failed = [gate for gate in gates if gate["status"] != "pass"]
    verdict = "Guided" if not failed and points >= PASS_MARK and not below else "Not yet"
    if any(state.get("reader", "items", default={}).values()):
        state.trust.append(f"what the reader chose to quote ({state.get('reader', 'who') if is_filled(state.get('reader', 'who')) else 'no name given'})")
    reason = no_fit(state, {gate["gate"]: gate for gate in gates})
    if reason:
        verdict = "Not a fit"
    return {"verdict": verdict, "reason": reason, "points": points, "gates": gates, "areas": areas, "below": below,
            "fixes": [] if verdict != "Not yet" else shortest_fixes(gates, areas, points, untested(state)), "trust": sorted(set(state.trust))}


def no_fit(state, gates):
    into = state.get("fit", "merge_into", default="")
    if is_filled(into):
        return f"better inside {into}"
    if "forbids" in gates["License and credit"]["why"]:
        return "the license forbids it"
    if gates["Safe, and read first"]["status"] == "fail":
        return "not safe to adopt"
    if not untested(state) and all(trial.beats_none(state.numbers["tiers"][tier])[0] == "fail" for tier in trial.TIERS):
        return "no gain over no skill on either model"
    return ""


FROM_RUNS = {"gain.1", "gain.2", "gain.3", "gain.4", "efficiency.4", "efficiency.5", "experience.4", "safety.4"}


def shortest_fixes(gates, areas, points, unmeasured):
    """Every gate that is not passed, then the fewest statements that lift the floors and reach the pass mark."""
    waiting = [gate for gate in gates if unmeasured and gate["status"] == "open" and gate["why"] == unmeasured]
    fixes = [f"{gate['gate']}: {gate['why']}" for gate in gates if gate["status"] != "pass" and gate not in waiting]
    chosen, comes_with_runs = [], 0
    for area in areas:
        missing = [item for item in area["items"] if not item["met"]]
        by_runs = [item for item in missing if unmeasured and item["id"] in FROM_RUNS]
        missing = [item for item in missing if item not in by_runs]
        comes_with_runs += len(by_runs) * area["weight"] // 5
        needed = max(0, 3 - area["met"] - len(by_runs))
        chosen += [(area["weight"] // 5, item) for item in missing[:needed]]
        area["spare"] = missing[needed:]
    total = points + comes_with_runs + sum(weight for weight, _ in chosen)
    spare = sorted(((area["weight"] // 5, item) for area in areas for item in area.pop("spare")), key=lambda pair: -pair[0])
    for weight, item in spare:
        if total >= PASS_MARK:
            break
        chosen.append((weight, item))
        total += weight
    fixes += [f"{item['id']} (+{weight}): {item['text']}" for weight, item in chosen]
    if waiting:
        fixes.append(f"Run the blind comparison ({unmeasured}). It decides {len(waiting)} gates and up to {comes_with_runs} points. "
                     "First guided_eval.py plan for its cost, then the owner's yes")
    return fixes


def seal_line(state):
    if state.seal_note:
        return state.seal_note
    if not state.seal:
        return "Not sealed."
    if state.seal["hash"] != state.hash:
        return f"Seal of {state.seal['date']} is broken: {untested(state) or 'changed since testing'}. Test this version again."
    carried = len(state.seal.get("carried", []))
    return f"Sealed {state.seal['date']} under standard {state.seal['standard']}, unchanged since testing" + (f", {carried} typo edits carried." if carried else ".")


def render(state, result):
    head = {"Guided": "admitted", "Not yet": ("not measured, " if not state.results else "") + f"{len(result['fixes'])} to fix", "Not a fit": result["reason"]}[result["verdict"]]
    risky = [f"- `{name}` {', and '.join(state.risks[name])}" for name in unread_files(state) if state.risks[name]]
    warning = ["## Read these before anything runs", "", *risky[:10], *([f"- and {len(risky) - 10} more"] if len(risky) > 10 else []), ""] if risky else []
    lines = [f"# {state.root.name}: {result['verdict']} ({head})", "", seal_line(state), "", *warning, f"## Gates: {sum(gate['status'] == 'pass' for gate in result['gates'])} of {len(GATES)} passed", "",
             "| Gate | | Why |", "| --- | --- | --- |"]
    lines += [f"| {gate['gate']} | {gate['status']} | {gate['why'].replace('|', '/')} |" for gate in result["gates"]]
    lines += ["", f"## Scorecard: {result['points']} of 100 (needs {PASS_MARK}, and 3 of 5 in each area)", "", "| Area | Points | Statements not met |", "| --- | --- | --- |"]
    for area in result["areas"]:
        missing = "<br>".join(f"{item['id'].split('.')[1]}. {item['text']}" for item in area["items"] if not item["met"]).replace("|", "/")
        lines.append(f"| {area['area']}{' (below the floor)' if area['area'] in result['below'] else ''} | {area['points']} of {area['weight']} | {missing or '-'} |")
    if result["fixes"]:
        lines += ["", "## Shortest list of fixes", ""] + [f"{number}. {text}" for number, text in enumerate(result["fixes"], 1)]
    if result["trust"]:
        lines += ["", f"Rests on a person's word: {'; '.join(result['trust'])}."]
    return "\n".join(lines) + "\n"


def write_seal(state, result):
    seal = {"verdict": "Guided", "standard": STANDARD, "date": date.today().isoformat(), "points": result["points"], "hash": state.hash, "files": state.files,
            "version": str(state.fields["metadata"]["version"]), "tests": state.tests_passed[1], "results": state.results}
    seal = json.loads(json.dumps(seal))
    seal["check"] = seal_check(seal)
    trial.save(state.record_path, {**state.record, "seal": seal})


# ---------- typo-only edits ----------

GUARDED = re.compile(r"\d|[`<>\[\]()|/\\{}$=]|^(?:no|not|never|none|only|except|unless|must|may|can|cannot|and|or|but|if|when|before|after|all|any|ask|stop)$", re.I)


def is_typo(old, new):
    """Same first letter, four letters or more, one or two letters different, and not a word that carries a rule."""
    plain_old, plain_new = (re.sub(r"^\W+|\W+$", "", word) for word in (old, new))
    if plain_old.lower() == plain_new.lower() and not GUARDED.search(old + new):
        return True
    if GUARDED.search(plain_old) or GUARDED.search(plain_new) or min(len(plain_old), len(plain_new)) < 4 or plain_old[0].lower() != plain_new[0].lower():
        return False
    kept = sum(block.size for block in difflib.SequenceMatcher(None, plain_old.lower(), plain_new.lower()).get_matching_blocks())
    longest = max(len(plain_old), len(plain_new))
    return longest - kept <= (1 if longest < 8 else 2)


def carry(state, tested):
    """Move the seal over an edit that only fixes spelling. Anything else needs a new test."""
    if not state.seal:
        raise trial.Problem("there is no valid seal to carry")
    old_hash, old_files = check.behaviour_hash(tested)
    if old_hash != state.seal["hash"]:
        raise trial.Problem("the copy given is not the version that was sealed")
    if state.hash == old_hash:
        return "Nothing changed. The seal holds."
    changed = [name for name in state.files.keys() | old_files.keys() if state.files.get(name) != old_files.get(name)]
    words = []
    for name in sorted(changed):
        if not name.endswith(".md") or name not in state.files or name not in old_files:
            return f"Refused: {name} is more than wording. Test this version again."
        before, after = ((folder / name).read_text(encoding="utf-8-sig") for folder in (tested, state.root))
        if check.FENCE.findall(before) != check.FENCE.findall(after) or [m.group(0) for m in check.FENCE.finditer(before)] != [m.group(0) for m in check.FENCE.finditer(after)]:
            return f"Refused: a code block changed in {name}. Test this version again."
        if [len(line.split()) for line in before.splitlines() if line.strip()] != [len(line.split()) for line in after.splitlines() if line.strip()]:
            return f"Refused: words were added, removed, or moved in {name}. Test this version again."
        for one, two in zip(before.split(), after.split()):
            if one != two:
                if not is_typo(one, two):
                    return f"Refused: '{one}' became '{two}' in {name}, which can change the meaning. Test this version again."
                words.append(f"{one} to {two}")
    total = len(words) + sum(len(item["words"]) for item in state.seal.get("carried", []))
    if total > 10:
        return f"Refused: {total} words changed since the last test; the limit is 10. Test this version again."
    seal = {**state.seal, "hash": state.hash, "files": state.files,
            "carried": [*state.seal.get("carried", []), {"date": date.today().isoformat(), "from": old_hash, "words": words}]}
    seal["results"] = {**seal["results"], "tested": {**seal["results"]["tested"], "new": state.hash},
                       "picks": {tier: {**item, "hash": state.hash} for tier, item in seal["results"].get("picks", {}).items()}}
    seal["check"] = seal_check(seal)
    trial.save(state.record_path, {**state.record, "seal": seal})
    return f"The seal holds. Spelling only: {', '.join(words)}."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="Exit codes: 0 Guided, 1 Not yet or Not a fit, 2 bad input.")
    parser.add_argument("skill", type=Path, help="the skill folder")
    parser.add_argument("--results", type=Path, help="results.json of the blind test (default: eval/results.json beside the skill, then the seal)")
    parser.add_argument("--siblings", type=Path, help="the folder of family skills to compare with")
    parser.add_argument("--run-tests", action="store_true", help="run tests.command from the record; use it only for a skill you have read")
    parser.add_argument("--seal", action="store_true", help="when the verdict is Guided, save the seal in evals/admission.json")
    parser.add_argument("--carry-from", type=Path, metavar="TESTED", help="the sealed copy, to keep the seal after a typo-only edit")
    parser.add_argument("--md", type=Path, metavar="FILE", help="also write the page to a file")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    root = args.skill.resolve()
    if not (root / "SKILL.md").is_file():
        raise trial.Problem(f"{args.skill} has no SKILL.md")
    try:
        state = State(root, args.results and args.results.resolve(), args.siblings, args.run_tests)
    except ValueError as exc:
        raise trial.Problem(f"SKILL.md: {exc}") from exc
    if args.carry_from:
        message = carry(state, args.carry_from.resolve())
        print(message)
        return int(message.startswith("Refused"))
    result = judge(state)
    if args.seal and result["verdict"] == "Guided":
        write_seal(state, result)
        state.seal, state.seal_note = State(root).seal, ""
    page = render(state, result)
    if args.md:
        args.md.write_text(page, encoding="utf-8")
    print(json.dumps({**result, "seal": seal_line(state)}, indent=1, ensure_ascii=False) if args.json else page, end="")
    return int(result["verdict"] != "Guided")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except trial.Problem as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        sys.exit(2)
    except Exception as exc:  # a crash must not look like a verdict (exit 1)
        print(f"Could not finish: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
