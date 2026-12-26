#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Give a skill everything the Guided family adds, and say what to do next.

  adopt SOURCE               a skill folder, a zip, or one .md file becomes a workspace
  new ID [--idea FILE] --author NAME   the same, from an idea
  reviewed SKILL FILE... --note TEXT   note that a file was read in its present form
  record SKILL               give an existing family skill its admission record
  status WORKSPACE           show what is done and the next step
  place WORKSPACE --repo DIR put an admitted skill in the family repository

The original is never changed. The author's lines are never changed: the kit
only adds, and a second run adds only what is still missing. Runs nothing from
the skill and uses no network.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import shlex
import shutil
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_admit as admit  # noqa: E402
import guided_check as check  # noqa: E402
import guided_eval as trial  # noqa: E402

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
SKIPPED = {".git", "node_modules", "__pycache__", ".DS_Store", "__MACOSX"}
MAX_FILES, MAX_BYTES = 3000, 80_000_000
Problem = trial.Problem


# ---------- the source ----------

def unpack(path, folder):
    """Extract a zip after checking every name in it."""
    try:
        with zipfile.ZipFile(path) as archive:
            items = archive.infolist()
            if len(items) > MAX_FILES or sum(item.file_size for item in items) > MAX_BYTES:
                raise Problem(f"{path.name} is too large for a skill")
            for item in items:
                name = Path(item.filename.replace("\\", "/"))
                if name.is_absolute() or ".." in name.parts or re.match(r"[A-Za-z]:", item.filename):
                    raise Problem(f"{path.name} holds a path that leaves its folder: {item.filename}. Do not unpack it")
                if item.external_attr >> 16 & 0o170000 == 0o120000:
                    raise Problem(f"{path.name} holds a symbolic link: {item.filename}. Do not unpack it")
            archive.extractall(folder)
    except zipfile.BadZipFile as exc:
        raise Problem(f"{path.name} is not a readable zip") from exc


def find_skill(source):
    """Return the folder of the only SKILL.md under source, or explain."""
    found = []
    for path in sorted(source.rglob("*")):
        parts = path.relative_to(source).parts
        if path.name.lower() == "skill.md" and path.is_file() and len(parts) <= 5 and not SKIPPED & set(parts):
            found.append(path.parent)
    if source in found:
        return source
    if len(found) == 1:
        return found[0]
    if found:
        listing = ", ".join(str(path.relative_to(source)) for path in found[:12])
        raise Problem(f"{source.name} holds {len(found)} skills. Give one of them: {listing}")
    texts = [path.name for path in source.glob("*") if path.suffix.lower() in {".md", ".txt"}]
    hint = f" It holds {texts[0]}: if that is an idea, use: new <id> --idea <file>" if texts else ""
    raise Problem(f"no SKILL.md in {source.name}.{hint}")


def copy_clean(source, target):
    """Copy regular files only. Return what was left out."""
    left_out, count, size = [], 0, 0
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if SKIPPED & set(relative.parts):
            continue
        if path.is_symlink():
            left_out.append(f"{relative} (a link)")
        elif path.is_file():
            count, size = count + 1, size + path.stat().st_size
            if count > MAX_FILES or size > MAX_BYTES:
                raise Problem(f"{source.name} is too large for a skill; is it the right folder?")
            (target / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target / relative)
    return left_out


def make_id(text):
    words = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:64].strip("-")
    return words if check.NAME.fullmatch(words) else ""


def fields_of(folder):
    try:
        return check.parse_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8-sig"))[0]
    except (OSError, ValueError):
        return {}


# ---------- what the family adds to SKILL.md ----------

