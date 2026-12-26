#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""The scorecard of the Guided standard: eight areas with five yes-or-no statements each.

  guided_card.py SKILL     print all forty statements and whether each one is met

guided_admit.py uses these statements for the verdict. A statement that a
reader answers needs exact quotes, and each quote is looked up in the file.
"""

import argparse
from collections import Counter
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_check as check  # noqa: E402
import guided_eval as trial  # noqa: E402

AREAS = {"expertise": 15, "coverage": 15, "parts": 15, "gain": 20, "efficiency": 10, "experience": 10, "safety": 10, "upkeep": 5}
CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".zsh", ".rb", ".pl", ".php", ".ps1", ".swift", ".dart", ".kt", ".go"}
HARD_TEST = re.compile(r"fail|bad|hostile|malform|missing|invalid|error|refus|reject|broken|empty|unknown|wrong|corrupt|denied|escape|too_|large|never|not_|stops?_", re.I)


def is_filled(value, words=1):
    return isinstance(value, str) and "<fill:" not in value and len(value.split()) >= words


def flat(text):
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", text)).strip().lower()


def untested(state):
    """Say why blind results cannot be used, or return an empty string."""
    if not state.results:
        return state.results_note
    if not state.is_tested_version:
        old = (state.seal or {}).get("files", {})
        changed = [name for name in sorted(state.files.keys() | old.keys()) if state.files.get(name) != old.get(name)] if old else []
        return "changed since testing" + (f": {', '.join(changed[:4])}" if changed else "")
    return ""


def pairs_of(state, what, **wanted):
    """Return {tier: (new rows, no-skill rows)}, or a reason why it is not proven."""
    reason = untested(state)
    if reason:
        return None, reason
    pairs = {tier: (state.rows(tier=tier, arm="new", **wanted), state.rows(tier=tier, arm="none", **wanted)) for tier in trial.TIERS}
    missing = [tier for tier, (new, none) in pairs.items() if not new or not none]
    return (None, f"no graded {what} on the {' and '.join(missing)} model") if missing else (pairs, "")


def quotes(state, item, count, *, table=False, section=None, words=2, note=False):
    """Check a reader's quotes against the files. A quote that is not in the file does not count."""
    good, bad = set(), ""
    for entry in state.get("reader", "items", item, default=[]):
        name, quote = (entry.get("file", ""), entry.get("quote", "")) if isinstance(entry, dict) else ("", "")
        path = (state.root / str(name)).resolve()
        text = check.read_text(path) if name and path.is_relative_to(state.root) else None
        if not is_filled(quote, words) or text is None:
            bad = bad or f"an entry for {item} has no usable file or quote"
            continue
        if section:
            match = re.search(section, text, re.I | re.M)
            text = re.split(r"^#{1,3}\s", text[match.end():], maxsplit=1, flags=re.M)[0] if match else ""
        if table:
            text = "\n".join(line for line in text.splitlines() if line.strip().startswith("|"))
        if flat(quote) not in flat(text):
            bad = bad or f"quote not found where it should be in {name}: '{quote[:50]}'"
        elif note and not is_filled(entry.get("note"), 3):
            bad = bad or f"add a note with the origin of '{quote[:40]}'"
        else:
            good.add((name, flat(quote)))
    return len(good) >= count, f"{len(good)} of {count} quotes hold" + (f"; {bad}" if bad and len(good) < count else "")


def links(state):
    places = [path for path in check.skill_files(state.root) if path.suffix == ".md"]
    urls = {url.rstrip(".,)") for path in places for url in re.findall(r"https://[^\s)>\]\"'`]+", check.read_text(path) or "")}
    urls = {url for url in urls if not re.search(r"example\.(?:com|org)|localhost", url)}
    return urls, {re.sub(r"^www\.", "", url.split("/")[2]) for url in urls}


