#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Print the edge cases for the kinds of change at hand, and nothing else.

The cases live in references/cases-*.md. With no kind it lists what there is.
"""

import argparse
from collections import OrderedDict
import difflib
from pathlib import Path
import re
import sys

FOLDER = Path(__file__).resolve().parent.parent / "references"
HEAD = re.compile(r"^## ([a-z]+): (.+)$")
OTHER_NAMES = {
    "status": "state type enum value cancel workflow stage", "money": "amount price quantity currency stock total cost payment tax", "datetime": "date time timezone zone deadline calendar due",
    "delete": "remove archive undo restore trash", "import": "csv-import excel-import migrate-in", "export": "csv xlsx excel pdf print download", "report": "dashboard metric rate kpi chart count statistics",
    "list": "table page pages pagination queue inbox grid", "search": "filter filters find sort", "form": "edit create input wizard save", "upload": "file files attachment image photo", "bulk": "batch mass select-all",
    "settings": "setting preference preferences config option", "language": "i18n l10n translation arabic rtl locale", "realtime": "live socket websocket polling", "offline": "sync local-first pwa",
    "role": "roles permission permissions access policy", "approval": "approve review handoff sign-off", "tenant": "multi-tenant organization workspace company branch", "notify": "notification notifications email sms push reminder",
    "schedule": "cron job jobs worker queue-job background", "external": "api integration service gateway third-party", "webhook": "event events callback", "ai": "llm model chatbot generate prompt",
}


def load():
    kinds = OrderedDict()
    for path in sorted(FOLDER.glob("cases-*.md")):
        current = None
        for line in path.read_text("utf-8").split("\n"):
            m = HEAD.match(line)
            if m:
                current = kinds.setdefault(m.group(1), {"title": m.group(2), "file": path.name, "lines": []})
            elif line.startswith("## "):
                current = None
            elif current is not None:
                current["lines"].append(line)
    return kinds


def pick(word, kinds):
    low = word.lower().strip(",")
    if low in kinds:
        return low
    for kind, names in OTHER_NAMES.items():
        if kind in kinds and (low in names.split() or low.rstrip("s") in [kind, *names.split()]):
            return kind
    near = difflib.get_close_matches(low, list(kinds) + [n for names in OTHER_NAMES.values() for n in names.split()], 3)
    raise SystemExit(f"cases: no kind {word!r}." + (f" Close: {', '.join(near)}." if near else "") + " Run without a kind to list them.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="example: python3 scripts/cases.py status approval list\nexit codes: 0 printed, 2 unknown kind")
    parser.add_argument("kinds", nargs="*", help="up to 5 kinds, such as status, list, export")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    kinds = load()
    if not args.kinds:
        for name, kind in kinds.items():
            rows = sum(1 for line in kind["lines"] if line.startswith("| ")) - 2
            print(f"{name:9} {kind['title']} ({rows} cases, {kind['file']})")
        return 0
    try:
        chosen = list(OrderedDict.fromkeys(pick(w, kinds) for w in args.kinds))
    except SystemExit as error:
        print(error, file=sys.stderr)
        return 2
    if len(chosen) > 5:
        print("cases: name up to 5 kinds, the ones that can hurt most", file=sys.stderr)
        return 2
    for name in chosen:
        print(f"## {name}: {kinds[name]['title']}")
        print("\n".join(line for line in kinds[name]["lines"] if line.strip()))
        print()
    print("Skip a case that cannot happen here. For each other one: handle it, or name it in the reply as open or not run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
