#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Read a case before you decide it, and look over the result once you have written it.

  start   read the files, print the facts already worked out and the questions of this case
  check   compare your page, reply, and messages with that sheet, and name what is missing

You write the page yourself. These two only ask and review. Kinds: choose, rank,
continue, test, plain. Writes only inside the --out folder. Uses no network.
"""

import argparse
from datetime import date
from fractions import Fraction
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True  # leave the installed skill folder unchanged
sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works with python3 -I

from comparelib import facts, questions, rank  # noqa: E402
from comparelib.closing import close  # noqa: E402
from comparelib.harvest import DAYS, gather, harvest  # noqa: E402
from comparelib.language import is_code, looks_like_a_name  # noqa: E402
from comparelib.reading import InputError, one_line, parse_json, show  # noqa: E402

KINDS = ("choose", "rank", "continue", "test", "plain")
SHEET, CASE, ANSWERS, RANK = "sheet.md", "case.json", "answers.md", "rank.json"
LAST_FULL_ROUND = 3
COMPARE = Path(__file__).resolve().parent / "compare.py"


def read_text(path, name):
    if not path or not path.is_file():
        raise InputError(f"{name}: '{path}' was not found")
    return path.read_text(encoding="utf-8-sig")


# ---------- start ----------

def search_text(found, folder):
    """The ranking file, its command, and what it finds as it stands."""
    data, notes = facts.rank_file(found)
    if not data:
        return [], False
    (folder / RANK).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = ["BEST SET UNDER THE LIMITS. The search is filled from the table. Check these first:"]
    lines += [f"- {note}" for note in notes] + ["- add \"shared\" when two items can use one thing: "
                                               "{\"items\": [\"X\", \"Y\"], \"saves\": {\"" + next(iter(data["capacity"])) + "\": 5}}"]
    lines.append(f"  Command: python3 {COMPARE} {folder / RANK}")
    try:
        result = rank.solve(parse_json(json.dumps(data)))
        lines += ["  As the file stands now, it finds:"] + [f"  - {fact}" for fact in result["facts"]]
    except InputError as exc:
        lines.append(f"  It cannot run yet: {one_line(str(exc))}")
    return lines, True


def start(args):
    today = date.fromisoformat(args.today) if args.today else date.today()
    files, missed = gather(args.files)
    found = harvest(files, today)
    args.out.mkdir(parents=True, exist_ok=True)
    folder = args.out.resolve()
    deadlines, signers, rate = facts.find_deadlines(found), facts.find_signers(found), facts.rate_of(found)
    search, has_rank = search_text(found, folder) if args.kind in ("rank", "plain") else ([], False)
    asked = questions.build(args.kind, found, deadlines, signers, has_rank)
    lines = [f"READING SHEET. Today is {facts.words_for(today)}", "", "PART A. ALREADY WORKED OUT. Trust these, and correct them only against the file", "",
             "DATES", *facts.dates_text(found, deadlines)]
    money = facts.money_text(found)
    lines += ["", "MONEY IN SENTENCES", *money] if money else []
    if signers:
        lines += ["", "WHO MAY SIGN"] + [f"- {name}: " + (f"up to {facts.both_ways(spot, rate)}" if spot else "above that, or everything") + f" ({line})"
                                         for name, spot, line in signers]
    lines += ["", *search] if search else []
    lines += ["", *facts.sentences_text(found, {row["line"] for row in deadlines})]
    if missed:
        lines += ["", f"NOT READ. Open them yourself: {', '.join(missed[:20])}"]
    lines += ["", f"PART B. {len(asked)} QUESTIONS OF THIS CASE", *questions.text_of(asked), "",
              f"NOW: 1. Open the files once. 2. Write {folder / ANSWERS}: one numbered line for each question, in your own words, in the language of the page. "
              "\"does not matter: why\" is an answer.",
              f"   A sum: python3 {COMPARE} --sum \"(9600 + 850) / 0.11\"",
              "3. Write the page, the reply, and each message yourself, for the person who reads them.",
              f"4. python3 {Path(__file__).resolve()} check {folder} --page <page> --reply <reply file> --message <message file>"]
    text = "\n".join(lines)
    (folder / SHEET).write_text(text + "\n", encoding="utf-8")
    store = {"lang": args.lang, "today": today.isoformat(), "files": [str(Path(p).resolve()) for p in args.files], "kind": args.kind, "questions": asked, "rounds": 0}
    (folder / CASE).write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
    print(text)
    return 0


# ---------- check ----------

def private(found, signers):
    """What no message to the other side should show: the budget and what somebody may sign."""
    budget = facts.budget_of(found)
    needed = [{"up_to": spot["value"], "who": name} for name, spot, _ in signers if spot]
    return {"measures": {"budget": {"max": budget["value"]}} if budget else {}, "approval": {"needed": needed}}


def best_set(folder):
    """What the search finds with the file as the model left it, or None."""
    path = folder / RANK
    if not path.is_file():
        return None
    try:
        data = parse_json(path.read_text(encoding="utf-8-sig"))
        result = rank.solve(data)["json"]
        return {"names": result["chosen"], "total": result["total_value"], "unit": data["value"]["unit"]} if result.get("chosen") else None
    except (InputError, KeyError, TypeError, OSError):
        return None


def check(args):
    folder = args.folder
    raw = read_text(folder / CASE, "the case folder")
    try:
        store = json.loads(raw)
        today = date.fromisoformat(store["today"])
    except (json.JSONDecodeError, KeyError, ValueError) as exc:
        raise InputError("the case folder has no usable sheet. Run decide.py start first") from exc
    files, _ = gather(store["files"])
    found = harvest(files, today)
    signers = facts.find_signers(found)
    reply = read_text(args.reply, "--reply")
    page = read_text(args.page, "--page") if args.page else reply  # a decision that stays in the chat
    notes = [(path.name, read_text(path, "--message")) for path in args.message]
    answers = folder / ANSWERS
    sheet = {**store, "today": today, "deadlines": facts.find_deadlines(found), "best": best_set(folder), "secret": private(found, signers),
             "names": [name for name, _, _ in signers if looks_like_a_name(name)], "codes": [row["title"] for row in found["rows"] if is_code(row["title"])]}
    lines = close(sheet, found, answers.read_text(encoding="utf-8-sig") if answers.is_file() else "", page, reply, notes)
    rounds = store.get("rounds", 0) + 1
    (folder / CASE).write_text(json.dumps({**store, "rounds": rounds}, ensure_ascii=False, indent=1), encoding="utf-8")
    grave = [line for line in lines if line[0] == 1]
    if not lines or rounds > LAST_FULL_ROUND or rounds == LAST_FULL_ROUND and not grave:
        print("DONE. Send the reply." if not lines else "DONE, with open points. Fix what is true, tell the user about the rest, and send the reply:")
        print("\n".join(f"- {line}" for _, line in lines), end="\n" if lines else "")
        return 0
    print(f"ROUND {rounds} of {LAST_FULL_ROUND}. Missing, the most harmful first. Add what is true, in your own words")
    print("\n".join(f"{n}. {line}" for n, (_, line) in enumerate(lines, start=1)))
    return 1


def build_parser():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example:\n  decide.py start continue --lang ar --files ./case --out /path/to/temp/case\n"
               "  decide.py check /path/to/temp/case --page plan.md --reply reply.md --message notice.txt\n\n"
               "Exit codes: 0 done, 1 something is missing, 2 bad input.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("start", help="read the files and print the sheet")
    one.add_argument("kind", choices=KINDS)
    one.add_argument("--lang", choices=("en", "ar"), required=True, help="the language of the user's latest message, whatever the files use")
    one.add_argument("--files", nargs="+", required=True, help="the files or folders of this case")
    one.add_argument("--out", type=Path, required=True, help="a temporary folder, outside the project")
    one.add_argument("--today", help="YYYY-MM-DD, when the case has its own date")
    two = commands.add_parser("check", help="compare what you wrote with the sheet")
    two.add_argument("folder", type=Path)
    two.add_argument("--page", type=Path, help="leave it out when the answer stays in the chat")
    two.add_argument("--reply", type=Path, required=True, help="the chat reply, saved as a file")
    two.add_argument("--message", type=Path, action="append", default=[], help="each message file")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return {"start": start, "check": check}[args.command](args)
    except (OSError, ValueError) as exc:
        print(f"Cannot {args.command}: {one_line(str(exc))}", file=sys.stderr)
        return 2
    except Exception as exc:  # a crash must not look like a finding
        print(f"Cannot {args.command}: unexpected {type(exc).__name__}: {one_line(str(exc))}", file=sys.stderr)
        return 2


__all__ = ["main", "DAYS", "show"]

if __name__ == "__main__":
    sys.exit(main())