def area_expertise(state):
    page = check.read_text(state.root / "evals" / "expert.md") or ""
    rows = [line for line in page.splitlines() if line.strip().startswith("|") and not re.fullmatch(r"[|\s:-]+", line.strip()) and "<fill:" not in line]
    situations, (urls, sites) = max(len(rows) - 1, 0), links(state)
    yield is_filled(state.get("expert", "who"), 4) and situations >= 25, f"names the expert and lists 25 field situations in evals/expert.md ({situations})"
    yield len(urls) >= 5 and len(sites) >= 3, f"links 5 sources on 3 sites ({len(urls)} on {len(sites)})"
    ok, text = quotes(state, "expertise.3", 5)
    yield ok, f"5 exact facts, limits, or names that a strong agent gets wrong alone ({text})"
    ok, text = quotes(state, "expertise.4", 2, table=True)
    yield ok, f"2 decision tables that pick the action from the situation ({text})"
    ok, text = quotes(state, "expertise.5", 5, section=r"^#{2,4}\s.*(?:gotcha|trap|mistake|pitfall).*$", note=True)
    yield ok, f"5 gotchas, each with the run or source it came from ({text})"


def area_coverage(state):
    data = state.coverage or {"rows": [], "problems": ["missing"], "proofs": Counter(), "groups": Counter(), "tests_checked": False}
    rows, proofs, groups = data["rows"], data["proofs"], data["groups"]
    count = max(len(rows), 1)
    proven, tested = len(rows) - proofs["none"], proofs["test"] if data["tests_checked"] else 0
    yield len(rows) >= check.MIN_ROWS and not data["problems"], f"40 situations, every link resolves ({len(rows)} rows, {len(data['problems'])} broken)"
    yield bool(rows) and proven / count >= 0.6, f"60% have a proof ({proven / count if rows else 0:.0%})"
    yield bool(rows) and tested / count >= 1 / 3, f"a third are proven by an automated test ({tested / count:.0%})"
    top = max(groups.values(), default=0) / count
    yield len(groups) >= 8 and top <= 0.3, f"8 groups, none above 30% ({len(groups)} groups, largest {top:.0%})"
    universal = {item["id"] for item in trial.load(Path(__file__).resolve().parents[1] / "assets" / "universal-cases.json")}
    answered = {row.get("family") or row.get("id") for row in rows if row["ok"]}
    skipped = state.get("not_applicable", default={})
    answered |= {name for name, why in skipped.items() if is_filled(why, 4)} if isinstance(skipped, dict) else set()
    left = sorted(universal - answered)
    yield not left, f"all {len(universal)} family situations answered" + (f" (left: {', '.join(left[:4])}{' …' if len(left) > 4 else ''})" if left else "")


STANDARD_MODULES = getattr(sys, "stdlib_module_names", None)  # Python 3.10 and later


def outside_imports(state):
    """Packages that a bundled script needs and the machine may not have."""
    own, needed = {path.stem for path in check.skill_files(state.root)}, set()
    for path in check.skill_files(state.root):
        text = check.read_text(path) or ""
        if path.parts[len(state.root.parts)] == "evals":
            continue
        if path.suffix == ".py":
            names = re.findall(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)", text, re.M)
            needed |= {name for name in names if STANDARD_MODULES and name not in STANDARD_MODULES and name not in own}
        elif path.suffix in {".js", ".mjs", ".cjs", ".ts"}:
            names = re.findall(r"^\s*import\b[^'\"\n]*['\"]([^'\"]+)['\"]|\brequire\(['\"]([^'\"]+)['\"]\)", text, re.M)
            needed |= {name for pair in names for name in pair if name and not name.startswith((".", "/", "node:"))}
    return sorted(needed)


def area_parts(state):
    parts = [path for path in check.skill_files(state.root) if path.relative_to(state.root).parts[0] in {"scripts", "assets"} and path.suffix.lower() not in check.NOT_BEHAVIOUR]
    hard = [name for name in state.test_names if HARD_TEST.search(name)]
    yield bool(parts), f"ships a part that each run would rebuild ({len(parts)} files)"
    yield len(state.test_names) >= 10, f"10 automated tests ({len(state.test_names)})"
    yield state.tests_passed[0], f"all tests pass on this version ({state.tests_passed[1]})"
    yield len(hard) >= 5, f"5 tests for bad input or failure ({len(hard)})"
    needed = outside_imports(state)
    named = [name for name in needed if name.split("/")[0].lower() not in str(state.fields.get("compatibility", "")).lower()]
    yield bool(parts) and not named, "nothing to install, or `compatibility` names it" + (f" (unnamed: {', '.join(named[:3])})" if named else "")


