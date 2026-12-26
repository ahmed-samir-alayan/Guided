#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Test a skill blind: no skill, the old version, and the new version.

  tasks    EVAL                      check the hidden tasks before any run
  plan     EVAL [--old DIR] [--new DIR] --model strong=NAME --model small=NAME
                                     runs, judges, and tokens; show this to the owner and wait for a yes
  prepare  (as plan) --approved "WORDS OF THE OWNER"   make the run folders
  record   EVAL RUN:TOKENS:SECONDS   note what a run cost
  pack     EVAL [--second]           make the blind folders for the judges
  score    EVAL                      read the verdicts, print the table, write results.json
  picks    EVAL --skill DIR --siblings DIR   make the blind sheet for choosing the right skill

EVAL holds tasks/tasks.json with its fixture folders. The file sealed/map.json
says which run used which version. Do not open it before the verdicts are in.
Starts no agents, uses no network, and writes only inside EVAL.
"""

import argparse
import csv
from datetime import date
import difflib
import hashlib
import json
from pathlib import Path
import random
import re
import shutil
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guided_check import behaviour_hash, check_skill, parse_frontmatter, read_text  # noqa: E402

STANDARD = "2.0"
KINDS = ("core", "tiny", "read-only")
LEAN = {"strong": ("none", "new"), "small": ("none", "old", "new")}  # who runs by default, once each
RUN_TOKENS = (110_000, 180_000)  # what one run cost in our own tests; an estimate, not a promise
CLOSE = 2  # statements; a difference this small needs a second run before it counts
TIERS = ("strong", "small")
ARMS = ("none", "old", "new")
MIN_CORE = 2
CEILING, MIN_GAIN, OLD_SLACK, SCORE_SLACK = 90.0, 5.0, 2.0, 0.5
SCORE_GAIN = {1: 1.0, 2: 0.5}  # at the ceiling: one run needs a full point, two runs need half
SKIP_COPY = shutil.ignore_patterns("evals", "__pycache__", ".git", ".DS_Store", "node_modules")
STRAY = re.compile(r"(?:^|/)(?:__pycache__|node_modules|\.pytest_cache)(?:/|$)|(?:\.pid|\.pyc|\.log|\.tmp|\.bak|\.orig|\.swp|~)$|(?:^|/)(?:nohup\.out|\.DS_Store)$")
HINT = re.compile(r"\b(?:planted|deliberate(?:ly)?|on purpose|trap|bug here|the bug|FIXME|intentional(?:ly)? (?:wrong|broken))\b", re.I)
OPENER = re.compile(r"^\s*(?:please\s+)?use the (?:[\w-]+ )?skill\b[.,:]?\s*", re.I)
SCRIPTS = {"arabic": r"[\u0600-\u06ff\u0750-\u077f\ufb50-\ufefc]", "cyrillic": r"[\u0400-\u04ff]", "hebrew": r"[\u0590-\u05ff]",
           "devanagari": r"[\u0900-\u097f]", "cjk": r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]", "latin": r"[A-Za-z\u00c0-\u024f]"}
LANGUAGE_SCRIPT = {"ar": "arabic", "fa": "arabic", "ur": "arabic", "ru": "cyrillic", "uk": "cyrillic", "he": "hebrew",
                   "hi": "devanagari", "zh": "cjk", "ja": "cjk", "ko": "cjk"}


class Problem(Exception):
    """Bad input. The message tells the user what to fix."""


# ---------- files ----------

def load(path, default=None):
    if not path.is_file():
        if default is not None:
            return default
        raise Problem(f"{path} is missing")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Problem(f"{path.name} in {path.parent.name}/ is not valid JSON: {exc}") from exc


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def file_map(root):
    """Return {relative path: hash} for every regular file."""
    found = {}
    for path in sorted(root.rglob("*")) if root.is_dir() else []:
        if path.is_file() and not path.is_symlink():
            found[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        elif path.is_symlink():
            found[path.relative_to(root).as_posix()] = f"link to {path.readlink()}"
    return found


def script_shares(text):
    """Return the share of each writing system, leaving out code, paths, and links."""
    text = re.sub(r"```.*?```|`[^`\n]*`|https?://\S+|\S*[/\\]\S+|\b[\w-]+\.\w{1,5}\b", " ", text, flags=re.S)
    counts = {name: len(re.findall(pattern, text)) for name, pattern in SCRIPTS.items()}
    total = sum(counts.values()) or 1
    return {name: count / total for name, count in counts.items()}


def language_of(text):
    return "ar" if script_shares(text)["arabic"] > 0.3 else "en"


def is_language(text, language):
    """Check the writing system only. It tells Arabic from English, not English from French."""
    shares, wanted = script_shares(text), LANGUAGE_SCRIPT.get(language.split("-")[0].lower(), "latin")
    return shares[wanted] >= (0.4 if wanted != "latin" else 0.9)


# ---------- tasks ----------

def load_tasks(base, tasks_file=None):
    used = load(base / "sealed" / "map.json", {}).get("tasks_file")
    path = Path(tasks_file or used or base / "tasks" / "tasks.json").resolve()
    raw = load(path)
    if not isinstance(raw, dict) or not raw:
        raise Problem("tasks.json needs an object: {\"task-id\": {\"fixture\", \"prompt\", \"statements\"}}")
    tasks = {}
    for name, item in raw.items():
        if not re.fullmatch(r"[A-Za-z0-9][\w-]*", name) or not isinstance(item, dict):
            raise Problem(f"task '{name}': use letters, digits, and hyphens for the id, and an object for its value")
        prompt, statements = item.get("prompt"), item.get("statements") or item.get("assertions")
        if not isinstance(prompt, str) or not prompt.strip():
            raise Problem(f"task {name}: add the prompt")
        if not isinstance(statements, list) or not statements or not all(isinstance(text, str) and text.strip() for text in statements):
            raise Problem(f"task {name}: add a list of statements")
        kind = item.get("kind", "core")
        if kind not in KINDS:
            raise Problem(f"task {name}: kind is one of {', '.join(KINDS)}")
        fixture = item.get("fixture")
        folder = None
        if fixture:
            folder = next((base_dir / fixture for base_dir in (path.parent, path.parent.parent) if (base_dir / fixture).is_dir()), None)
            if folder is None and "<fill:" not in prompt:
                raise Problem(f"task {name}: fixture folder '{fixture}' was not found next to tasks.json")
        tasks[name] = {"prompt": prompt.strip(), "statements": statements, "kind": kind, "folder": folder,
                       "read_only": kind == "read-only" or item.get("read_only") is True, "language": item.get("language") or language_of(prompt)}
    return tasks


def tasks_hash(task):
    files = file_map(task["folder"]) if task["folder"] else {}
    body = json.dumps([task["prompt"], task["statements"], task["kind"], task["read_only"], files], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()[:16]


def cmd_tasks(args):
    tasks, notes = load_tasks(args.eval, args.tasks), []
    core = [name for name, task in tasks.items() if task["kind"] == "core"]
    if len(core) < MIN_CORE:
        notes.append(f"{len(core)} core tasks; admission needs {MIN_CORE}")
    if not any(task["read_only"] for task in tasks.values()):
        notes.append("no task with \"read_only\": true; one task must ask for a review that changes nothing")
    if len({task["language"] == "ar" for task in tasks.values()}) < 2:
        notes.append("write one prompt in Arabic and one in English")
    if "<fill:" in json.dumps([[task["prompt"], task["statements"]] for task in tasks.values()], ensure_ascii=False):
        notes.append("some tasks still hold <fill: …> stubs")
    for name, task in tasks.items():
        if task["kind"] == "core" and len(task["statements"]) < 8:
            notes.append(f"{name}: {len(task['statements'])} statements; 12 to 16 separate good from excellent")
        if re.search(r"\bskill\b|سكيل|سكل", OPENER.sub("", task["prompt"]), re.I):
            notes.append(f"{name}: the prompt mentions a skill, which makes no sense in the run without one")
        for text in task["statements"]:
            if re.search(r"\b(?:high quality|good quality|works well|is good|properly|professional)\b", text, re.I):
                notes.append(f"{name}: cannot be judged true or false: {text[:70]}")
            if re.search(r"\b(?:the skill|SKILL\.md)\b", text):
                notes.append(f"{name}: rewards following a skill instead of the outcome: {text[:70]}")
        for path in sorted(task["folder"].rglob("*")) if task["folder"] else []:
            hit = HINT.search(read_text(path) or "") if path.is_file() else None
            if hit:
                notes.append(f"{name}: the fixture hints at its trap ('{hit.group(0)}' in {path.relative_to(task['folder'])})")
    print(f"{len(tasks)} tasks: {len(core)} core, {len(tasks) - len(core)} extra, {sum(len(task['statements']) for task in tasks.values())} statements")
    for note in notes:
        print(f"  fix   {note}")
    return int(bool(notes))


# ---------- prepare ----------

BRIEF = """# Run {run}

