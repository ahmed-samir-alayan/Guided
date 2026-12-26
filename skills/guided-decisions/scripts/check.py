#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Check a draft before it is sent, and look after saved decisions.

  draft     length, tool talk, numbers with no source, leaks, and promises
  due       saved decisions with a review date or tripwire that has come
  outcomes  what was expected against what happened, by confidence
  brief, run, summary   structured files from project memory

Reads files only and uses no network.
"""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import statistics
import sys
from urllib.parse import urlsplit

sys.dont_write_bytecode = True  # leave the installed skill folder unchanged
sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works with python3 -I

METRICS = ("followups", "avoidable_followups", "elapsed_ms", "tokens")
OPTIONAL_METRICS = ("sources_reused", "sources_rechecked", "first_usable_ms")
CHECK_DEPTHS = {"quick", "focused", "deep"}
APPROVAL = {"not_requested", "pending", "approved"}
RUN_STATUS = {"open", "answered", "blocked", "verified"}
MEMORY = {"off", "miss", "hit", "refreshed", "unavailable"}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
RECORD_LINE = re.compile(r"^\s*(?:[-*]\s+)?\**(Status|Review by|Tripwire)\**\s*:\**\s*(.*?)\s*$", re.I)
CLOSED = re.compile(r"(?:closed|superseded|dropped)(?=\s*$|\s*[.,;:(|]|\s+(?:by|on|in|since)\b|\s+\d)", re.I)
FENCE = re.compile(r"\s*(`{3,}|~{3,})(.*)$")
TRIPWIRE_PARTS = ("signal", "threshold", "who watches", "what we do", "check by date")
OUTCOME_LINE = re.compile(r"^\s*(?:[-*]\s+)?\**Outcome\**\s*:\**\s*(.*?)\s*$", re.I)
OUTCOME_PARTS = ("date", "expected", "happened", "held, partly, or broke", "confidence")
VERDICTS, CONFIDENCE = ("held", "partly", "broke"), ("high", "medium", "low")
MAX_RECORD_BYTES = 1_000_000


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Duplicate JSON field: {key}")
        fields[key] = value
    return fields


def load_object(path):
    with path.open(encoding="utf-8") as source:
        data = json.load(source, object_pairs_hook=unique_fields)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    return data


def approval_errors(data, project):
    approval = data.get("approval")
    errors = []
    if not isinstance(approval, str) or approval not in APPROVAL:
        errors.append("approval: expected not_requested, pending, or approved")
    elif approval == "approved" and not nonempty(data.get("approval_ref")):
        errors.append("approval_ref: cite the user's approval")
    elif approval != "approved" and data.get("approval_ref") is not None:
        errors.append("approval_ref: set it only when approval is approved")
    if data.get("status") == "verified" and not nonempty(data.get("verification_ref")):
        errors.append("verification_ref: cite the observed verification")
    for field in ("approval_ref", "verification_ref"):
        ref = data.get(field)
        if isinstance(ref, str) and ref.startswith("file:"):
            issue = check_ref(ref, project)
            if issue:
                errors.append(f"{field}: {issue}")
    return errors


def check_ref(ref, project):
    if not nonempty(ref):
        return "provide a specific evidence reference"
    if ref.startswith("source:") and nonempty(ref.removeprefix("source:")):
        return None
    if ref.startswith("file:"):
        raw_path = ref.removeprefix("file:")
        candidate = Path(raw_path)
        if not nonempty(raw_path) or candidate.is_absolute():
            return "use a project-relative path after file:"
        try:
            resolved = (project / candidate).resolve()
            if not resolved.is_relative_to(project):
                return "path points outside the chosen project"
            if resolved.is_file():
                return None
        except (OSError, RuntimeError, ValueError):
            return "file reference could not be resolved"
        return "referenced project file was not found"
    try:
        url = urlsplit(ref)
        if url.scheme in {"https", "http"} and url.hostname and not any(char.isspace() for char in ref):
            return None
    except ValueError:
        pass
    return "use https://, file:<project-relative path>, or source:<specific fixture or handoff ID>"


def check_brief(data, project):
    errors = approval_errors(data, project)
    for field in ("recommendation", "decisive_reason", "next_action"):
        if not nonempty(data.get(field)):
            errors.append(f"{field}: add a short statement")
    if data.get("status") not in ("advice", "blocked", "verified"):
        errors.append("status: expected advice, blocked, or verified")
    entries = data.get("evidence")
    if not isinstance(entries, list) or not entries:
        return errors + ["evidence: add a claim and reference for the decisive evidence"]
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            errors.append(f"evidence[{index}]: expected an object with claim and ref")
            continue
        if not nonempty(entry.get("claim")):
            errors.append(f"evidence[{index}].claim: describe what the evidence supports")
        issue = check_ref(entry.get("ref"), project)
        if issue:
            errors.append(f"evidence[{index}].ref: {issue}")
    return errors


def check_run(data, filename, project):
    errors = approval_errors(data, project)
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        errors.append("schema_version: expected the integer 1")
    run_id = data.get("invocation_id")
    if not isinstance(run_id, str) or not SAFE_ID.fullmatch(run_id) or run_id != filename:
        errors.append("invocation_id: use a filename-safe ID matching the filename stem")
    try:
        timestamp = datetime.fromisoformat(data.get("invoked_at", "").replace("Z", "+00:00"))
        if timestamp.tzinfo is None or timestamp.utcoffset() != timezone.utc.utcoffset(timestamp):
            raise ValueError
    except (AttributeError, ValueError):
        errors.append("invoked_at: use a valid UTC timestamp, e.g. 2026-12-12T09:30:00Z")
    for field, allowed in (("status", RUN_STATUS), ("memory", MEMORY)):
        if not isinstance(data.get(field), str) or data[field] not in allowed:
            errors.append(f"{field}: expected one of {', '.join(sorted(allowed))}")
    for field in METRICS + OPTIONAL_METRICS:
        value = data.get(field)
        if (field in METRICS and field not in data) or (value is not None and (type(value) is not int or value < 0)):
            errors.append(f"{field}: use a nonnegative integer or null")
    depth = data.get("check_depth")
    if depth is not None and (not isinstance(depth, str) or depth not in CHECK_DEPTHS):
        errors.append("check_depth: use quick, focused, deep, or null")
    total = data.get("followups")
    avoidable = data.get("avoidable_followups")
    if type(total) is int and type(avoidable) is int and avoidable > total:
        errors.append("avoidable_followups: cannot exceed total followups")
    for field in ("issue", "skill_version", "approval_ref", "verification_ref"):
        if data.get(field) is not None and not nonempty(data[field]):
            errors.append(f"{field}: use a nonempty string or null")
    if nonempty(data.get("issue")) and not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", data["issue"]):
        errors.append("issue: use a short lowercase code such as missing_source")
    return errors


def summarize(folder, project):
    if not folder.is_dir():
        raise ValueError("Evaluation folder not found")
    runs = []
    invalid = {}
    for path in sorted(folder.glob("*.json")):
        try:
            if not path.is_file() or path.is_symlink():
                raise ValueError("Expected a regular local JSON file")
            event = load_object(path)
            errors = check_run(event, path.stem, project)
        except (OSError, ValueError, RecursionError) as exc:
            errors = [str(exc)]
        if errors:
            invalid[path.name] = errors
        else:
            runs.append(event)
    stats = {}
    for field in METRICS + OPTIONAL_METRICS:
        observed = [run[field] for run in runs if run.get(field) is not None]
        stats[field] = {
            "observed": len(observed),
            "unknown": len(runs) - len(observed),
            "sum": sum(observed) if observed else None,
            "median": statistics.median(observed) if observed else None,
        }
    depths = Counter(run["check_depth"] for run in runs if run.get("check_depth") is not None)
    return {
        "check_depth": {
            "counts": dict(depths),
            "observed": sum(depths.values()),
            "unknown": len(runs) - sum(depths.values()),
        },
        "files": len(runs) + len(invalid),
        "calls": len(runs),
        "status": dict(Counter(run["status"] for run in runs)),
        "memory": dict(Counter(run["memory"] for run in runs)),
        "issues": dict(Counter(run["issue"] for run in runs if run.get("issue"))),
        "metrics": stats,
        "invalid_files": invalid,
    }


def read_date(text):
    """Return a date from the start of the text, or None. Expects YYYY-MM-DD."""
    match = re.match(r"(?:check by\s+)?(\d{4}-\d{2}-\d{2})\b", text.strip(), re.I)
    try:
        return date.fromisoformat(match.group(1)) if match else None
    except ValueError:
        return None


def next_fence(line, number, fence):
    """Return the open fence after this line as (marker, line number), or None."""
    match = FENCE.match(line)
    if not match:
        return fence
    marker, rest = match.groups()
    if fence is None:
        return marker, number
    closes = marker.startswith(fence[0]) and not rest.strip()
    return None if closes else fence


def record_lines(text):
    """Return (watch lines, line number of an unclosed fence that hides watch lines, or None).

    Fenced examples and the Changes history are skipped.
    """
    found, hidden = [], []
    fence, history = None, False
    for number, line in enumerate(text.splitlines(), start=1):
        before, fence = fence, next_fence(line, number, fence)
        if before is None and fence is not None:
            hidden = []
        if fence is None and line.startswith("#"):
            history = line.lstrip("# ").strip().lower() == "changes"
        match = RECORD_LINE.match(line)
        if match and not history:
            (found if fence is None else hidden).append((number, match.group(1).lower(), match.group(2)))
    return found, fence[1] if fence and hidden else None


def review_item(number, value, limit):
    when = read_date(value)
    if when is None:
        return {"line": number, "problem": "Review by: use YYYY-MM-DD"}
    return {"line": number, "what": "review", "date": when.isoformat()} if when <= limit else None


def tripwire_item(number, value, limit):
    parts = [part.strip() for part in value.split("|")]
    if len(parts) != len(TRIPWIRE_PARTS) or not all(parts):
        return {"line": number, "problem": "Tripwire: needs " + " | ".join(TRIPWIRE_PARTS)}
    when = read_date(parts[4])
    if when is None:
        return {"line": number, "problem": "Tripwire: end with a check by date, YYYY-MM-DD"}
    if when > limit:
        return None
    detail = dict(zip(("signal", "threshold", "who", "action"), parts))
    return {"line": number, "what": "tripwire", "date": when.isoformat(), **detail}


def look_at_record(path, limit):
    """Return (state, items) where state is open, closed, or unwatched."""
    if path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError("Record is over 1 MB")
    lines, open_fence = record_lines(path.read_text(encoding="utf-8"))
    status = [value.replace("*", "").strip() for _, name, value in lines if name == "status" and value]
    if status and CLOSED.match(status[-1]):
        return "closed", []
    readers = {"review by": review_item, "tripwire": tripwire_item}
    watched = [(number, name, value) for number, name, value in lines if name in readers]
    items = [readers[name](number, value, limit) for number, name, value in watched]
    if open_fence:
        items.append({"line": open_fence, "problem": "This code fence is never closed, so the watch lines after it "
                                                     "were not read"})
    return ("open" if items or watched else "unwatched"), [item for item in items if item]


def record_paths(path):
    if path.is_file():
        return [path]
    if not path.is_dir():
        raise ValueError("Record file or folder not found")
    return [item for item in sorted(path.rglob("*.md")) if item.is_file() and not item.is_symlink()]


def find_due(path, today, within):
    limit = today + timedelta(days=within)
    states, due, problems = Counter(), [], []
    unwatched = []
    for record in record_paths(path):
        name = record.name if record == path else record.relative_to(path).as_posix()
        try:
            state, items = look_at_record(record, limit)
        except (OSError, ValueError) as exc:
            problems.append({"record": name, "problem": f"Could not read: {exc}"})
            continue
        states[state] += 1
        if state == "unwatched":
            unwatched.append(name)
        for item in items:
            (problems if "problem" in item else due).append({"record": name, **item})
    return {
        "today": today.isoformat(), "through": limit.isoformat(),
        "records": sum(states.values()), "closed": states["closed"],
        "due": sorted(due, key=lambda item: (item["date"], item["record"])),
        "problems": problems, "no_review_set": unwatched,
    }


def due_text(result):
    lines = [f"{len(result['due'])} due through {result['through']}, from {result['records']} record(s)"]
    for item in result["due"]:
        detail = "review the decision" if item["what"] == "review" else (
            f"check {item['signal']}, threshold {item['threshold']}. "
            f"Watcher: {item['who']}. If crossed: {item['action']}")
        lines.append(f"- {item['date']} {item['record']}:{item['line']} {detail}")
    for item in result["problems"]:
        place = f"{item['record']}:{item['line']}" if "line" in item else item["record"]
        lines.append(f"- FIX {place} {item['problem']}")
    if result["no_review_set"]:
        shown = ", ".join(result["no_review_set"][:5])
        more = len(result["no_review_set"]) - 5
        lines.append(f"No review date or tripwire: {shown}" + (f" and {more} more" if more > 0 else ""))
    return "\n".join(lines)


# ---------- outcomes ----------

def outcome_item(number, value):
    parts = [part.strip() for part in value.split("|")]
    if len(parts) != len(OUTCOME_PARTS) or not all(parts):
        return {"line": number, "problem": "Outcome: needs " + " | ".join(OUTCOME_PARTS)}
    when, verdict, sure = read_date(parts[0]), parts[3].lower(), parts[4].lower()
    if when is None or verdict not in VERDICTS or sure not in CONFIDENCE:
        return {"line": number, "problem": "Outcome: use YYYY-MM-DD, then held, partly, or broke, then high, medium, or low"}
    return {"line": number, "date": when.isoformat(), "expected": parts[1], "happened": parts[2], "verdict": verdict,
            "confidence": sure, "off_by_percent": off_by(parts[1], parts[2])}


def off_by(expected, happened):
    """How far the result was from the expected number, when both start with one number and the same unit."""
    pairs = [re.match(r"([\d,]+(?:\.\d+)?)\s*(.*)", text) for text in (expected, happened)]
    if None in pairs or pairs[0].group(2).strip().lower() != pairs[1].group(2).strip().lower():
        return None
    try:
        first, second = (float(pair.group(1).replace(",", "")) for pair in pairs)
    except ValueError:
        return None
    return round((second - first) / first * 100, 1) if first else None


def find_outcomes(path, today):
    found, problems, waiting = [], [], []
    for record in record_paths(path):
        name = record.name if record == path else record.relative_to(path).as_posix()
        try:
            if record.stat().st_size > MAX_RECORD_BYTES:
                raise ValueError("Record is over 1 MB")
            text = record.read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            problems.append({"record": name, "problem": f"Could not read: {exc}"})
            continue
        items, fence = [], None
        for number, line in enumerate(text.splitlines(), start=1):
            fence = next_fence(line, number, fence)
            match = OUTCOME_LINE.match(line) if fence is None else None
            if match:
                items.append(outcome_item(number, match.group(1)))
        reviews = [read_date(value) for _, field, value in record_lines(text)[0] if field == "review by"]
        if not items and any(when and when <= today for when in reviews):
            waiting.append(name)
        for item in items:
            (problems if "problem" in item else found).append({"record": name, **item})
    table = {sure: dict(Counter(item["verdict"] for item in found if item["confidence"] == sure)) for sure in CONFIDENCE}
    return {"outcomes": found, "by_confidence": table, "problems": problems, "no_outcome_yet": waiting}


def outcomes_text(result):
    lines = [f"{len(result['outcomes'])} outcome(s)"]
    for item in result["outcomes"]:
        gap = "" if item["off_by_percent"] is None else f" ({item['off_by_percent']:+g}%)"
        lines.append(f"- {item['date']} {item['record']}: {item['verdict']}. Expected {item['expected']}, "
                     f"happened {item['happened']}{gap}. Confidence was {item['confidence']}")
    for sure, counts in result["by_confidence"].items():
        total = sum(counts.values())
        if total:
            lines.append(f"{sure} confidence: {counts.get('held', 0)} of {total} held"
                         + (". Too few to judge" if total < 10 else ""))
    for item in result["problems"]:
        place = f"{item['record']}:{item['line']}" if "line" in item else item["record"]
        lines.append(f"- FIX {place} {item['problem']}")
    if result["no_outcome_yet"]:
        lines.append(f"Review date has passed and no outcome written: {', '.join(result['no_outcome_yet'])}")
    return "\n".join(lines)


def run_outcomes(args):
    today = date.today() if args.today is None else read_date(args.today)
    if today is None:
        raise ValueError("--today: use YYYY-MM-DD")
    result = find_outcomes(args.path, today)
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else outcomes_text(result))
    return int(bool(result["problems"] or result["no_outcome_yet"]))


# ---------- drafts ----------

def run_draft(args):
    import compare  # only this command needs the sums
    from comparelib.draft import all_numbers, check_draft
    from comparelib.reading import parse_json

    if args.path == args.data == "-":
        raise ValueError("Give the draft or the data as a file. Only one of them can come from stdin")
    text = compare.read_text(args.path)
    if not text.strip():
        raise ValueError("The draft is empty")
    data = known = None
    if args.data:
        data = parse_json(compare.read_text(args.data))
        report, found, _ = compare.solve(data, show_all=True)
        known = all_numbers(data) | all_numbers(found) | all_numbers(report)
        known |= {share * 100 for share in known if 0 < share < 1}
    found = check_draft(text, args.kind, known, data, args.to, args.allow, args.address, args.words)
    print("\n".join(found) if found else "Draft is clean. Now read it once as its reader.")
    return int(bool(found))


def run_due(args):
    today = date.today() if args.today is None else read_date(args.today)
    if today is None:
        raise ValueError("--today: use YYYY-MM-DD")
    if not 0 <= args.within <= 3650:
        raise ValueError("--within: use 0 to 3650 days")
    result = find_due(args.path, today, args.within)
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else due_text(result))
    return int(bool(result["due"] or result["problems"]))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Exit codes: 0 ok, 1 findings, 2 bad input.\n"
               "Examples:\n  check.py draft - --as message --to \"Vendor B\" --data choice.json\n"
               "  check.py due .reasoned-call/decisions --within 14")
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = {
        "brief": "check a decision brief",
        "run": "check one project evaluation event",
        "summary": "summarize a project's evaluation/runs folder",
    }
    for name, help_text in commands.items():
        command = subparsers.add_parser(name, help=help_text)
        command.add_argument("path", type=Path)
        command.add_argument("--project", type=Path, default=Path.cwd())
    due = subparsers.add_parser("due", help="list decision records whose review or tripwire check is due")
    due.add_argument("path", type=Path, help="a record, or a folder of Markdown records")
    due.add_argument("--today", help="use this date instead of today, YYYY-MM-DD")
    due.add_argument("--within", type=int, default=0, metavar="DAYS", help="also list items due in the next DAYS")
    due.add_argument("--json", action="store_true", help="print the result as JSON")
    outcomes = subparsers.add_parser("outcomes", help="compare what was expected with what happened")
    outcomes.add_argument("path", type=Path, help="a record, or a folder of Markdown records")
    outcomes.add_argument("--today", help="use this date instead of today, YYYY-MM-DD")
    outcomes.add_argument("--json", action="store_true", help="print the result as JSON")
    draft = subparsers.add_parser("draft", help="check a reply, file, or message before it is sent")
    draft.add_argument("path", help="the draft as a text file, or - for stdin")
    draft.add_argument("--as", dest="kind", choices=("quick", "reply", "file", "message"), default="reply",
                       help="quick: yes/no answer. reply: chat answer. file: a document. message: to an outside party")
    draft.add_argument("--data", help="the comparison file, to trace every number and find what must stay private")
    draft.add_argument("--to", default="", help="with --as message: the option that receives it")
    draft.add_argument("--allow", action="append", default=[], metavar="WORD", help="a word the user asked to include")
    draft.add_argument("--address", choices=("unknown", "f", "m"), default="unknown",
                       help="Arabic only: how the user speaks about themselves")
    draft.add_argument("--words", type=int, help="another word limit")
    args = parser.parse_args()
    try:
        if args.command == "draft":
            return run_draft(args)
        if args.command == "outcomes":
            return run_outcomes(args)
        if args.command == "due":
            return run_due(args)
        project = args.project.resolve()
        if args.command == "summary":
            result = summarize(args.path, project)
            print(json.dumps(result, indent=2, sort_keys=True))
            return int(bool(result["invalid_files"]))
        data = load_object(args.path)
        if args.command == "brief":
            errors = check_brief(data, project)
        else:
            errors = check_run(data, args.path.stem, project)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Could not read input: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Local structure check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