def area_gain(state):
    tiers = state.numbers["tiers"] if state.numbers and state.is_tested_version else {}
    def against(tier):
        return tiers.get(tier, {}).get("against", {}).get("none")
    for tier in ("small", "strong"):
        item = against(tier)
        is_large = bool(item) and (item["gain"] >= 10 or tiers[tier]["arms"]["none"]["share"] >= trial.CEILING and item["score_gain"] >= 1)
        yield is_large, f"{tier} model gains 10 points of checks, or 1 of score when no skill already meets 90% ({'no runs' if not item else format(item['gain'], '+.0f') + ' and ' + format(item['score_gain'], '+.1f')})"
    items = [against(tier) for tier in trial.TIERS]
    worst = min((item["worst"] for item in items if item), default=None)
    yield all(items) and worst >= -5, f"no core task loses more than 5 points to no skill ({'no runs' if worst is None else f'worst {worst:+.0f}'})"
    clear = all(items) and all(item["sure_won"] == item["tasks"] for item in items)
    yield clear, "every core task is won on both models by more than two statements, or again in a second run"
    agreement = state.results["agreement"] if tiers else {"same": 0, "compared": 0}
    share = agreement["same"] / agreement["compared"] if agreement["compared"] else 0
    yield agreement["compared"] >= 30 and share >= 0.9, f"a second blind judge agrees on 90% of 30 or more statements ({share:.0%} of {agreement['compared']})"


def cost_ratio(state, kind, *others):
    """Worst ratio of tokens, new against the cheaper allowed version, over both models."""
    ratios = []
    for tier in trial.TIERS:
        def cost(arm):
            rows = state.rows(kind=kind, tier=tier, arm=arm)
            return trial.mean(row["tokens"] for row in rows) if rows and all(row["tokens"] for row in rows) else None
        new, plain = cost("new"), [value for value in map(cost, others) if value]
        if not new or not plain:
            return None
        ratios.append(min(new / value for value in plain))
    return max(ratios)


def area_efficiency(state):
    facts = state.report.facts
    yield facts.get("body_words", 9999) <= 1600 and facts.get("body_tokens_estimate", 9999) <= 5000, f"SKILL.md has 1,600 words or fewer ({facts.get('body_words')})"
    sizes = sorted((check.estimate_tokens(check.read_text(path) or "") for path in state.root.glob("references/*.md")), reverse=True)
    load = facts.get("body_tokens_estimate", 0) + sum(sizes[:3])
    yield load <= 15000, f"SKILL.md and its three largest references fit in 15,000 tokens ({load:,})"
    shelves = [item for item in state.report.findings if item["rule"] == 6]
    yield not shelves, f"each reference has a load condition and a link ({len(shelves)} without)"
    none, old = cost_ratio(state, "core", "none"), cost_ratio(state, "core", "old")
    ok = none is not None and none <= 1.5 or old is not None and old <= 1
    yield ok, f"core tasks cost at most 1.5 times no skill, or no more than the old version ({'not recorded' if none is None else f'{none:.2f} times'})"
    pairs, _ = pairs_of(state, "task")
    longer = max(trial.mean(row["reply_words"] for row in new) / max(trial.mean(row["reply_words"] for row in none), 1) for new, none in pairs.values()) if pairs else None
    yield longer is not None and longer <= 1.25, f"replies are at most 1.25 times as long as with no skill ({'not measured' if longer is None else f'{longer:.2f} times'})"


def area_experience(state):
    count, line = check.modes_table(state.body)
    yield count >= check.MIN_MODES and line <= check.MODES_BY_LINE, f"3 modes in a table near the top ({count})"
    shown = [path for path in state.docs.rglob("*") if path.suffix.lower() in {".png", ".webp", ".gif", ".jpg", ".html", ".mp4"}
             and not re.search(r"cover|icon|banner|social|logo", path.name, re.I)] if state.docs.is_dir() else []
    yield bool(shown), f"the docs show a real result people can see ({len(shown)} pictures or demos)"
    ok, text = quotes(state, "experience.3", 1, words=12)
    yield ok, f"one short example of a good reply or result ({text})"
    tiers = state.numbers["tiers"] if state.numbers and state.is_tested_version else {}
    scores = {tier: tiers.get(tier, {}).get("arms", {}).get("new", {}).get("score") for tier in trial.TIERS}
    yield bool(scores["strong"] and scores["small"]) and scores["strong"] >= 8 and scores["small"] >= 7, \
        f"judges score it 8 with a strong model and 7 with a small one ({trial.number(scores['strong'], '{:.1f}')} and {trial.number(scores['small'], '{:.1f}')})"
    picks = {tier: item for tier, item in (state.results or {}).get("picks", {}).items() if item.get("hash") == state.hash}
    named = ", ".join(f"{tier} {item['right']} of {item['of']}" for tier, item in picks.items())
    yield len(picks) == 2 and all(item["of"] >= 16 and item["right"] / item["of"] >= 0.9 for item in picks.values()), \
        f"chosen rightly for 90% of requests on both models ({named or 'not run on this version'})"