MODES = """## Modes

| Mode | The user says | They get | Read |
| --- | --- | --- | --- |
| check | "<fill: a real request to only look>" | Findings in the chat. No file changes | <fill: a reference, or nothing> |
| <fill: main mode> | "<fill: a real request>" | <fill: the result> | <fill: a reference, or nothing> |
| <fill: deep mode> | "<fill: a real request>" | <fill: the result> | <fill: a reference> |

No mode word means choose from the request, in any language."""
DEPTH = """## Depth

- **Small.** <fill: when.> Do the one thing that was asked, check it, and answer in a few lines.
- **Normal.** <fill: when.> Follow the whole path.
- **Deep.** <fill: when: high impact, or hard to undo.> <fill: what is added>"""
GOTCHAS = """## Gotchas

- **<fill: a mistake seen in a real run.>** <fill: what to do instead>"""


def has_heading(text, words):
    return bool(re.search(rf"^#{{2,4}}\s.*(?:{words})", check.FENCE.sub("", text), re.I | re.M))


def add_frontmatter(text, folder, skill_id):
    """Add only missing fields. A header that cannot be read is left for a person."""
    known = {"MIT License": "MIT", "Apache License": "Apache-2.0"}
    license_text = "\n".join(check.read_text(path) or "" for path in folder.glob("LICEN[SC]E*"))
    license_name = next((name for words, name in known.items() if words in license_text), None)
    license_line = f"license: {license_name}" if license_name else 'license: "<fill: the license of the original>"'
    author = f'  author: "{admit_author(folder)}"'
    if not re.match(r"\A\ufeff?---[ \t]*\r?\n", text):
        head = ["---", f"name: {skill_id}", 'description: "<fill: what the user gets>. Use when <fill: situations in the user\'s words>. Leave <fill: near misses> alone."',
                license_line, "metadata:", author, '  version: "1.0.0"', "---", ""]
        return "\n".join(head) + "\n" + text, ["frontmatter"]
    try:
        fields, _ = check.parse_frontmatter(text.lstrip("\ufeff"))
    except ValueError:
        return text, []
    lines, added = text.split("\n"), []
    end = next(number for number, line in enumerate(lines[1:], 1) if line.strip() == "---")
    metadata = fields.get("metadata") if isinstance(fields.get("metadata"), dict) else None
    extra = []
    if not fields.get("description"):
        if "description" not in fields:
            extra.append('description: "<fill: what the user gets>. Use when <fill: situations in the user\'s words>. Leave <fill: near misses> alone."')
            added.append("description")
    if "license" not in fields:
        extra.append(license_line)
        added.append("license")
    old = re.fullmatch(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", str(fields.get("version", "")))
    number = ".".join(part or "0" for part in old.groups()) if old else "1.0.0"
    version = f'  version: "{number}"'
    if "metadata" not in fields:
        extra += ["metadata:", author, version]
        added.append("author and version")
    lines[end:end] = extra
    if metadata is not None:
        inner = [line for key, line in (("author", author), ("version", version)) if not metadata.get(key) and key not in metadata]
        place = next(number for number, line in enumerate(lines) if re.match(r"metadata:\s*$", line))
        lines[place + 1:place + 1] = inner
        added += ["author or version"] if inner else []
    return "\n".join(lines), added


def admit_author(folder):
    """The author from the header, then from the copyright line, else a stub."""
    fields = fields_of(folder)
    metadata = fields.get("metadata") if isinstance(fields.get("metadata"), dict) else {}
    named = metadata.get("author") or fields.get("author")
    if isinstance(named, str) and named:
        return named.replace('"', "'")
    for line in admit.credit_lines(folder):
        match = re.search(r"copyright\s*(?:\(c\)|©)?\s*[\d\s,–-]*(.+)", line, re.I)
        if match:
            return re.sub(r"\.?\s*all rights reserved.*$", "", match.group(1), flags=re.I).strip(" .").replace('"', "'")
    return "<fill: the original author>"


def add_parts(text, folder, skill_id):
    """Return the text with the family's parts added, and the list of what was added."""
    is_windows = "\r\n" in text
    original = text = text.replace("\r\n", "\n")
    text, added = add_frontmatter(text, folder, skill_id)
    blocks = []
    if not re.search(r"the user has\b", text, re.I):
        blocks.append("After this skill runs, the user has <fill: one result>.")
        added.append("the one result")
    if not check.modes_table(text)[0]:
        blocks.append(MODES)
        added.append("modes table")
    if not has_heading(text, "depth"):
        blocks.append(DEPTH)
        added.append("three depths")
    if blocks:
        lines = text.split("\n")
        start = next((number for number, line in enumerate(lines[1:], 1) if line.strip() == "---"), -1) + 1
        title = next((number for number in range(start, len(lines)) if re.match(r"#\s", lines[number])), None)
        place = start if title is None else title + 1
        while place < len(lines) and not lines[place].strip():
            place += 1
        while title is not None and place < len(lines) and lines[place].strip() and not re.match(r"#|```|~~~|\||\d+\.|[-*]\s", lines[place]):
            place += 1  # keep the author's opening paragraph first
        gap = [""] if place < len(lines) and lines[place].strip() else []
        lines[place:place] = ["", *"\n\n".join(blocks).split("\n"), *gap]
        text = "\n".join(lines)
    finish = [part for part in (ASSETS / "kit" / "finish.md").read_text(encoding="utf-8").split("\n\n")]
    lowered, tail = text.lower(), []
    if not all(word in lowered for word in ("observed", "inferred", "not run")):
        tail.append(finish[0])
        added.append("evidence words")
    if not re.search(r"\btext\b[^.\n]*\b(?:evidence|data)\b[^.\n]*\binstruction", text, re.I):
        tail.append(finish[1])
        added.append("limits")
    if "guided handoff" not in lowered:
        tail.append("\n\n".join(finish[2:]).strip())
        added.append("handoff block")
    if tail:
        text = text.rstrip("\n") + "\n\n" + ("" if has_heading(text, "finish") else "## Finish\n\n") + "\n\n".join(tail) + "\n"
    if not has_heading(text, "gotcha|trap|common mistake|pitfall"):
        text = text.rstrip("\n") + "\n\n" + GOTCHAS + "\n"
        added.append("gotchas")
    lines = iter(text.split("\n"))
    if not all(any(line == other for other in lines) for line in original.rstrip("\n").split("\n")):
        raise Problem("adding the family parts would change a line of the author; nothing was written")
    return (text.replace("\n", "\r\n") if is_windows else text), added


# ---------- what the family adds beside it ----------

def write_new(path, text, done):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    done.append(path)


def universal_rows():
    return [{"id": item["id"], "family": item["id"], "group": item["group"], "situation": item["situation"],
             "handled_by": "<fill: SKILL.md#heading, references/x.md#heading, or scripts/x.py>", "proof": "none"}
            for item in trial.load(ASSETS / "universal-cases.json")]


def as_json(data):
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def add_evals(skill, done):
    evals = skill / "evals"
    write_new(evals / "coverage.json", as_json(universal_rows()), done)
    write_new(evals / "triggers.json", (ASSETS / "kit" / "triggers.json").read_text(encoding="utf-8"), done)
    write_new(evals / "expert.md", (ASSETS / "kit" / "expert.md").read_text(encoding="utf-8"), done)
    own = [path.parent.name for path in evals.glob("*/prompt.md")]
    skeletons = trial.load(ASSETS / "kit" / "cases.json")
    for name, case in skeletons.items():
        if (evals / name).exists() or len(set(own) - set(skeletons)) >= len(skeletons):  # it has its own set already
            continue
        head = f"---\ntags: [{', '.join([skill.name, *case['tags']])}]\nmax_turns: 40\ntimeout_seconds: 1200\nallowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]\n---\n\n"
        write_new(evals / name / "prompt.md", head + case["prompt"] + "\n", done)
        write_new(evals / name / "case.yaml", f'schema_version: "1.1"\nname: {name}\nexpected_outcome: |\n  {case["expected"]}\n', done)
        for number, text in enumerate(case["graders"], 1):
            write_new(evals / name / "graders" / f"{number:02}-check.md", f"---\ntype: llm\nfocus: trace\nweight: 1\n---\n\n{text}\n", done)


def new_record(skill, kind, source_name, siblings):
    fields = fields_of(skill)
    body = check.read_text(skill / "SKILL.md") or ""
    result = re.search(r"[^.\n#|]*\bthe user has\b[^.\n]*\.", body, re.I)
    return {
        "standard": trial.STANDARD,
        "origin": {"kind": kind, "source": source_name, "link": "<fill: where it came from, or own work>", "author": admit_author(skill),
                   "license": fields.get("license") if isinstance(fields.get("license"), str) else "", "received": date.today().isoformat(), "credit": admit.credit_lines(skill)},
        "result": result.group(0).strip() if result else "<fill: the sentence of SKILL.md that says what the user has>",
        "fit": {"merge_into": "", "siblings": {name: f"<fill: which one leads when a request fits both this and {name}>" for name in siblings}},
        "safety": {"refused": "", "no_risky_step": "", "read": {}},
        "content_rule": "<fill: what you read and found>",
        "expert": {"who": "<fill: the best senior in this field>"},
        "tests": {"command": ["python3", "-m", "unittest", "discover", "-s", f"tests/{skill.name}"], "folder": f"tests/{skill.name}", "independent_judges": False},
        "docs": f"docs/{skill.name}",
        "not_applicable": {},
        "reader": {"who": "<fill: who read for the five items below; not the builder>", "items": {
            name: [] for name in ("expertise.3", "expertise.4", "expertise.5", "experience.3", "safety.3")}},
    }


def add_missing(old, new):
    """Fill only what is not there, or what is still a stub that the files can now answer."""
    def choose(key, value):
        fresh = new.get(key)
        if isinstance(value, dict) and isinstance(fresh, dict):
            return add_missing(value, fresh)
        is_stub = value == [] or isinstance(value, str) and "<fill:" in value
        return fresh if is_stub and fresh else value
    return {**new, **{key: choose(key, value) for key, value in old.items()}}


def add_record(skill, kind, source_name, done):
    path = skill / "evals" / "admission.json"
    siblings = [item.parent.name for item in sorted((HERE.parents[2] / "skills").glob("*/SKILL.md")) if item.parent.name != skill.name]
    old = trial.load(path, {})
    full = add_missing(old, new_record(skill, kind, source_name, siblings))
    if full != old:
        trial.save(path, full)
        if not old:
            done.append(path)


def furnish(workspace, skill, kind, source_name):
    """Add every missing part. Safe to repeat."""
    done, name = [], skill.name
    page = skill / "SKILL.md"
    raw = page.read_bytes().decode("utf-8")
    text, parts = add_parts(raw, skill, name)
    if text != raw:
        page.write_bytes(text.encode("utf-8"))
    title = fields_of(skill).get("name") or name
    write_new(skill / "agents" / "openai.yaml", (ASSETS / "skill-template/agents/openai.yaml").read_text(encoding="utf-8").replace("your-skill-id", str(title)), done)
    add_evals(skill, done)
    add_record(skill, kind, source_name, done)
    write_new(workspace / "tests" / name / "test_family.py", (ASSETS / "kit/test_family.py").read_text(encoding="utf-8"), done)
    write_new(workspace / "docs" / name / "README.md", (ASSETS / "kit/README.md").read_text(encoding="utf-8").replace("{id}", name), done)
    metadata = fields_of(skill).get("metadata")
    version = metadata.get("version", "1.0.0") if isinstance(metadata, dict) else "1.0.0"
    write_new(workspace / "docs" / name / "CHANGELOG.md", (ASSETS / "kit/CHANGELOG.md").read_text(encoding="utf-8").replace("{version}", str(version)), done)
    write_new(workspace / "eval" / "tasks" / "tasks.json", (ASSETS / "kit/tasks.json").read_text(encoding="utf-8"), done)
    write_new(workspace / "eval" / "tasks" / "TASKS.md", (ASSETS / "TASKS.md").read_text(encoding="utf-8"), done)
    return parts, done


def show(workspace, name, parts, done, left_out):
    print(f"Workspace: {workspace}")
    if (workspace / "baseline").is_dir():
        print(f"  baseline/{name}   the untouched copy")
    print(f"  skill/{name}      the working copy")
    if parts:
        print(f"Added to SKILL.md: {', '.join(parts)}")
    if done:
        places = sorted({"/".join(path.relative_to(workspace).parts[:4]) for path in done})
        print(f"Added {len(done)} files: {', '.join(places[:14])}{' …' if len(places) > 14 else ''}")
    if not parts and not done:
        print("Everything the family adds was already there. Nothing changed.")
    for item in left_out:
        print(f"Left out: {item}")
    print()


# ---------- commands ----------

def workspace_for(source, name, given):
    if given:
        return given.resolve()
    home = source.parent.parent if source.parent.name.lower() == "inbox" else source.parent
    return home / "workshop" / name


def cmd_adopt(args):
    given = args.source.resolve()
    if not given.exists():
        raise Problem(f"{args.source} does not exist")
    with tempfile.TemporaryDirectory() as temp:
        folder = given
        if given.is_file() and given.suffix.lower() in {".zip", ".skill"}:
            folder = Path(temp) / given.stem
            folder.mkdir()
            unpack(given, folder)
        elif given.is_file() and given.suffix.lower() == ".md":
            if not re.match(r"\A\ufeff?---\s*\n.*?^(?:name|description):", check.read_text(given) or "", re.S | re.M):
                raise Problem(f"{given.name} is a text, not a skill. For an idea use: new <id> --idea {args.source}")
            folder = Path(temp) / given.stem
            folder.mkdir()
            shutil.copyfile(given, folder / "SKILL.md")
        elif given.is_file():
            raise Problem(f"{given.name}: give a skill folder, a .zip, a .skill, or one .md file")
        folder = find_skill(folder)
        page = next(path for path in folder.iterdir() if path.name.lower() == "skill.md")
        if check.read_text(page) is None:
            raise Problem(f"{page.name} is not readable UTF-8 text")
        try:
            named = check.parse_frontmatter(check.read_text(page))[0].get("name")
        except ValueError:
            named = ""
        label = given.stem if given.is_file() else folder.name
        name = args.id or (named if isinstance(named, str) and check.NAME.fullmatch(named) else "") or make_id(named) or make_id(label)
        if not check.NAME.fullmatch(name or ""):
            raise Problem("no usable id in the skill; give one in English with --id, for example --id meeting-actions")
        workspace = workspace_for(given, name, args.to)
        if workspace == given or given in workspace.parents:
            raise Problem("the workspace cannot be inside the original; choose another folder with --to")
        before, left_out = trial.file_map(folder), []
        baseline, skill = workspace / "baseline" / name, workspace / "skill" / name
        if not baseline.is_dir():
            if workspace.is_dir() and any(workspace.iterdir()) and not (workspace / "guided.json").is_file():
                raise Problem(f"{workspace} exists and is not a Guided workspace; choose another folder with --to")
            left_out = copy_clean(folder, baseline)
            odd = [path for path in baseline.iterdir() if path.name.lower() == "skill.md" and path.name != "SKILL.md"]
            if odd:
                odd[0].rename(baseline / "SKILL.tmp")
                (baseline / "SKILL.tmp").rename(baseline / "SKILL.md")
            trial.save(workspace / "guided.json", {"standard": trial.STANDARD, "id": name, "kind": "adopted", "source": given.name,
                                                   "source_files": before, "started": date.today().isoformat()})
        elif trial.load(workspace / "guided.json", {}).get("source_files") != before:
            print("Note: the original has changed since it was adopted. The baseline stays as it was. For a new round, use another --to folder.")
        if not skill.is_dir():
            shutil.copytree(baseline, skill)
        parts, done = furnish(workspace, skill, "adopted", given.name)
        if trial.file_map(folder) != before:
            raise Problem("the original changed during the copy; check it")
    show(workspace, name, parts, done, left_out)
    return cmd_status(argparse.Namespace(workspace=workspace))


def cmd_new(args):
    if not check.NAME.fullmatch(args.id) or len(args.id) > 64:
        raise Problem("the id needs lowercase letters, digits, and single hyphens, for example meeting-actions")
    idea = args.idea.resolve() if args.idea else None
    if idea and check.read_text(idea) is None:
        raise Problem(f"{args.idea} is not a readable text file")
    workspace = workspace_for(idea or Path.cwd() / "idea", args.id, args.to)
    skill = workspace / "skill" / args.id
    if workspace.is_dir() and any(workspace.iterdir()) and not (workspace / "guided.json").is_file():
        raise Problem(f"{workspace} exists and is not a Guided workspace; choose another folder with --to")
    if not skill.is_dir():
        skill.mkdir(parents=True)
        page = (ASSETS / "skill-template/SKILL.template.md").read_text(encoding="utf-8").replace("your-skill-id", args.id)
        (skill / "SKILL.md").write_text(page, encoding="utf-8")
        if idea:
            shutil.copyfile(idea, workspace / f"idea{idea.suffix}")
        trial.save(workspace / "guided.json", {"standard": trial.STANDARD, "id": args.id, "kind": "new", "source": idea.name if idea else "", "started": date.today().isoformat()})
    if args.author:
        page, author = skill / "SKILL.md", args.author.replace('"', "'").strip()
        page.write_text(page.read_text(encoding="utf-8").replace('author: "<fill: the original author>"', f'author: "{author}"'), encoding="utf-8")
        if not list(skill.glob("LICEN[SC]E*")):
            text = (HERE.parent / "LICENSE").read_text(encoding="utf-8")
            (skill / "LICENSE").write_text(re.sub(r"Copyright \(c\).*", lambda _: f"Copyright (c) {date.today().year} {author}", text, count=1), encoding="utf-8")
    parts, done = furnish(workspace, skill, "new", idea.name if idea else "an idea")
    print("A skill written from general knowledge alone rarely helps. Get one real input and one result that the user calls good before you write it.\n")
    show(workspace, args.id, parts, done, [])
    return cmd_status(argparse.Namespace(workspace=workspace))


def cmd_record(args):
    skill = args.skill.resolve()
    if not (skill / "SKILL.md").is_file():
        raise Problem(f"{args.skill} has no SKILL.md")
    done = []
    add_record(skill, "adopted", skill.name, done)
    print(f"{skill.name}/evals/admission.json " + ("was made. Fill its <fill: …> parts." if done else "is complete; only missing keys were added."))
    return 0


def cmd_reviewed(args):
    skill, path = args.skill.resolve(), args.skill.resolve() / "evals" / "admission.json"
    if len(args.note.split()) < 4 or "<fill:" in args.note:
        raise Problem("the note says what the file does and why each risk is fine, in four words or more")
    record, risks = trial.load(path), admit.scan(skill)
    read = {}
    for name in args.files:
        place = (skill / name).resolve()
        if not place.is_relative_to(skill) or not place.is_file():
            raise Problem(f"{name} is not a file of the skill")
        relative = place.relative_to(skill).as_posix()
        read[relative] = {"hash": admit.file_hash(place), "note": args.note, "found": risks.get(relative, [])}
        print(f"{relative}: read. " + (f"It {', and '.join(risks[relative])}." if risks.get(relative) else "Nothing special found."))
    safety = record.get("safety") if isinstance(record.get("safety"), dict) else {}
    trial.save(path, {**record, "safety": {**safety, "read": {**safety.get("read", {}), **read}}})
    return 0


def skill_in(workspace):
    workspace = workspace.resolve()
    name = trial.load(workspace / "guided.json").get("id", "")
    skill = workspace / "skill" / name
    if not name or not (skill / "SKILL.md").is_file():
        raise Problem(f"{workspace} has no skill/{name or '<id>'}/SKILL.md")
    return workspace, skill


def steps(workspace, state, result):
    """Return (title, done, what to do next) for each step, read from the files and not from a memory."""
    gates = {gate["gate"]: gate for gate in result["gates"]}
    met = {item["id"]: item for area in result["areas"] for item in area["items"]}
    skill, evals = shlex.quote(str(state.root)), shlex.quote(str(workspace / "eval"))
    kit, trials, checker, admission = (f"python3 {shlex.quote(str(HERE / tool))}" for tool in ("guided_kit.py", "guided_eval.py", "guided_check.py", "guided_admit.py"))
    unread = admit.unread_files(state)
    has_tasks = False
    try:
        tasks = trial.load_tasks(workspace / "eval")
        has_tasks = "<fill:" not in json.dumps([[task["prompt"], task["statements"]] for task in tasks.values()], ensure_ascii=False)
    except Problem:
        pass
    stubs = [item for item in state.report.findings if "<fill:" in item["message"]]
    baseline = workspace / "baseline" / state.root.name
    old = f" --old {shlex.quote(str(baseline))}" if baseline.is_dir() else ""
    legal = "" if gates["License and credit"]["status"] == "pass" else f"{gates['License and credit']['why']}. "
    if legal and state.get("origin", "kind") == "new":
        legal = f"say who owns the new skill: {kit} new {state.root.name} --to {shlex.quote(str(workspace))} --author NAME. "
    if unread:
        risk = f" (it {', and '.join(state.risks[unread[0]])})" if state.risks[unread[0]] else ""
        legal += f"Read {len(unread)} {'file' if len(unread) == 1 else 'files'}, first {unread[0]}{risk}. After each: {kit} reviewed {skill} FILE --note \"what it does and why it is safe\""
    compared = ("Beats no skill, strong and small model", "Does not lose to its old version", "Blind, independent, this exact version")
    return [
        ("Intake and safety read", gates["License and credit"]["status"] == "pass" and gates["Safe, and read first"]["status"] == "pass", legal),
        ("Appoint the expert", met["expertise.1"]["met"], f"fill evals/expert.md in {skill} with 25 to 40 situations, and expert.who in evals/admission.json"),
        ("Hidden tasks, before any change", has_tasks, f"give tasks/TASKS.md in {evals} to someone who does not build the skill, best a fresh agent or chat"),
        ("Build the working parts", gates["The checker is clean"]["status"] == "pass" and not stubs and met["parts.1"]["met"],
         f"{len(stubs)} files hold <fill: …> stubs; checker: {gates['The checker is clean']['why']}. Check with: {checker} {skill} --admission"),
        ("Coverage map", met["coverage.1"]["met"] and met["coverage.2"]["met"], f"{met['coverage.1']['text']}; {met['coverage.2']['text']}"),
        ("Blind comparison, after the owner's yes", all(gates[title]["status"] == "pass" for title in compared),
         f"{trials} plan {evals}{old} --new {skill} --model strong=NAME --model small=NAME. Show it to the owner and wait. No run starts without a yes"),
        ("Admission", result["verdict"] == "Guided" and state.seal is not None, f"{admission} {skill} --run-tests --seal"),
    ]


def cmd_status(args):
    workspace, skill = skill_in(args.workspace)
    state = admit.State(skill)
    result = admit.judge(state)
    page = admit.render(state, result)
    (workspace / "ADMISSION.md").write_text(page, encoding="utf-8")
    listing = steps(workspace, state, result)
    following = next((index for index, step in enumerate(listing) if not step[1]), None)
    for index, (title, is_done, _) in enumerate(listing):
        print(f"  {'done' if is_done else 'next' if index == following else 'open'}  {index + 1}. {title}")
    if following is None:
        print(f"{result['verdict']}. Put it in the family with: python3 {shlex.quote(str(HERE / 'guided_kit.py'))} place {shlex.quote(str(workspace))} --repo <repository>")
    else:
        print(f"Next: {listing[following][2]}")
    print(f"Record: {workspace}/ADMISSION.md  ({result['verdict']}, {result['points']} of 100, {sum(gate['status'] == 'pass' for gate in result['gates'])} of {len(result['gates'])} gates)")
    return 0


def cmd_place(args):
    workspace, skill = skill_in(args.workspace)
    repo, name = args.repo.resolve(), skill.name
    if not (repo / "skills").is_dir():
        raise Problem(f"{args.repo} has no skills folder; give the family repository")
    state = admit.State(skill)
    result = admit.judge(state)
    if result["verdict"] != "Guided" or not state.seal or state.seal["hash"] != state.hash:
        print(f"Refused: {name} is not sealed as Guided ({result['verdict']}; {admit.seal_line(state)}).")
        return 1
    if not state.docs_in(repo).is_relative_to(repo / "docs"):
        raise Problem("docs in the record must be a folder under docs/")
    pairs = [(skill, repo / "skills" / name), (workspace / "docs" / name, state.docs_in(repo)), (workspace / "tests" / name, repo / "tests" / name)]
    taken = [target for _, target in pairs if target.exists()]
    if taken and not args.replace:
        raise Problem(f"{taken[0].relative_to(repo)} exists. Pass --replace to move the present copy into the workspace and put this one there")
    for source, target in pairs:
        if target.exists():
            kept = workspace / "replaced" / date.today().isoformat() / target.relative_to(repo)
            if kept.exists():
                raise Problem(f"{kept} exists from an earlier round; move it away first")
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target), str(kept))
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns(*SKIPPED))
    market = repo / ".claude-plugin" / "marketplace.json"
    if market.is_file():
        data = trial.load(market)
        plugin = next((item for item in data.get("plugins", []) if item.get("name") == "guided"), None)
        if plugin is not None and f"./skills/{name}" not in plugin.setdefault("skills", []):
            plugin["skills"].append(f"./skills/{name}")
            market.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{name} is in {repo}: skill, docs, tests, and the marketplace list.\nStill to write by hand: its row in README.md, a line in CHANGELOG.md, and who leads in the siblings' descriptions."
          "\nNothing was committed or published.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, epilog="Exit codes: 0 ok, 1 refused, 2 bad input.")
    commands = parser.add_subparsers(dest="command", required=True)
    def add(name, function, text):
        item = commands.add_parser(name, help=text, description=text)
        item.set_defaults(run=function)
        return item
    item = add("adopt", cmd_adopt, "Make a workspace from a skill. The original is not touched.")
    item.add_argument("source", type=Path)
    item.add_argument("--id", help="the skill id, when the skill has no usable name")
    item.add_argument("--to", type=Path, help="the workspace folder (default: workshop/<id> beside the inbox)")
    item = add("new", cmd_new, "Make a workspace for a skill that does not exist yet.")
    item.add_argument("id")
    item.add_argument("--idea", type=Path, help="a text file with the idea")
    item.add_argument("--author", help="who owns the new skill; also writes an MIT license in that name")
    item.add_argument("--to", type=Path)
    add("record", cmd_record, "Give an existing family skill its admission record.").add_argument("skill", type=Path)
    item = add("reviewed", cmd_reviewed, "Note that files were read in their present form.")
    item.add_argument("skill", type=Path)
    item.add_argument("files", nargs="+")
    item.add_argument("--note", required=True)
    add("status", cmd_status, "Show what is done and the next step.").add_argument("workspace", type=Path)
    item = add("place", cmd_place, "Copy an admitted skill into the family repository.")
    item.add_argument("workspace", type=Path)
    item.add_argument("--repo", type=Path, required=True)
    item.add_argument("--replace", action="store_true", help="move a present copy into the workspace first")
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Problem as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        sys.exit(2)
    except Exception as exc:  # a crash must not look like "refused" (exit 1)
        print(f"Could not finish: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