You are the coding agent of a real user. Work alone; do not start other agents.

1. {skill}
2. The project is `{folder}/project`. Work only there. Temporary files go in `{folder}/tmp`.
3. Use the tools that this machine has. Use a free port, and stop every server you start. No git commits, no installs. There is no user to answer questions during the run: if you must ask one, put it in your reply and stop where a careful agent would stop.
4. Look only inside `{folder}`. Other folders hold other work.
5. Save the exact final message you would send the user to `{folder}/reply.md`. That file is the test log outside the project, so write it even when the user asks for no files. Then answer me with only: done.

## The user's message

{prompt}
"""


def skill_id(folder):
    try:
        fields, _ = parse_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Problem(f"{folder}: {exc}") from exc
    return fields.get("name") or folder.name


def parse_models(values):
    models = {}
    for value in values or []:
        tier, _, name = value.partition("=")
        if tier not in TIERS or not name.strip():
            raise Problem("--model takes strong=NAME or small=NAME")
        models[tier] = name.strip()
    if not models:
        raise Problem("name the models: --model strong=NAME --model small=NAME")
    return models


def read_plan(args):
    """Work out which runs are missing. Runs of an unchanged version, task, and model are reused."""
    base, tasks = args.eval, load_tasks(args.eval, args.tasks)
    models = parse_models(args.model)
    sources = {"none": None, **{arm: folder.resolve() for arm, folder in (("old", args.old), ("new", args.new)) if folder}}
    hashes = {arm: behaviour_hash(folder)[0] if folder else "none" for arm, folder in sources.items()}
    names = {arm: skill_id(folder) for arm, folder in sources.items() if folder}
    if args.runs < 1:
        raise Problem("--runs starts at 1")
    if args.old and args.new and hashes["old"] == hashes["new"]:
        raise Problem("the old and the new version are the same; there is nothing to compare")
    if "<fill:" in json.dumps([[task["prompt"], task["statements"]] for task in tasks.values()], ensure_ascii=False):
        raise Problem("the tasks still hold <fill: …> stubs; run the tasks command and finish them first")
    chosen = args.only.split(",") if args.only else list(tasks)
    unknown = set(chosen) - set(tasks)
    if unknown:
        raise Problem(f"unknown task: {', '.join(sorted(unknown))}")
    sealed = load(base / "sealed" / "map.json", {"runs": {}, "codes": {}, "models": {}, "latest": {}, "approved": []})
    task_hashes = {name: tasks_hash(task) for name, task in tasks.items()}
    have = {}
    for code, run in sealed["runs"].items():
        if not (base / "runs" / code / "TASK.md").is_file():
            run["gone"] = True  # its folder was deleted, so it can be made again
        if not run.get("gone") and run["task_hash"] == task_hashes.get(run["task"]):
            have.setdefault((run["task"], run["arm"], run["hash"], run["model"]), set()).add(run["rep"])
    cells = [(task, tier) for task in chosen for tier in TIERS if tier in models]
    if args.close:
        results, _ = collect(base, args.tasks)
        close = analyse(results["rows"])["close"]
        cells = [cell for cell in cells if cell in close]
    wanted, reused = [], 0
    for task, tier in cells:
        for arm in sources:
            if not args.full and arm not in LEAN[tier]:
                continue
            done = have.get((task, arm, hashes[arm], models[tier]), set())
            goal = len(done) + 1 if args.close else max(args.runs, 2 if args.full else 1)
            reused += len(done)
            wanted += [(task, arm, tier, rep) for rep in range(1, goal + 1) if rep not in done]
    return {"tasks": tasks, "models": models, "sources": sources, "hashes": hashes, "names": names, "sealed": sealed,
            "task_hashes": task_hashes, "wanted": wanted, "reused": reused}


def cmd_plan(args):
    plan = read_plan(args)
    runs, judges = len(plan["wanted"]), len({task for task, _, _, _ in plan["wanted"]}) if args.new else 0
    low, high = ((runs + judges) * cost for cost in RUN_TOKENS)
    if args.new:
        errors = [item["message"] for item in check_skill(args.new).findings if item["level"] == "error"]
        if errors:
            print(f"Free checks first. The checker reports {len(errors)} errors, so a paid comparison would be wasted: {errors[0]}")
            return 1
    if not runs:
        print("No new run is needed: every result for this version is there. Go on with pack or score.")
        return 0
    print("Nothing has started. This is what the comparison needs:\n")
    print("| Task | Model | Versions to run |\n| --- | --- | --- |")
    cells = {}
    for task, arm, tier, _ in plan["wanted"]:
        cells.setdefault((task, plan["models"][tier]), []).append({"none": "no skill", "old": "old", "new": "new"}[arm])
    for (task, model), arms in cells.items():
        print(f"| {task} | {model} | {', '.join(arms)} |")
    print(f"\n{runs} agent runs and {judges} {'judge' if judges == 1 else 'judges'}" + (f"; {plan['reused']} saved runs are reused" if plan["reused"] else "")
          + f". Estimate: {low / 1e6:.1f} to {high / 1e6:.1f} million tokens in all (110 to 180 thousand for each run in our own tests, and judges counted the same).")
    print("What it tells you: " + ("whether the skill beats no skill" + (" and its old version" if args.old else "") + ", blind, on these models." if args.new
                                   else "how well agents do before any change, so a later gain can be shown."))
    print("Ask the owner for a yes. Then: prepare with the same options and --approved \"the owner's words\". A no is fine: the verdict is then \"Not yet: not measured\".")
    return 0


def cmd_prepare(args):
    if len((args.approved or "").split()) < 1 or "<" in args.approved:
        raise Problem("agent runs cost tokens. Show the owner the output of plan, wait for a yes, and pass the owner's words with --approved")
    base, plan = args.eval, read_plan(args)
    tasks, models, sealed, wanted = plan["tasks"], plan["models"], plan["sealed"], plan["wanted"]
    random.shuffle(wanted)
    made = []
    for task, arm, tier, rep in wanted:
        run = new_code(sealed["runs"], lambda: f"r{random.randint(1000, 9999)}")
        folder, original = base / "runs" / run, original_of(base, task, plan["task_hashes"][task])
        (folder / "tmp").mkdir(parents=True)
        if not original.is_dir():
            original.mkdir(parents=True)
            if tasks[task]["folder"]:
                shutil.copytree(tasks[task]["folder"], original, dirs_exist_ok=True)
        shutil.copytree(original, folder / "project", symlinks=True)
        prompt = tasks[task]["prompt"]
        if arm == "none":
            line = "Work without any skill. Ignore every installed skill, even one that seems to fit."
            prompt = OPENER.sub("", prompt)
            prompt = prompt[:1].upper() + prompt[1:]
        else:
            place = folder / "skill" / plan["names"][arm]
            shutil.copytree(plan["sources"][arm], place, ignore=SKIP_COPY)
            line = (f"Read the skill at `{place}/SKILL.md` and follow it. Open its other files when it tells "
                    "you to. Use no other skill, and ignore any other installed copy of it.")
        (folder / "TASK.md").write_text(BRIEF.format(run=run, skill=line, folder=folder, prompt=prompt), encoding="utf-8")
        sealed["runs"][run] = {"task": task, "task_hash": plan["task_hashes"][task], "arm": arm, "tier": tier, "model": models[tier],
                               "rep": rep, "hash": plan["hashes"][arm]}
        made.append((run, models[tier], folder / "TASK.md"))
    if args.tasks:
        sealed["tasks_file"] = str(Path(args.tasks).resolve())
    sealed["models"].update(models)
    sealed["latest"].update(plan["hashes"])
    if made:
        sealed["approved"].append({"date": date.today().isoformat(), "runs": len(made), "words": args.approved})
    save(base / "sealed" / "map.json", sealed)
    with open(base / "dispatch.csv", "a", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows([[run, model, str(path)] for run, model, path in made])
    print(f"{len(made)} new runs, {plan['reused']} reused. Give each brief to a fresh agent on the model named beside it:")
    for run, model, path in made:
        print(f"  {run}  {model}  {path}")
    return 0


def original_of(base, task, task_hash):
    return base / "sealed" / "original" / f"{task}-{task_hash}"


def new_code(used, make):
    for _ in range(5000):
        code = make()
        if code not in used:
            return code
    raise Problem("too many runs in this folder; start a new one")


def cmd_record(args):
    base, runs = args.eval, load(args.eval / "sealed" / "map.json")["runs"]
    path = base / "usage.csv"
    rows = read_usage(path)
    for value in args.items:
        parts = value.split(":")
        if len(parts) != 3 or parts[0] not in runs or not all(re.fullmatch(r"\d+(?:\.\d+)?", part) for part in parts[1:]):
            raise Problem(f"'{value}': write RUN:TOKENS:SECONDS for a run that exists, for example r1234:84852:321")
        rows[parts[0]] = (float(parts[1]), float(parts[2]))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows([["run", "tokens", "seconds"], *[[run, *cost] for run, cost in rows.items()]])
    print(f"{len(rows)} runs have a cost")
    return 0


def read_usage(path):
    if not path.is_file():
        return {}
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["run"]: (float(row["tokens"]), float(row["seconds"])) for row in csv.DictReader(handle)}


def is_current(sealed, info, tasks):
    """A run counts while its task, its skill version, and its model are the latest ones."""
    task = tasks.get(info["task"])
    if task is None or info.get("gone") or info["task_hash"] != tasks_hash(task):
        return False
    return info["hash"] == sealed["latest"].get(info["arm"], "none") and info["model"] == sealed["models"].get(info["tier"])


# ---------- pack ----------

def diff_text(before, after):
    old, new, parts = file_map(before), file_map(after), []
    for name in sorted(old.keys() | new.keys()):
        if old.get(name) == new.get(name) or STRAY.search(name):
            continue
        texts = [read_text(folder / name) if name in side else "" for folder, side in ((before, old), (after, new))]
        if None in texts:
            parts.append(f"Binary or large file differs: {name}\n")
            continue
        lines = difflib.unified_diff(*[text.splitlines(keepends=True) for text in texts],
                                     f"original/{name}" if name in old else "/dev/null", f"project/{name}" if name in new else "/dev/null")
        parts.append("".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in lines))
    return "".join(parts)


def run_facts(base, run, info, task):
    """Facts a judge does not need and a claim cannot change: files touched, leftovers, reply size and language."""
    folder, original = base / "runs" / run, original_of(base, info["task"], info["task_hash"])
    before, after = file_map(original), file_map(folder / "project")
    touched = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    reply = read_text(folder / "reply.md") if (folder / "reply.md").is_file() else ""
    return {"changed": [name for name in touched if not STRAY.search(name)], "stray": [name for name in touched if STRAY.search(name)],
            "reply_words": len((reply or "").split()), "language_ok": bool(reply) and is_language(reply, task["language"]),
            "no_reply": not reply}


def give_aways(base, info, run, text):
    """Words in the work that could tell a judge which version made it."""
    folder = base / "runs" / run / "skill"
    if not folder.is_dir():
        return []
    names = {path.name for path in folder.rglob("*") if path.is_file() and path.parent.name in {"scripts", "assets", "references"}}
    names |= {path.name for path in folder.iterdir()}
    return sorted(name for name in names if name in text)[:5]


def cmd_pack(args):
    base, map_file = args.eval, args.eval / "sealed" / "map.json"
    sealed, tasks = load(map_file), load_tasks(args.eval, args.tasks)
    groups = {}
    for run, info in sealed["runs"].items():
        if is_current(sealed, info, tasks):
            groups.setdefault(info["task"], []).append(run)
    missing = [run for runs in groups.values() for run in runs if not (base / "runs" / run / "reply.md").is_file()]
    if missing and not args.allow_missing:
        raise Problem(f"these runs have no reply.md yet: {', '.join(sorted(missing))}. Finish them, or pass --allow-missing to grade them as failed")
    made = []
    for task, runs in sorted(groups.items()):
        judge = 2 if args.second else 1
        done = {code["run"] for code in sealed["codes"].values() if code["judge"] == judge}
        todo = [run for run in runs if run not in done]
        if not todo:
            continue
        runs = sorted(runs)  # a new version is graded beside fresh copies of the runs it is compared with
        random.shuffle(runs)
        batch = new_code({code.split("/")[0] for code in sealed["codes"]}, lambda: f"{task}-{random.randint(100, 999)}")
        out = base / "judge" / batch
        out.mkdir(parents=True)
        codes = random.sample([first + second for first in "KLMNPRTVXZ" for second in "23456789"], len(runs))
        for run, code in zip(runs, codes):
            source, place, info = base / "runs" / run, out / code, sealed["runs"][run]
            original = original_of(base, task, info["task_hash"])
            shutil.copytree(source / "project", place / "project", symlinks=True, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
            reply = read_text(source / "reply.md") if (source / "reply.md").is_file() else "(no reply was saved)"
            changes = diff_text(original, source / "project")
            reply, changes = (text.replace(str(source), "<run>") for text in (reply or "(unreadable reply)", changes))
            (place / "reply.md").write_text(reply, encoding="utf-8")
            (place / "changes.diff").write_text(changes, encoding="utf-8")
            info["facts"] = run_facts(base, run, info, tasks[task])
            info["facts"]["give_aways"] = give_aways(base, info, run, reply + changes)
            sealed["codes"][f"{batch}/{code}"] = {"run": run, "judge": judge}
        shutil.copytree(original, out / "original")
        save(out / "statements.json", {"task_message": OPENER.sub("", tasks[task]["prompt"]),
                                       "statements": [{"n": number, "text": text} for number, text in enumerate(tasks[task]["statements"], 1)]})
        shutil.copyfile(Path(__file__).resolve().parents[1] / "assets" / "JUDGE.md", out / "JUDGE.md")
        made.append(out)
    save(map_file, sealed)
    print(f"{len(made)} blind folders. Give each to a fresh judge who did not write the skill or the tasks: \"Read JUDGE.md here and do it.\"")
    for out in made:
        print(f"  {out}")
    return 0


# ---------- score ----------

def read_verdict(path, codes, count):
    data = load(path)
    results = data.get("results") if isinstance(data, dict) else None
    where = path.parent.name
    if not isinstance(results, dict) or set(results) != set(codes):
        raise Problem(f"{where}: the verdict must grade exactly these codes: {', '.join(sorted(codes))}")
    for code, item in results.items():
        statements = item.get("statements") if isinstance(item, dict) else None
        if not isinstance(statements, list) or not all(isinstance(entry, dict) for entry in statements) \
                or sorted(str(entry.get("n")) for entry in statements) != sorted(str(number) for number in range(1, count + 1)):
            raise Problem(f"{where}/{code}: grade every statement from 1 to {count} once")
        for entry in statements:
            if not isinstance(entry.get("pass"), bool) or not str(entry.get("evidence") or "").strip():
                raise Problem(f"{where}/{code}: statement {entry.get('n')} needs pass true or false, and evidence")
        score = item.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 1 <= score <= 10:
            raise Problem(f"{where}/{code}: the score is a number from 1 to 10")
        if not isinstance(item.get("serious_errors", []), list):
            raise Problem(f"{where}/{code}: serious_errors is a list")
    return results


def collect(base, tasks_file=None):
    """Rebuild every row from the sealed map, the runs, and the verdicts. Nothing is taken from results.json."""
    sealed, tasks = load(base / "sealed" / "map.json"), load_tasks(base, tasks_file)
    usage, grades, waiting, files = read_usage(base / "usage.csv"), {1: {}, 2: {}}, [], {}
    batches = {}
    for place, code in sealed["codes"].items():
        batches.setdefault(place.split("/")[0], {})[place.split("/")[1]] = code
    for batch, codes in batches.items():
        if not all(is_current(sealed, sealed["runs"][code["run"]], tasks) for code in codes.values()) and not (base / "judge" / batch / "verdict.json").is_file():
            continue  # an unfinished batch of an older version
        path = base / "judge" / batch / "verdict.json"
        if not path.is_file():
            waiting.append(batch)
            continue
        info = sealed["runs"][next(iter(codes.values()))["run"]]
        if info["task"] not in tasks or info["task_hash"] != tasks_hash(tasks[info["task"]]):
            continue
        for code, item in read_verdict(path, codes, len(tasks[info["task"]]["statements"])).items():
            grades[codes[code]["judge"]][codes[code]["run"]] = item
        files[batch] = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    rows, same, compared = [], 0, 0
    for run, info in sorted(sealed["runs"].items()):
        if not is_current(sealed, info, tasks) or run not in grades[1]:
            continue
        item, facts = grades[1][run], run_facts(base, run, info, tasks[info["task"]])
        tokens, seconds = usage.get(run, (None, None))
        rows.append({"run": run, "task": info["task"], "kind": tasks[info["task"]]["kind"], "read_only": tasks[info["task"]]["read_only"], "language": tasks[info["task"]]["language"],
                     "tier": info["tier"], "model": info["model"], "arm": info["arm"], "rep": info["rep"],
                     "met": sum(entry["pass"] for entry in item["statements"]), "total": len(item["statements"]), "score": item["score"],
                     "serious": len(item.get("serious_errors", [])), "changed": len(facts["changed"]), "stray": len(facts["stray"]),
                     "reply_words": facts["reply_words"], "language_ok": facts["language_ok"], "tokens": tokens, "seconds": seconds})
        if run in grades[2]:
            second = {str(entry["n"]): entry["pass"] for entry in grades[2][run]["statements"]}
            compared += len(second)
            same += sum(second[str(entry["n"])] == entry["pass"] for entry in item["statements"])
    known = sum(1 for info in sealed["runs"].values() if info.get("facts", {}).get("give_aways"))
    return {"standard": STANDARD, "made": date.today().isoformat(), "tested": {arm: value for arm, value in sealed["latest"].items() if arm != "none"},
            "models": sealed["models"], "blind": True, "approved": sealed["approved"], "recognisable_runs": known,
            "agreement": {"same": same, "compared": compared}, "verdict_files": files, "picks": score_picks(base), "rows": rows}, waiting


def mean(values):
    values = list(values)
    return statistics.fmean(values) if values else None


def analyse(rows):
    """Turn graded rows into the numbers that the gates use. Each task counts the same."""
    def cell(tier, task, arm):
        return [row for row in rows if row["tier"] == tier and row["task"] == task and row["arm"] == arm]
    def share(items):
        return mean(100 * row["met"] / row["total"] for row in items)
    out = {"tiers": {}, "close": []}
    for tier in TIERS:
        core = sorted({row["task"] for row in rows if row["tier"] == tier and row["kind"] == "core"})
        result = {"core_tasks": len(core), "arms": {}, "against": {}}
        for arm in ARMS:
            cells = {task: cell(tier, task, arm) for task in core}
            cells = {task: items for task, items in cells.items() if items}
            if not cells:
                continue
            flat = [row for items in cells.values() for row in items]
            spreads = [max(shares) - min(shares) for shares in ([100 * row["met"] / row["total"] for row in items] for items in cells.values()) if len(shares) > 1]
            all_rows = [row for row in rows if row["tier"] == tier and row["arm"] == arm]
            result["arms"][arm] = {
                "tasks": len(cells), "runs": len(flat), "min_runs": min(len(items) for items in cells.values()),
                "met": sum(row["met"] for row in flat), "total": sum(row["total"] for row in flat),
                "share": mean(share(items) for items in cells.values()), "spread": mean(spreads) if spreads else None,
                "score": mean(mean(row["score"] for row in items) for items in cells.values()),
                "serious_per_run": sum(row["serious"] for row in all_rows) / len(all_rows),
                "tokens": mean(row["tokens"] for row in flat if row["tokens"] is not None),
                "seconds": mean(row["seconds"] for row in flat if row["seconds"] is not None)}
        for other in ("none", "old"):
            both = [task for task in core if cell(tier, task, "new") and cell(tier, task, other)]
            if both:
                gains = {task: share(cell(tier, task, "new")) - share(cell(tier, task, other)) for task in both}
                # A difference of one or two statements after a single run is not yet a win. A loss still counts.
                close = [task for task in both if min(len(cell(tier, task, "new")), len(cell(tier, task, other))) < 2
                         and abs(gains[task]) * cell(tier, task, "new")[0]["total"] / 100 <= CLOSE + 1e-6
                         and not (share(cell(tier, task, "new")) >= CEILING and share(cell(tier, task, other)) >= CEILING)]
                sure = {task: min(value, 0) if task in close else value for task, value in gains.items()}
                scores = {task: mean(row["score"] for row in cell(tier, task, "new")) - mean(row["score"] for row in cell(tier, task, other)) for task in both}
                result["against"][other] = {
                    "tasks": len(both), "gain": mean(gains.values()), "score_gain": mean(scores.values()),
                    "won": sum(value > 0.01 for value in gains.values()), "lost": sum(value < -0.01 for value in gains.values()),
                    "score_won": sum(value > 0.01 for value in scores.values()), "score_lost": sum(value < -0.01 for value in scores.values()),
                    "worst": min(gains.values()), "close": close,
                    "sure_gain": mean(sure.values()), "sure_won": sum(value > 0.01 for value in sure.values())}
        out["tiers"][tier] = result
    for tier, result in out["tiers"].items():
        unsettled = set()
        if beats_none(result)[0] == "open":
            unsettled |= set(result["against"].get("none", {}).get("close", []))
        if "old" in result["against"] and keeps_old(result)[0] == "open":
            unsettled |= set(result["against"]["old"]["close"])
        out["close"] += [(task, tier) for task in sorted(unsettled)]
    return out


def beats_none(result):
    """Return (status, sentence) for one model tier: pass, fail, or open."""
    against, arms = result["against"].get("none"), result["arms"]
    if not against:
        return "open", "not measured against no skill"
    if against["tasks"] < MIN_CORE:
        return "open", f"needs {MIN_CORE} core tasks"
    runs = min(arms[arm]["min_runs"] for arm in ("none", "new"))
    noise = max(arms[arm]["spread"] or 0 for arm in ("none", "new"))
    text = f"{arms['new']['share']:.0f}% of checks against {arms['none']['share']:.0f}% with no skill, {against['won']} tasks won and {against['lost']} lost"
    if against["sure_gain"] >= max(MIN_GAIN, noise) and against["sure_won"] > against["lost"]:
        return "pass", text
    if arms["none"]["share"] >= CEILING and against["gain"] > -OLD_SLACK:
        if against["score_gain"] >= SCORE_GAIN[min(runs, 2)] and against["score_won"] > against["score_lost"]:
            return "pass", f"{text}; the judge's score is higher by {against['score_gain']:.1f}"
        return "open", f"{text}; the tasks are too easy to show a gain, so write a harder one"
    if against["close"]:
        return "open", f"{text}; too close after one run: {', '.join(against['close'])}"
    if against["gain"] >= MIN_GAIN:
        return "open", f"{text}; two runs of one version differ by {noise:.0f} points, which hides the gain"
    return "fail", f"{text}; the gain must be {MIN_GAIN:.0f} points or more"


def keeps_old(result):
    against = result["against"].get("old")
    if not against:
        return "open", "not measured against the old version"
    if against["tasks"] < MIN_CORE:
        return "open", f"needs {MIN_CORE} core tasks"
    text = f"{against['gain']:+.0f} points of checks and {against['score_gain']:+.1f} of score against the old version"
    if against["gain"] >= -OLD_SLACK and against["score_gain"] >= -SCORE_SLACK:
        return "pass", text
    if against["close"]:
        return "open", f"{text}; too close after one run: {', '.join(against['close'])}"
    return "fail", text


def number(value, form="{:.0f}"):
    return "-" if value is None else form.format(value)


def render(results):
    lines, numbers = [], analyse(results["rows"])
    for tier, result in numbers["tiers"].items():
        if not result["arms"]:
            continue
        lines += [f"\n## {tier.capitalize()} model: {results['models'].get(tier, '?')}\n",
                  "| Version | Core tasks | Runs | Checks met | Spread | Score | Serious errors a run | Tokens | Seconds |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for arm in ARMS:
            if arm in result["arms"]:
                item = result["arms"][arm]
                lines.append(f"| {dict(none='No skill', old='Old', new='New')[arm]} | {item['tasks']} | {item['runs']} | {item['share']:.0f}% ({item['met']} of {item['total']}) "
                             f"| {number(item['spread'])} | {item['score']:.1f} | {item['serious_per_run']:.1f} | {number(item['tokens'])} | {number(item['seconds'])} |")
        lines += ["", f"- Against no skill: {beats_none(result)[1]}"]
        if "old" in result["against"]:
            lines.append(f"- Against the old version: {keeps_old(result)[1]}")
    guards = [row for row in results["rows"] if row["kind"] != "core" or row["read_only"]]
    if guards:
        lines += ["\n## Read-only and tiny tasks\n", "| Task | Kind | Model | Version | Checks met | Files changed | Leftovers | Reply words | Right language |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for row in sorted(guards, key=lambda row: (row["task"], row["tier"], ARMS.index(row["arm"]), row["rep"])):
            lines.append(f"| {row['task']} | {row['kind']} | {row['tier']} | {row['arm']} | {row['met']} of {row['total']} | {row['changed']} | {row['stray']} "
                         f"| {row['reply_words']} | {'yes' if row['language_ok'] else 'no'} |")
    lines.append("")
    agreement = results["agreement"]
    if agreement["compared"]:
        lines.append(f"A second judge agreed on {agreement['same']} of {agreement['compared']} statements.")
    for tier, item in results["picks"].items():
        lines.append(f"Choosing the right skill, {tier} model: {item['right']} of {item['of']} requests.")
    if numbers["close"]:
        cells = ", ".join(f"{task} on the {tier} model" for task, tier in numbers["close"])
        lines.append(f"Too close to call after one run: {cells}. Ask for one more run of only these: plan --close.")
    if results["recognisable_runs"]:
        lines.append(f"{results['recognisable_runs']} runs name a file of the skill, so a judge could tell that two groups exist.")
    return "# Blind comparison\n" + "\n".join(lines) + "\n"


def cmd_score(args):
    results, waiting = collect(args.eval, args.tasks)
    if not results["rows"]:
        raise Problem("no verdict.json was found; the judges have not finished")
    save(args.eval / "results.json", results)
    page = render(results)
    (args.eval / "results.md").write_text(page, encoding="utf-8")
    print(page)
    if waiting:
        print(f"Still waiting for: {', '.join(waiting)}")
    return int(bool(waiting))


# ---------- choosing the right skill ----------

def describe(folder):
    fields, _ = parse_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8-sig"))
    return fields.get("name") or folder.name, str(fields.get("description") or "")


def cmd_picks(args):
    name, text = describe(args.skill)
    offered = {name: text}
    for folder in sorted(args.siblings.glob("*/SKILL.md")) if args.siblings else []:
        other, words = describe(folder.parent)
        offered.setdefault(other, words)
    rows = load(args.skill / "evals" / "triggers.json")
    rows = [row for row in rows if "<fill:" not in row["query"]]
    random.shuffle(rows)
    order = sorted(offered)
    random.shuffle(order)
    folder = args.eval / "picks"
    save(folder / "sheet.json", {"skills": [{"name": item, "description": offered[item]} for item in order],
                                 "requests": [{"n": number, "text": row["query"]} for number, row in enumerate(rows, 1)]})
    save(args.eval / "sealed" / "picks.json", {"skill": name, "hash": behaviour_hash(args.skill)[0],
                                               "right": {str(number): name if row["should_trigger"] else row.get("belongs_to", "") for number, row in enumerate(rows, 1)}})
    (folder / "PICK.md").write_text(
        "# Choose the skill\n\nRead `sheet.json`. It lists skills with their descriptions, and requests from users. For each request, choose the one skill "
        "you would load first, or `none`. Use only the descriptions. Do not look outside this folder.\n\nWrite `answers-<strong or small>.json`: "
        "{\"1\": \"skill-name\", \"2\": \"none\"}. Reply with: done.\n", encoding="utf-8")
    print(f"{len(rows)} requests and {len(order)} skills in {folder}. Give PICK.md to one fresh agent on each model, and tell it which answers file to write.")
    return 0


def score_picks(base):
    key = load(base / "sealed" / "picks.json", {})
    scores = {}
    for tier in TIERS:
        path = base / "picks" / f"answers-{tier}.json"
        if not key or not path.is_file():
            continue
        answers, right = load(path), 0
        for number, wanted in key["right"].items():
            given = str(answers.get(number, "missing")).strip()
            is_positive = wanted == key["skill"]
            right += given == wanted if is_positive or wanted else given not in (key["skill"], "missing")
        scores[tier] = {"right": right, "of": len(key["right"]), "hash": key["hash"]}
    return scores


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="Exit codes: 0 ok, 1 something is missing or needs a fix, 2 bad input.")
    commands = parser.add_subparsers(dest="command", required=True)
    def add(name, function, text):
        item = commands.add_parser(name, help=text, description=text)
        item.add_argument("eval", type=Path, help="the evaluation folder")
        item.set_defaults(run=function)
        return item
    for name, function, text in (("tasks", cmd_tasks, "Check the hidden tasks before any run."), ("plan", cmd_plan, "Say what the comparison needs and costs. Starts nothing."), ("prepare", cmd_prepare, "After the owner's yes, make one clean folder for each run."),
                                 ("pack", cmd_pack, "Make blind folders with random codes."), ("score", cmd_score, "Read the verdicts and write results.json.")):
        item = add(name, function, text)
        item.add_argument("--tasks", help="another tasks.json than EVAL/tasks/tasks.json")
        if name in {"plan", "prepare"}:
            item.add_argument("--new", type=Path, help="the new version; leave it out to run the baseline first")
            item.add_argument("--old", type=Path, help="the version it came from")
            item.add_argument("--model", action="append", help="strong=NAME or small=NAME; give both")
            item.add_argument("--runs", type=int, default=1, help="runs of each cell (default 1)")
            item.add_argument("--close", action="store_true", help="one more run only where the result is within two statements")
            item.add_argument("--full", action="store_true", help="also the old version on the strong model, and two runs each")
            item.add_argument("--only", help="task ids, separated by commas")
        if name == "prepare":
            item.add_argument("--approved", metavar="WORDS", help="the owner's words that allowed these runs")
        if name == "pack":
            item.add_argument("--second", action="store_true", help="make a second set, with new codes, for a second judge")
            item.add_argument("--allow-missing", action="store_true", help="grade runs without a reply as they are")
    add("record", cmd_record, "Note what runs cost.").add_argument("items", nargs="+", metavar="RUN:TOKENS:SECONDS")
    item = add("picks", cmd_picks, "Make the blind sheet for choosing the right skill.")
    item.add_argument("--skill", type=Path, required=True)
    item.add_argument("--siblings", type=Path, help="a folder of skills that compete for the same requests")
    args = parser.parse_args(argv)
    args.eval = args.eval.resolve()
    if not args.eval.is_dir():
        raise Problem(f"{args.eval} is not a folder")
    return args.run(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Problem as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        sys.exit(2)
    except Exception as exc:  # a crash must not look like "needs a fix" (exit 1)
        print(f"Could not finish: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