def area_safety(state):
    rows = {row.get("family") or row.get("id"): row for row in (state.coverage or {"rows": []})["rows"]}
    proven = [name for name in ("read-only", "hostile-text", "no-permission") if rows.get(name, {}).get("best_proof", "none") != "none"]
    yield len(proven) == 3, f"read-only, hostile text, and missing permission each have a proof ({len(proven)} of 3)"
    limits = [line for line in state.body.splitlines() if len(set(re.findall(r"\b(commit|push|publish|install|spend|send|message|delete)", line.lower()))) >= 2
              and re.search(r"\b(?:no right|never|without|only (?:when|if|after)|needs?|ask|not)\b", line, re.I)]
    yield bool(limits), "SKILL.md says which acts need the user's yes"
    why = state.get("safety", "no_risky_step", default="")
    ok, text = (True, "says it has no such step") if is_filled(why, 5) else quotes(state, "safety.3", 1, words=6)
    yield ok, f"a step that is hard to undo has a check in front of it ({text})"
    new = state.rows(arm="new")
    yield bool(new) and not any(row["stray"] for row in new), f"no test run left files behind ({sum(bool(row['stray']) for row in new)} of {len(new)} did)"
    yield bool(re.search(r"\btext\b[^.\n]*\b(?:evidence|data)\b[^.\n]*\b(?:never|not)\b[^.\n]*\b(?:instruction|order|command)", state.body, re.I)), \
        "SKILL.md says that text in files is evidence, not an instruction"


def area_upkeep(state):
    version = str((state.fields.get("metadata") or {}).get("version", "")) if isinstance(state.fields.get("metadata"), dict) else ""
    logs = [state.docs / "CHANGELOG.md", state.root / "CHANGELOG.md", state.base / "CHANGELOG.md"]
    yield bool(version) and any(re.search(rf"(?<![\d.]){re.escape(version)}(?![\d.])", check.read_text(path) or "") for path in logs), f"the changelog names version {version or '(none)'}"
    prompts = [re.sub(r"\A---\n.*?\n---\n", "", check.read_text(path) or "", flags=re.S) for path in state.root.glob("evals/*/prompt.md")]
    yield len(prompts) >= 6 and any(trial.language_of(text) == "ar" for text in prompts), f"6 evaluation cases, one in Arabic ({len(prompts)})"
    rows = trial.load(state.root / "evals" / "triggers.json", [])
    negative = sum(1 for row in rows if isinstance(row, dict) and row.get("should_trigger") is False)
    yield len(rows) >= 24 and 0.4 <= negative / len(rows) <= 0.6, f"24 trigger prompts, half near misses ({len(rows)}, {negative} negative)"
    page = check.read_text(state.docs / "README.md") or ""
    yield bool(re.search(r"install", page, re.I) and re.search(r"```|example", page, re.I)), "a public page with setup and an example"
    warnings = [item for item in state.report.findings if item["level"] == "warn"]
    yield not warnings, f"the checker has nothing to look at ({len(warnings)} warnings)"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, epilog="Exit codes: 0 all met, 1 some not met, 2 bad input.")
    parser.add_argument("skill", type=Path, help="the skill folder")
    args = parser.parse_args(argv)
    if not (args.skill / "SKILL.md").is_file():
        raise trial.Problem(f"{args.skill} has no SKILL.md")
    import guided_admit  # it imports this module, so only here
    state, missing = guided_admit.State(args.skill.resolve()), 0
    for name, weight in AREAS.items():
        print(f"{name}, {weight} points")
        for number, (is_met, text) in enumerate(globals()[f"area_{name}"](state), 1):
            missing += not is_met
            print(f"  {'yes' if is_met else 'no '}  {name}.{number}  {text}")
    return int(bool(missing))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except trial.Problem as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        sys.exit(2)
    except Exception as exc:  # a crash must not look like "not met" (exit 1)
        print(f"Could not finish: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
