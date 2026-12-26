#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Check skill folders against the Guided Family Standard.

  guided_check.py <folder>...             check the structure
  guided_check.py coverage --md <folder>  print the coverage map as a table

Reads files only. It never edits a skill. By default it runs nothing from the
skill either: pass --run-help to also run each bundled script with --help, and
do that only for skills you trust.
"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote


NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SEMVER = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)|!\[[^\]]*\]\(\s*<?([^)\s>]+)>?[^)]*\)")
FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.M | re.S)
WHEN = re.compile(r"\buse (?:this skill )?(?:it )?(?:when|for|whenever|if|only when|before|after)\b|\bactivate only\b", re.I)
STEP = re.compile(r"^(?:#{2,4}\s*(?:step\s*)?\d+[.):]?\s|\d+\.\s)", re.I | re.M)
PRIVATE_PATH = re.compile(r"/Users/(?!you\b|name\b|username\b|<)[A-Za-z0-9._-]+/|/home/(?!you\b|user\b|name\b|username\b|<)[A-Za-z0-9._-]+/|[A-Z]:\\Users\\(?!you\b|name\b|<)[^\\\s]+\\")
SECRET = re.compile(r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{24,}|xox[abpr]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
CONTENT = re.compile(r"\b(?:crypto(?:currenc(?:y|ies))?|bitcoin|ethereum|nft|casino|gambl(?:e|ing)|betting|lottery|poker|beer|wine|whisk(?:e)?y|vodka|alcohol(?:ic)?|dating app|mortgage|interest rate|apr|payday loan)\b", re.I)
RULE_LINE = re.compile(r"^.*\b(?:no content about|never (?:use|put|include|hold|any content)).*$", re.I | re.M)
MULTIPLIER = re.compile(r"\b\d{1,4}\s?[x×]\s+(?:better|faster|stronger|smarter|more)\b", re.I)
ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SKIP_DIRS = {"node_modules", "__pycache__", ".git"}
MAX_FILE_BYTES = 2_000_000
MAX_LINES, MAX_TOKENS, GOAL_WORDS = 500, 5000, 1600
MIN_CASES, MIN_TRIGGERS = 3, 16
MIN_ROWS, MIN_PROVEN, MIN_MODES, MODES_BY_LINE = 40, 0.6, 3, 60
CONDITION = re.compile(r"\b(?:when|whenever|if|unless|before|after|once|while|during|until|otherwise|needs?|for (?!details|more|further|information))\b|:\s*read\b", re.I)
FILL = re.compile(r"<fill:[^>\n]{0,200}>?")
PROOF_SPLIT = re.compile(r"\s*[|;,]\s*(?=(?:test|eval|run):)")
ROW_KEYS = ("id", "group", "situation", "handled_by", "proof")
NOT_BEHAVIOUR_DIRS = {"evals", "tests"}
NOT_BEHAVIOUR_FILES = re.compile(r"(?:LICENSE|LICENCE|NOTICE|README|CHANGELOG)(?:\.\w+)?|\.DS_Store|Thumbs\.db", re.I)
NOT_BEHAVIOUR = {".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}


def parse_frontmatter(text):
    """Return (fields, body). Covers the simple YAML that the skill format uses."""
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", text, re.S)
    if not match:
        raise ValueError("SKILL.md must start with YAML frontmatter between two --- lines")
    fields, parent, block = {}, None, None
    for raw in match.group(1).splitlines():
        if block and (raw.startswith((" ", "\t")) or not raw.strip()):
            block["lines"].append(raw.strip())
            fields[block["key"]] = block["join"].join(block["lines"]).strip()
            continue
        block = None
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        pair = re.match(r"(\s*)([A-Za-z0-9_-]+):(?:\s+(.*)|\s*)$", raw)
        if not pair:
            if raw.startswith((" ", "\t")) and parent and isinstance(fields.get(parent), str):
                fields[parent] = f"{fields[parent]} {raw.strip()}".strip()
                continue
            raise ValueError(f"cannot read frontmatter line: {raw.strip()[:60]}")
        indent, key, value = pair.group(1), pair.group(2), (pair.group(3) or "").strip()
        if value[:1] in "\"'" and value[-1:] == value[:1] and len(value) > 1:
            value = value[1:-1]
        elif re.search(r":\s", value) and value[:1] not in "|>":
            raise ValueError(f"{key}: put the value in quotes, because it contains a colon")
        if indent and parent and isinstance(fields.get(parent), dict):
            fields[parent][key] = value
        elif value in {"|", ">", "|-", ">-", "|+", ">+"}:
            fields[key] = ""
            parent, block = key, {"key": key, "lines": [], "join": "\n" if value[0] == "|" else " "}
        else:
            fields[key] = value if value else {}
            parent = key
    return fields, text[match.end():]


def estimate_tokens(text):
    """Rough count: about four Latin characters, or two others, per token."""
    latin = sum(1 for char in text if ord(char) < 0x250)
    return latin // 4 + (len(text) - latin) // 2


def skill_files(root):
    """Yield regular files. Links are never followed; check_links reports them."""
    for folder, names, files in os.walk(root, followlinks=False):
        here = Path(folder)
        is_evals = here == root / "evals"
        names[:] = sorted(name for name in names if name not in SKIP_DIRS and not (is_evals and name == "results"))
        for name in sorted(files):
            path = here / name
            if path.is_file() and not path.is_symlink():
                yield path


def read_text(path):
    """Return the text of a file, or None for a binary, unreadable, linked, or very large one."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return None
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        return None
    return None if "\0" in text else text


def local_links(text):
    for match in LINK.finditer(FENCE.sub("", text)):
        target = match.group(1) or match.group(2)
        if not re.match(r"[a-z][a-z0-9+.-]*:|#", target, re.I):
            yield unquote(target.split("#")[0])


class Report:
    """Collects findings. 'error' blocks release, 'warn' needs a look."""

    def __init__(self, skill):
        self.skill, self.findings, self.facts = skill, [], {}

    def add(self, level, rule, message):
        self.findings.append({"level": level, "rule": rule, "message": message})

    def count(self, level):
        return sum(1 for item in self.findings if item["level"] == level)


def check_frontmatter(report, root, fields):
    name, description = fields.get("name"), fields.get("description")
    if not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64:
        report.add("error", 18, "name: use 1 to 64 lowercase letters, digits, and single hyphens")
    elif name != root.name:
        report.add("error", 18, f"name '{name}' does not match the folder '{root.name}'")
    if not isinstance(description, str) or not description:
        report.add("error", 2, "description is missing")
    else:
        report.facts["description_chars"] = len(description)
        if len(description) > 1024:
            report.add("error", 2, f"description has {len(description)} characters; the limit is 1,024")
        if not WHEN.search(description):
            report.add("error", 2, "description needs a 'Use when …' clause in the user's words")
        if re.search(r"[\u0600-\u06ff]", description):
            report.add("warn", 13, "write the description in English; test Arabic requests in evals/triggers.json")
        if len(description) < 120:
            report.add("warn", 2, "description is very short; name the situations and the near misses")
    unknown = sorted(set(fields) - ALLOWED_FIELDS)
    if unknown:
        report.add("error", 15, f"frontmatter fields outside the open format: {', '.join(unknown)}")
    metadata = fields.get("metadata") if isinstance(fields.get("metadata"), dict) else {}
    if not SEMVER.fullmatch(str(metadata.get("version", ""))):
        report.add("error", 18, "metadata.version: add a version such as \"1.0.0\"")
    if not metadata.get("author"):
        report.add("error", 19, "metadata.author: add the author credit")
    if not fields.get("license") or not list(root.glob("LICENSE*")):
        report.add("error", 19, "add the license field and the LICENSE file")


def check_body(report, body):
    words, lines, tokens = len(body.split()), body.count("\n") + 1, estimate_tokens(body)
    report.facts.update(body_words=words, body_lines=lines, body_tokens_estimate=tokens)
    if lines > MAX_LINES or tokens > MAX_TOKENS:
        report.add("error", 5, f"SKILL.md has {lines} lines and about {tokens} tokens; limits are {MAX_LINES} and {MAX_TOKENS}")
    elif words > GOAL_WORDS:
        report.add("warn", 5, f"SKILL.md has {words} words; aim for {GOAL_WORDS} or fewer")
    if len(STEP.findall(FENCE.sub("", body))) < 3:
        report.add("error", 5, "write the main path as numbered steps")
    if not re.search(r"^#{2,4}\s.*(?:gotcha|trap|common mistake|pitfall)", body, re.I | re.M):
        report.add("warn", 8, "add a Gotchas section with mistakes seen in real runs")
    if not re.search(r"\bexample\b", body, re.I):
        report.add("warn", 8, "add or link one short worked example")
    lowered = body.lower()
    if not all(word in lowered for word in ("observed", "inferred", "not run")):
        report.add("warn", 10, "use the family evidence words: observed, inferred, not run")
    if "guided handoff" not in lowered:
        report.add("warn", 0, "mention the shared 'Guided handoff' block")
    if not re.search(r"user[’']s language|language (?:the user|of the user|of their)|requested language", body, re.I):
        report.add("warn", 13, "say that replies follow the language of the user's latest message")


def check_links(report, root):
    linked, queue, seen = set(), [root / "SKILL.md"], set()
    while queue:
        source = queue.pop()
        if source in seen:
            continue
        seen.add(source)
        text = read_text(source) or ""
        for target in local_links(text):
            try:
                path = (source.parent / target).resolve()
            except (OSError, ValueError):
                report.add("error", 6, f"{source.relative_to(root)}: broken link: {target!r}")
                continue
            if not path.is_relative_to(root):
                report.add("error", 15, f"{source.relative_to(root)}: link leaves the skill folder: {target}")
            elif not path.exists():
                report.add("error", 6, f"{source.relative_to(root)}: broken link: {target}")
            else:
                linked.add(path)
                if path.suffix == ".md":
                    queue.append(path)
    adapters = list((root / "agents").glob("*.y*ml"))
    prose = "\n".join(read_text(path) or "" for path in [*seen, *adapters])
    code = "\n".join(read_text(path) or "" for path in skill_files(root) if path.relative_to(root).parts[0] == "scripts")
    for path in skill_files(root):
        relative = path.relative_to(root)
        if relative.parts[0] not in {"references", "scripts", "assets"}:
            continue
        folder_named = any(f"{parent.as_posix()}/" in prose for parent in relative.parents if len(parent.parts) > 1)
        if relative.parts[0] == "assets" and path.name in code:
            continue  # a script of the skill opens it
        if path.resolve() not in linked and str(relative) not in prose and path.name not in prose and not folder_named:
            level = "error" if relative.parts[0] == "references" else "warn"
            report.add(level, 6, f"{relative} is never mentioned, so an agent will not find it")
        if path.suffix == ".md":
            text = read_text(path) or ""
            if text.count("\n") > 300 and not re.search(r"^#+\s*contents", text, re.I | re.M):
                report.add("warn", 6, f"{relative} is long; add a table of contents")


def check_hidden_places(report, root):
    """Report what the other checks do not open, so a clean result hides nothing."""
    for folder, names, files in os.walk(root, followlinks=False):
        here = Path(folder)
        for name in sorted([*names, *files]):
            path = here / name
            relative = path.relative_to(root)
            if path.is_symlink():
                report.add("error", 11, f"{relative} is a symbolic link; ship the real file instead")
            elif name == "node_modules":
                report.add("warn", 11, f"{relative} was not checked; a skill should not ship installed packages")
        names[:] = [name for name in names if name not in SKIP_DIRS]


def check_text(report, root):
    for path in skill_files(root):
        text, relative = read_text(path), path.relative_to(root)
        if text is None:
            if path.stat().st_size > MAX_FILE_BYTES:
                report.add("warn", 11, f"{relative} is too large to check; read it yourself")
            continue
        if SECRET.search(text):
            report.add("error", 11, f"{relative}: looks like a credential; remove it and rotate it")
        if PRIVATE_PATH.search(text):
            report.add("error", 15, f"{relative}: contains a private machine path")
        if path.suffix == ".md" and MULTIPLIER.search(text):
            report.add("warn", 17, f"{relative}: multiplier claim '{MULTIPLIER.search(text).group(0)}' needs a measurement beside it")
        if path.name in {"guided_check.py", "standard.md", "rules.md", "guided_admit.py"} or path.name.startswith("LICENSE"):
            continue
        hit = CONTENT.search(RULE_LINE.sub("", text))
        if hit:
            report.add("warn", 19, f"{relative}: check '{hit.group(0)}' against the content rule")


def check_scripts(report, root, run_help):
    folder = root / "scripts"
    scripts = list(skill_files(folder)) if folder.is_dir() and not folder.is_symlink() else []
    report.facts["scripts"] = len(scripts)
    for path in scripts:
        relative = path.relative_to(root)
        if path.suffix == ".py":
            try:
                compile(path.read_text(encoding="utf-8"), str(relative), "exec")
            except (SyntaxError, ValueError, OSError) as exc:
                report.add("error", 7, f"{relative}: does not compile: {exc}")
                continue
            if re.search(r"\binput\(", path.read_text(encoding="utf-8")):
                report.add("error", 7, f"{relative}: waits for keyboard input; use arguments instead")
        command = {".py": [sys.executable, "-I"], ".js": ["node"], ".mjs": ["node"], ".sh": ["bash"]}.get(path.suffix)
        if not run_help or not command:
            continue
        try:
            done = subprocess.run([*command, str(path), "--help"], capture_output=True, text=True,
                                  timeout=20, stdin=subprocess.DEVNULL, check=False)
            if done.returncode != 0 or not (done.stdout + done.stderr).strip():
                report.add("error", 7, f"{relative}: --help must print usage and exit 0")
        except FileNotFoundError:
            report.add("warn", 7, f"{relative}: {command[0]} is not installed, so --help was not run")
        except subprocess.TimeoutExpired:
            report.add("error", 7, f"{relative}: --help did not finish in 20 seconds")


def check_evals(report, root):
    folder = root / "evals"
    cases = sorted(path.parent for path in folder.glob("*/prompt.md")) if folder.is_dir() else []
    report.facts["eval_cases"] = len(cases)
    if len(cases) < MIN_CASES:
        report.add("error", 16, f"evals/: {len(cases)} behavior cases; add at least {MIN_CASES}, one of them a boundary case")
    for case in cases:
        if not (case / "case.yaml").is_file():
            report.add("error", 16, f"evals/{case.name}: case.yaml is missing")
        if not list((case / "graders").glob("*.md")):
            report.add("error", 16, f"evals/{case.name}: add at least one grader")
    try:
        rows = json.loads((folder / "triggers.json").read_text(encoding="utf-8"))
        if not isinstance(rows, list) or not all(
                isinstance(row, dict) and isinstance(row.get("query"), str) and isinstance(row.get("should_trigger"), bool)
                for row in rows):
            raise ValueError("use a list of {\"query\": text, \"should_trigger\": true or false}")
    except FileNotFoundError:
        report.add("error", 16, f"evals/triggers.json is missing; write at least {MIN_TRIGGERS} prompts")
        return
    except (OSError, ValueError) as exc:
        report.add("error", 16, f"evals/triggers.json: {exc}")
        return
    positive = sum(row["should_trigger"] for row in rows)
    report.facts["trigger_prompts"] = f"{positive} yes, {len(rows) - positive} no"
    if len(rows) < MIN_TRIGGERS or not 0.35 <= positive / max(len(rows), 1) <= 0.65:
        report.add("error", 16, f"evals/triggers.json: need {MIN_TRIGGERS} or more prompts, about half that should not trigger")


def heading_slugs(text):
    """Return the anchors that a Markdown page offers, in the GitHub style."""
    seen, slugs = Counter(), set()
    for raw in re.findall(r"^#{1,6}[ \t]+(.+?)[ \t]*#*$", FENCE.sub("", text), re.M):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", raw).lower()
        slug = re.sub(r"[^\w\- ]", "", title).strip().replace(" ", "-")
        slugs.add(slug if not seen[slug] else f"{slug}-{seen[slug]}")
        seen[slug] += 1
    return slugs


def tests_of(root):
    """Find tests/<skill id> above the skill, or the folder that the admission record names."""
    try:
        named = json.loads((root / "evals" / "admission.json").read_text(encoding="utf-8"))["tests"]["folder"]
    except (OSError, ValueError, KeyError, TypeError):
        named = ""
    named = named if isinstance(named, str) and re.fullmatch(r"tests/[\w-]+", named) else f"tests/{root.name}"
    for parent in list(root.parents)[:4]:
        folder = parent / named
        if folder.is_dir() and folder != root:
            return folder
    return None


def place_problem(root, place):
    """Say why a 'handled_by' place does not resolve, or return an empty string."""
    name, _, anchor = place.split()[0].partition("#")
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.exists():
        return f"{name} does not exist in the skill"
    if anchor and path.suffix == ".md" and anchor.lower() not in heading_slugs(read_text(path) or ""):
        return f"{name} has no heading #{anchor}"
    return ""


def proof_problem(root, tests, proof):
    """Return (kind, problem). A 'run' proof is a person's word, so only its shape is checked."""
    kind, _, rest = proof.partition(":")
    kind, rest = kind.strip(), rest.strip()
    if proof.strip() == "none":
        return "none", ""
    if kind == "run":
        return kind, "" if len(rest.split()) >= 5 else "say in one line what you ran and what you saw"
    if kind == "eval":
        case = (root / "evals" / rest).resolve()
        is_case = bool(rest) and case.parent == (root / "evals").resolve() and (case / "prompt.md").is_file()
        return kind, "" if is_case else f"evals/{rest} is not a case folder"
    if kind == "test":
        name, _, test = rest.partition("::")
        if tests is None:
            return kind, "unchecked"
        text = None
        for base in (tests, tests.parent.parent):
            path = (base / name).resolve()
            if name and path.is_relative_to(base.resolve()) and path.is_file():
                text = read_text(path)
                break
        if text is None:
            return kind, f"{name or 'the test file'} does not exist in the tests"
        wanted = re.split(r"::|\.", test)[-1] if " " not in test else test
        if not test or not re.search(rf"(?<!\w){re.escape(wanted)}(?!\w)", text):
            return kind, f"{name} has no test named '{test}'"
        return kind, ""
    return "bad", "start the proof with test:, eval:, or run:, or write none"


def coverage(root):
    """Read evals/coverage.json. Returns None when missing, else rows, problems, and counts."""
    root = root.resolve()
    path = root / "evals" / "coverage.json"
    if not path.is_file():
        return None
    state = {"rows": [], "problems": [], "proofs": Counter(), "groups": Counter(), "tests_checked": True}
    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError("use a list of rows")
    except (OSError, ValueError) as exc:
        state["problems"].append(f"cannot be read: {exc}")
        return state
    tests, seen = tests_of(root), set()
    for number, row in enumerate(rows, 1):
        label = row.get("id") if isinstance(row.get("id"), str) and row.get("id") else f"row {number}"
        missing = [key for key in ROW_KEYS if not isinstance(row.get(key), str) or not row[key].strip()]
        problems = [f"add {', '.join(missing)}"] if missing else []
        if label in seen:
            problems.append("the id is used twice")
        seen.add(label)
        kinds = set()
        if not missing:
            if FILL.search(row["situation"] + row["handled_by"]):
                problems.append("still holds a <fill: …> stub")
            else:
                for place in re.split(r"\s*(?:\||,|;| \+ )\s*", row["handled_by"].strip()):
                    problem = place_problem(root, place) if place else "handled_by has an empty part"
                    problems += [problem] if problem else []
            for proof in PROOF_SPLIT.split(row["proof"].strip()):
                kind, problem = proof_problem(root, tests, proof)
                if problem == "unchecked":
                    state["tests_checked"] = False
                elif problem:
                    problems.append(problem)
                    continue
                kinds.add(kind)
        best = next((kind for kind in ("test", "eval", "run") if kind in kinds and not problems), "none")
        state["proofs"][best] += 1
        state["groups"][row.get("group")] += 1
        state["rows"].append({**row, "best_proof": best, "ok": not problems})
        state["problems"] += [f"{label}: {problem}" for problem in problems]
    return state


def check_coverage(report, root, for_admission):
    state = coverage(root)
    if state is None:
        if for_admission:
            report.add("warn", 16, f"evals/coverage.json is missing; admission needs {MIN_ROWS} rows")
        return
    rows, proofs = len(state["rows"]), state["proofs"]
    proven = rows - proofs["none"]
    report.facts["coverage"] = f"{rows} rows, {proven} mapped ({proofs['test']} test references, {proofs['eval']} eval cases, {proofs['run']} recorded runs)"
    for problem in state["problems"]:
        report.add("error", 16, f"evals/coverage.json: {problem}")
    if not state["tests_checked"]:
        report.add("warn", 16, "evals/coverage.json: no tests folder was found, so test proofs were not checked")
    if for_admission and rows < MIN_ROWS:
        report.add("warn", 16, f"evals/coverage.json: {rows} rows; admission needs {MIN_ROWS}")
    if for_admission and rows and proven / rows < MIN_PROVEN:
        report.add("warn", 16, f"evals/coverage.json: {proven} of {rows} rows are proven; admission needs {MIN_PROVEN:.0%}")


def shown_proof(proof):
    """Write a proof the way a reader of the docs understands it."""
    if proof == "none":
        return "not proven yet"
    proof = re.sub(r"\btest:[^:]*::([^;|]+)", lambda match: f"test `{match.group(1).strip()}`", proof)
    proof = re.sub(r"\beval:\s*([\w-]+)", r"case `\1`", proof)
    return re.sub(r"\brun:\s*", "seen in a run: ", proof)


def print_coverage(root):
    state = coverage(root)
    if state is None:
        print(f"{root.name}: evals/coverage.json is missing.", file=sys.stderr)
        return 2
    def cell(value):
        return str(value or "").replace("|", "\\|").replace("\n", " ").strip()
    rows = state["rows"]
    proven = len(rows) - state["proofs"]["none"]
    print(f"# What {root.resolve().name} handles\n\n{len(rows)} situations, {proven} mapped: "
          f"{state['proofs']['test']} test references, {state['proofs']['eval']} evaluation cases, {state['proofs']['run']} recorded runs. "
          "This check validates references. It does not run the tests or evaluations.")
    for group in dict.fromkeys(row.get("group") for row in rows):
        print(f"\n## {cell(group) or 'No group'}\n\n| Situation | Handled in | Proof |\n| --- | --- | --- |")
        for row in rows:
            if row.get("group") == group:
                proof = shown_proof(cell(row.get("proof"))) if row["ok"] else "broken link, see the checker"
                print(f"| {cell(row.get('situation'))} | `{cell(row.get('handled_by'))}` | {proof} |")
    for problem in state["problems"]:
        print(f"coverage.json: {problem}", file=sys.stderr)
    return int(bool(state["problems"]))


def modes_table(body):
    """Return (number of modes, line of the table). The table's first column is called Mode, Word, or Say."""
    lines = FENCE.sub(lambda match: "\n" * match.group(0).count("\n"), body).splitlines()
    for number, line in enumerate(lines):
        if re.match(r"\|\s*[*`]*(?:modes?|word|say|you say|command)[*` ]*(?:word[*` ]*)?\|", line.strip(), re.I) and number + 1 < len(lines) and re.match(r"\|[\s:|-]+$", lines[number + 1].strip()):
            count = 0
            for row in lines[number + 2:]:
                if not row.strip().startswith("|"):
                    break
                count += 1
            return count, number + 1
    return 0, 0


def check_shelves(report, root, body, for_admission):
    """Modes near the top, references behind a condition, no unfinished stubs."""
    count, line = modes_table(body)
    if count:
        report.facts["modes"] = count
        if line > MODES_BY_LINE:
            report.add("warn", 9, f"the modes table starts at line {line}; move it near the top")
    if for_admission and count < MIN_MODES:
        report.add("warn", 9, f"add a modes table with {MIN_MODES} or more rows near the top of SKILL.md")
    lines = FENCE.sub("", body).splitlines()
    for path in sorted((root / "references").glob("*.md")) if (root / "references").is_dir() else []:
        named = [text for text in lines if f"references/{path.name}" in text]
        if named and not any(CONDITION.search(text) or text.strip().startswith("|") for text in named):
            report.add("warn", 6, f"references/{path.name}: say when to read it, for example 'Read it when …'")
    for path in skill_files(root):
        relative = path.relative_to(root)
        if path.suffix in {".md", ".json", ".yaml", ".yml"} and relative.parts[0] not in {"assets", "scripts"}:
            if FILL.search(re.sub(r"`[^`\n]*`", "", FENCE.sub("", read_text(path) or ""))):
                report.add("error", 8, f"{relative}: still holds a <fill: …> stub")


def behaviour_files(root):
    """Files that can change what an agent does: not tests, evals, licenses, or pictures."""
    root = root.resolve()
    for path in skill_files(root):
        if path.relative_to(root).parts[0] in NOT_BEHAVIOUR_DIRS or path.suffix.lower() in NOT_BEHAVIOUR:
            continue
        if not NOT_BEHAVIOUR_FILES.fullmatch(path.name):
            yield path


def behaviour_hash(root):
    """Return (hash of the whole skill, {file: hash}). Line endings and the version line do not count."""
    root, files = root.resolve(), {}
    for path in behaviour_files(root):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        relative = path.relative_to(root).as_posix()
        if relative == "SKILL.md":
            head, line, body = data.partition(b"\n---")
            data = re.sub(rb"(?m)^([ \t]+version:).*$", rb"\1", head, count=1) + line + body
        if path.suffix == ".md":
            data = re.sub(rb"[ \t]+\n", b"\n", data).strip()
        files[relative] = hashlib.sha256(data).hexdigest()[:16]
    listing = "\n".join(f"{name} {files[name]}" for name in sorted(files))
    return hashlib.sha256(listing.encode()).hexdigest()[:16], files


def check_adapter(report, root, name):
    path = root / "agents" / "openai.yaml"
    text = read_text(path) if path.is_file() else None
    if text is None:
        report.add("warn", 15, "agents/openai.yaml is missing; Codex will show plain defaults")
    elif f"${name}" not in text:
        report.add("error", 15, f"agents/openai.yaml: default_prompt should mention ${name}")


def check_overlap(reports):
    """Warn when two skills describe themselves with mostly the same words."""
    common = set("a an and any are as at be before by for from if in into is it its not of on or over that the their this to use user users when with you your skill skip leave".split())
    bags = {item.skill: set(re.findall(r"[a-z\u0600-\u06ff]{4,}", item.description.lower())) - common for item in reports}
    names = sorted(bags)
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            shared, smaller = bags[first] & bags[second], min(len(bags[first]), len(bags[second]))
            if smaller and len(shared) / smaller > 0.4:
                owner = next(item for item in reports if item.skill == first)
                owner.add("warn", 3, f"description shares many words with {second}: {', '.join(sorted(shared)[:8])}")


def check_skill(root, run_help=False, for_admission=False):
    root = root.resolve()
    report = Report(root.name)
    report.description = ""
    try:
        text = (root / "SKILL.md").read_text(encoding="utf-8-sig")
        fields, body = parse_frontmatter(text)
    except (OSError, ValueError) as exc:
        report.add("error", 5, f"SKILL.md: {exc}")
        return report
    if isinstance(fields.get("description"), str):
        report.description = fields["description"]
    check_frontmatter(report, root, fields)
    check_body(report, body)
    check_links(report, root)
    check_hidden_places(report, root)
    check_text(report, root)
    check_scripts(report, root, run_help)
    check_evals(report, root)
    check_coverage(report, root, for_admission)
    check_shelves(report, root, body, for_admission)
    check_adapter(report, root, fields.get("name"))
    return report


def find_skills(paths):
    for path in paths:
        if (path / "SKILL.md").is_file():
            yield path
        elif path.is_dir():
            yield from sorted(item.parent for item in path.glob("*/SKILL.md"))


def print_report(reports):
    for report in reports:
        errors, warnings = report.count("error"), report.count("warn")
        print(f"{'FAIL' if errors else 'PASS'}  {report.skill}  ({errors} errors, {warnings} to look at)")
        facts = ", ".join(f"{key.replace('_', ' ')}: {value}" for key, value in report.facts.items())
        if facts:
            print(f"      {facts}")
        for item in sorted(report.findings, key=lambda entry: entry["level"]):
            rule = f"rule {item['rule']}" if item["rule"] else "family contract"
            print(f"  {item['level']:<5} {rule}: {item['message']}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["coverage"]:
        parser = argparse.ArgumentParser(prog="guided_check.py coverage", description="Show evals/coverage.json as a readable page.")
        parser.add_argument("skill", type=Path, help="one skill folder")
        parser.add_argument("--md", action="store_true", help="Markdown, the only format for now")
        return print_coverage(parser.parse_args(argv[1:]).skill)
    parser = argparse.ArgumentParser(
        description="Check skill folders against the Guided Family Standard.",
        epilog="Exit codes: 0 no errors, 1 errors found, 2 nothing to check. "
               "Examples: python3 guided_check.py path/to/skills --json, or "
               "python3 guided_check.py coverage --md path/to/skill")
    parser.add_argument("paths", nargs="+", type=Path, help="a skill folder, or a folder of skill folders")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--run-help", action="store_true", help="also run bundled scripts with --help (trusted skills only)")
    parser.add_argument("--admission", action="store_true", help="also warn about what admission needs: coverage rows and modes")
    args = parser.parse_args(argv)
    skills = list(find_skills(args.paths))
    if not skills:
        print("No SKILL.md found. Give a skill folder, or a folder that holds skill folders.", file=sys.stderr)
        return 2
    reports = [check_skill(path, args.run_help, args.admission) for path in skills]
    check_overlap(reports)
    if args.json:
        print(json.dumps([{"skill": item.skill, "errors": item.count("error"), "warnings": item.count("warn"),
                           "facts": item.facts, "findings": item.findings} for item in reports], indent=2, ensure_ascii=False))
    else:
        print_report(reports)
    failed = any(item.count("error") or (args.strict and item.count("warn")) for item in reports)
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # a crash must not look like "errors found" (exit 1)
        print(f"The check could not finish: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
