#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Do the sums behind a decision and print facts that are ready for the answer.

Reads one JSON file (or - for stdin), writes nothing, uses no network. "kind" in
the file picks the sum. Without it, the file is a comparison.

  compare   options on one goal under hard requirements: margin, flips, mixes,
            sizes, scenarios, smallest worst case, whose approval the pick needs
  sum       side sums with units and limits
  rank      what fits a limited capacity, with must-dos and dependencies
  stages    continue, change, or stop, counted from today
  test      act now or test first, and what a test is worth
  forecast  an estimate corrected by similar past cases
  rate      what a count of hits in tries can prove

It has no hidden weights and no interest or discounting.
"""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True  # leave the installed skill folder unchanged
sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works with python3 -I

from comparelib import forecast, rank, rates, report, stages, sums, trial  # noqa: E402
from comparelib.reading import InputError, build_model, exact_number, one_line, parse_json  # noqa: E402

MAX_BYTES = 1_000_000
EXAMPLES = Path(__file__).resolve().parent.parent / "assets" / "examples"
SIMPLE_KINDS = {"sum": sums, "rank": rank, "stages": stages, "test": trial, "forecast": forecast, "rate": rates}
KINDS = ("compare", *SIMPLE_KINDS)
SHOWN_EXAMPLES = ("compare", "mix", *SIMPLE_KINDS)


def as_plain(value):
    """Turn exact numbers into JSON numbers, at any depth."""
    if isinstance(value, Fraction):
        return value.numerator if value.denominator == 1 else float(value)
    if isinstance(value, dict):
        return {("Mix" if key is None else str(key)): as_plain(item) for key, item in value.items()}
    return [as_plain(item) for item in value] if isinstance(value, (list, tuple, set, frozenset)) else value


def simple_text(result):
    reasons = result["open"]
    lines = [f"Decision: {result['title']}",
             "Settled: yes" if not reasons else "Settled: no, because " + "; ".join(reasons),
             "", report.ANSWER_HEAD]
    number = 0
    for fact in result["facts"]:
        number += not fact.startswith("  ")
        lines.append(fact if fact.startswith("  ") else f"{number}. {fact}")
    if result["details"]:
        lines += ["", "DETAILS. Do not paste", *result["details"]]
    return "\n".join(lines + [f"Note: {note}" for note in result["notes"]])


def solve(data, show_all=False):
    """Return (text, JSON data, whether it is settled) for a file of any kind."""
    kind = data.get("kind", "compare")
    if kind not in KINDS:
        raise InputError(f"kind: use one of {', '.join(KINDS)}")
    if kind == "compare":
        model = build_model(data)
        result = report.study(model)
        return report.render(model, result, show_all), report.as_json(model, result), not result["open"]
    result = SIMPLE_KINDS[kind].solve(data)
    found = {"decision": result["title"], "kind": kind, "settled": not result["open"],
             "why_not_settled": result["open"], "facts": result["facts"], **as_plain(result["json"])}
    return simple_text(result), found, not result["open"]


def read_text(path):
    if path == "-":
        text = sys.stdin.read(MAX_BYTES + 1)
    else:
        with Path(path).open(encoding="utf-8-sig") as source:
            text = source.read(MAX_BYTES + 1)
    if len(text) > MAX_BYTES:
        raise InputError("The file is over 1 MB. Keep only what decides the choice")
    return text


def read_limit(text, name):
    if text is None:
        return None
    try:
        return exact_number(text.replace(",", ""))
    except (ValueError, ZeroDivisionError) as exc:
        raise InputError(f"--{name}: use a plain number") from exc


def build_parser():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  compare.py --example rank > choice.json\n  compare.py choice.json\n"
               "  compare.py --example stages | compare.py -\n"
               "  compare.py --sum \"100 * 12 * 3 + 900\" --max 4000\n\n"
               "Exit codes: 0 settled, 1 not settled (the report says why), 2 bad input.")
    parser.add_argument("path", nargs="?", help="JSON file, or - to read stdin without creating a file")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--all", action="store_true", help="list every flip instead of the nearest ones")
    parser.add_argument("--example", nargs="?", const="compare", choices=SHOWN_EXAMPLES, metavar="KIND",
                        help=f"print a complete input file and exit: {', '.join(SHOWN_EXAMPLES)}")
    parser.add_argument("--sum", metavar="EXPRESSION", help="work out one expression of plain numbers and exit")
    parser.add_argument("--max", help="with --sum: the most it may be")
    parser.add_argument("--min", help="with --sum: the least it may be")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.path is None and args.sum is None and args.example is None:
        parser.error("give a JSON file, - for stdin, --sum, or --example")
    try:
        if args.example:
            print((EXAMPLES / f"{args.example}.json").read_text(encoding="utf-8").rstrip())
            return 0
        if args.sum is not None:
            print(sums.quick_sum(args.sum, read_limit(args.min, "min"), read_limit(args.max, "max")))
            return 0
        text, found, settled = solve(parse_json(read_text(args.path)), args.all)
        output = json.dumps(found, indent=2, ensure_ascii=False) if args.json else text
    except (OSError, ValueError) as exc:
        print(f"Cannot compare: {one_line(str(exc))}", file=sys.stderr)
        return 2
    except Exception as exc:  # a crash must not exit 1, which means "not settled"
        print(f"Cannot compare: unexpected {type(exc).__name__}: {one_line(str(exc))}", file=sys.stderr)
        return 2
    print(output)
    return int(not settled)


if __name__ == "__main__":
    sys.exit(main())
