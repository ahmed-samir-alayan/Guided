#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: LicenseRef-Reason-Call-Attribution-1.0
"""Check Guided Decisions artifacts and summarize observed project usage."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import statistics
import sys
from urllib.parse import urlsplit


METRICS = ("followups", "avoidable_followups", "elapsed_ms", "tokens")
OPTIONAL_METRICS = ("sources_reused", "sources_rechecked", "first_usable_ms")
CHECK_DEPTHS = {"quick", "focused", "deep"}
APPROVAL = {"not_requested", "pending", "approved"}
RUN_STATUS = {"open", "answered", "blocked", "verified"}
MEMORY = {"off", "miss", "hit", "refreshed", "unavailable"}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")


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
        except (OSError, ValueError) as exc:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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
    args = parser.parse_args()
    try:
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
    except (OSError, ValueError) as exc:
        print(f"Could not read input: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Local structure check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
