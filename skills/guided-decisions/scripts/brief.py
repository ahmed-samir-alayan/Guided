#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Make a one-page decision brief to show or print, from the same file as compare.py.

Add a "brief" object with the words, and "labels" for names a reader should see.
The page is one self-contained HTML file: English or Arabic, light and dark, one
A4 sheet in print. Numbers in the words are checked against the sums. Uses no network.
"""

import argparse
from html import escape
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True  # leave the installed skill folder unchanged
sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works with python3 -I

import compare  # noqa: E402
from comparelib import chart as charts  # noqa: E402
from comparelib import report  # noqa: E402
from comparelib.draft import all_numbers, check_draft  # noqa: E402
from comparelib.finding import measure_value, option_state, requirement_state  # noqa: E402
from comparelib.mixing import mix_score  # noqa: E402
from comparelib.reading import (LIMIT, InputError, UndefinedValue, build_model, key_name, one_line, parse_json,  # noqa: E402
                                reject_unknown, show, unit_text)

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MARK = '<meta name="generator" content="Guided Decisions brief">'
SIZES = {"title": 80, "for": 40, "by": 40, "date": 30, "call": 140, "confidence": 130, "cost": 160, "first": 150}
LISTS = {"why": (3, 110), "changes": (3, 110)}
DENSE = 850  # characters on the page, from here the type gets smaller
POINTS = 80
EXAMPLES = {"en": "brief.json", "ar": "brief-ar.json"}


# ---------- reading the words ----------

def read_words(data):
    raw = data.get("brief")
    if not isinstance(raw, dict):
        raise InputError('Add a "brief" object with the words. Run brief.py --example to see one')
    reject_unknown(raw, set(SIZES) | set(LISTS) | {"lang", "approvals"}, "brief")
    lang = raw.get("lang", "en")
    if lang not in EXAMPLES:
        raise InputError("brief.lang: en or ar")
    found = {"lang": lang}
    for field, top in SIZES.items():
        value = raw.get(field) or ""
        if not isinstance(value, str) or len(one_line(value)) > top:
            raise InputError(f"brief.{field}: text of at most {top} characters, so that one page is enough")
        found[field] = one_line(value)
    for field, (count, top) in LISTS.items():
        value = raw.get(field) or []
        if not isinstance(value, list) or len(value) > count or not all(
                isinstance(v, str) and 0 < len(one_line(v)) <= top for v in value):
            raise InputError(f"brief.{field}: 1 to {count} sentences of at most {top} characters")
        found[field] = [one_line(v) for v in value]
    for field in ("call", "why", "first"):
        if not found[field]:
            raise InputError(f"brief.{field}: missing. A brief needs the call, the reasons, and the first step")
    found["approvals"] = read_approvals(raw.get("approvals") or [])
    return found


def read_approvals(raw):
    if not isinstance(raw, list) or len(raw) > 3:
        raise InputError("brief.approvals: a list of at most 3")
    rows = []
    for item in raw:
        if not isinstance(item, dict) or item.get("status") not in ("open", "given"):
            raise InputError('brief.approvals: each needs who, what, and status open or given')
        reject_unknown(item, {"who", "what", "status"}, "brief.approvals")
        texts = [item.get("who"), item.get("what") or ""]
        if not all(isinstance(t, str) and len(t) <= 50 for t in texts) or not texts[0].strip():
            raise InputError("brief.approvals: who and what are text of at most 50 characters")
        rows.append((one_line(texts[0]), one_line(texts[1]), item["status"]))
    return rows


def labeller(data):
    raw = data.get("labels") or {}
    if not isinstance(raw, dict) or not all(isinstance(v, str) for v in raw.values()):
        raise InputError('labels: names for the reader, such as {"year_cost": "Cost for the year"}')
    clean = {one_line(k): one_line(v) for k, v in raw.items()}

    def label(name):
        if name in clean:
            return clean[name]
        head, _, size = name.partition(" (")
        if size and (head in clean or size.split(" ")[0] in clean):  # an option made by "try"
            return f"{clean.get(head, head)} ({' '.join(clean.get(w, w) for w in size.split(' '))}"
        return name.replace("_", " ")

    return label


# ---------- what the page shows ----------

def compare_chart(model, result, words):
    """The pick and its rivals over the number that can turn the answer, or plain bars."""
    mix = result["mix"] if result["mix"] and result["mix"]["declared"] else None
    unit = unit_text(model.units[model.goal]) if model.units[model.goal] else ""
    if mix:
        turns = result["mix_turns"]
        key, flip = mix["key"], min(turns, key=lambda t: abs(t["at"] - result["values"][mix["key"]])) if turns else None
        names = list(result["pick"])
    else:
        flip = report.main_flip(model, result) if len(result["pick"]) == 1 else None
        key = flip["key"] if flip else None
        names = [*result["pick"], *(flip["to"][:1] if flip else ())]
    if key is None or key.scope == LIMIT or (flip and not flip["to"]):
        rows = [(o, measure_value(model, result["values"], o, model.goal)) for o in result["passing"]]
        return {"type": "bars", "unit": unit, "bars": rows} if rows and all(v is not None for _, v in rows) else None
    value, base = model.values[key], result["values"][key]
    marks = [n for n in (value.low, value.high, base, flip["at"] if flip else None) if n is not None]
    pad = (max(marks) - min(marks)) / 8 or max(abs(base), 1)
    first, last = max(min(marks) - pad, 0 if base >= 0 else min(marks) - pad), max(marks) + pad

    def curve(option):
        points = []
        for step in range(POINTS + 1):
            x = first + (last - first) * step / POINTS
            x = type(x)(round(x)) if key.name in model.whole else x
            trial = {**result["values"], key: x}
            try:
                y = mix_score(model, trial, mix) if option is None else measure_value(model, trial, option, model.goal)
            except UndefinedValue:
                y = None
            if y is not None:
                points.append((x, y))
        return points

    series = [(words["mix"], curve(None))] if mix else []
    series += [(name, curve(name)) for name in names if option_state(model, result["values"], name) == "pass"
               or name in result["pick"] or not mix][:3 - len(series)]
    series = [(name, points) for name, points in series if len(points) > 1]
    if len(series) < 2:
        return None
    return {"type": "lines", "unit": unit, "x": key_name(key), "range": (series[0][1][0][0], series[0][1][-1][0]),
            "now": base, "low": value.low, "high": value.high, "flip": flip["at"] if flip else None,
            "other_flips": [t["at"] for t in result["mix_turns"] if t is not flip and t["at"] >= first
                            and t["to"] == f"{names[0]} alone"] if mix else [],
            "series": series}


def option_rows(model, result, words, label):
    """(name, amount, state, css class) for each option."""
    values, rows = result["values"], []
    unit = label(unit_text(model.units[model.goal])) if model.units[model.goal] else ""
    amount = lambda n: f"{show(n)} {unit}".strip() if n is not None else "?"  # noqa: E731
    mixed = result["mix"] and result["mix"]["declared"]
    if mixed:
        rows.append((words["mix"], amount(result["mix"]["total"]), words["chosen"], "pick"))
    others = [o for o in model.options if o not in result["passing"]]
    for option in [*result["passing"], *others]:
        state = result["states"][option]
        text, css = words["passes"], ""
        if option in result["pick"]:
            text, css = (words["best"], "") if mixed else (words["chosen"], "pick")
        elif state != "pass":
            wanted = "fail" if state == "fail" else "unknown"
            broken = [label(r.measure) for r in model.requirements if requirement_state(model, values, option, r) == wanted]
            text = (f"{words['out'] if state == 'fail' else words['unproven']}: "
                    + f"{words['comma']} ".join(dict.fromkeys(broken)))
            css = "out"
        rows.append((label(option), amount(measure_value(model, values, option, model.goal)), text, css))
    return rows[:4]


def guesses(model, words, label):
    """Inputs marked as estimates, with where they came from."""
    found = []
    for key in report.used_keys(model):
        value = model.values[key]
        if key.scope == LIMIT or value.evidence != "inferred" or value.base is None:
            continue
        name = label(key.name) + (f" ({label(key.scope)})" if key.scope else "")
        found.append(f"{name}: {show(value.base)}" + (f"{words['comma']} {label(value.source)}" if value.source else ""))
    return found[:4]


def gather(data, words, label):
    """Solve the file and return what the page needs."""
    if data.get("kind", "compare") == "compare":
        model = build_model(data)
        result = report.study(model)
        approval, rows = result["approval"], []
        if approval["known"] and approval["option"]:
            name = words["mix"] if result["mix"] and result["mix"]["declared"] else label(approval["option"])
            unit = label(unit_text(model.units[model.goal])) if model.units[model.goal] else ""
            who = label(approval["on_file"]["by"]) if approval["covered"] else ", ".join(map(label, approval["who"]))
            rows = [(who or words["nobody"], f"{name}{words['comma']} {show(result['amount'])} {unit}".strip(),
                     "given" if approval["covered"] else "open")]
        return {"chart": compare_chart(model, result, words), "options": option_rows(model, result, words, label),
                "guesses": guesses(model, words, label), "approvals": rows, "known": approval["known"],
                "head": words["turns"]}
    kind = data["kind"]
    if kind not in compare.SIMPLE_KINDS:
        raise InputError(f"kind: use one of {', '.join(compare.KINDS)}")
    result = compare.SIMPLE_KINDS[kind].solve(data)
    heads = {"rank": words["capacity"], "stages": words["paths"]}
    return {"chart": result["chart"], "options": [], "guesses": [], "approvals": [], "known": True,
            "head": heads.get(kind, words["turns"])}


# ---------- the page ----------

def listed(items, css=""):
    return f'<ul class="{css}">' + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def page(texts, words, seen, label):
    lang, rtl = texts["lang"], texts["lang"] == "ar"
    title = texts["title"] or texts["call"]
    people = [f"{words[f]}: {texts[f]}" for f in ("for", "by") if texts[f]] + ([texts["date"]] if texts["date"] else [])
    sure = f'<p class="sure"><b>{words["confidence"]}:</b> {escape(texts["confidence"])}</p>' if texts["confidence"] else ""
    table = ""
    if seen["options"]:
        rows = "".join(f'<tr class="{css}"><td>{escape(name)}</td><td><bdi>{escape(amount)}</bdi></td><td>{escape(state)}</td></tr>'
                       for name, amount, state, css in seen["options"])
        table = f'<h2>{words["compared"]}</h2><table>{rows}</table>'
    cost = f'<h2 class="{"cost" if table else ""}">{words["cost"]}</h2><p>{escape(texts["cost"])}</p>' if texts["cost"] else ""
    why = f'<div class="why"><h2>{words["why"]}</h2>{listed(texts["why"])}</div>'
    second = f"<div>{table}{cost}</div>" if table or cost else ""
    top = f'<section class="pair">{why}{second}</section>' if second else f"<section>{why}</section>"
    figure = ""
    if seen["chart"]:
        drawn = charts.DRAW[seen["chart"]["type"]](seen["chart"], words, label, rtl, seen["head"])
        figure = f'<section><h2>{seen["head"]}</h2><figure tabindex="0">{drawn}</figure></section>'
    changes = f'<div class="why"><h2>{words["changes"]}</h2>{listed(texts["changes"])}</div>' if texts["changes"] else ""
    given = texts["approvals"] or seen["approvals"]
    approvals = ""
    if given:
        rows = "".join(f'<li class="{state}"><div><b>{escape(who)}</b><br>{escape(what)}</div><span>{words[state]}</span></li>'
                       for who, what, state in given)
        approvals = f'<div class="why approve"><h2>{words["approvals"]}</h2><ul>{rows}</ul></div>'
    lower = f'<section class="pair">{changes}{approvals}</section>' if changes and approvals else (changes or approvals)
    note = (f'<p class="guess"><b>{words["guesses"]}:</b> {escape(" · ".join(seen["guesses"]))}</p>' if seen["guesses"] else "")
    long = " long" if len(texts["call"]) > 95 else ""
    said = [texts[f] for f in SIZES] + texts["why"] + texts["changes"] + [name for name, *_ in seen["options"]]
    dense = ' class="dense"' if sum(map(len, said)) + 40 * len(given) > DENSE else ""
    css = (ASSETS / "brief.css").read_text(encoding="utf-8")
    return (f'<!DOCTYPE html>\n<html lang="{lang}" dir="{"rtl" if rtl else "ltr"}">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="color-scheme" content="light dark">\n'
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">\n"
            f'{MARK}\n<title>{escape(title)}</title>\n<style>\n{css}</style>\n</head>\n<body{dense}>\n<main>\n'
            f'<header class="meta"><span class="topic">{escape(texts["title"])}</span><span>{escape("  ·  ".join(people))}</span></header>\n'
            f'<div><h1 class="call{long}">{escape(texts["call"])}</h1>{sure}</div>\n{top}\n{figure}\n{lower}\n'
            f'<section class="first"><h2>{words["first"]}</h2><p>{escape(texts["first"])}</p></section>\n{note}\n'
            "</main>\n</body>\n</html>\n")


def make(data):
    """Return (html, findings)."""
    texts = read_words(data)
    words = json.loads((ASSETS / "brief-words.json").read_text(encoding="utf-8"))[texts["lang"]]
    label = labeller(data)
    seen = gather(data, words, label)
    found = []
    text, as_json, _ = compare.solve(data, show_all=True)
    without = {key: value for key, value in data.items() if key != "brief"}
    known = all_numbers(without) | all_numbers(as_json) | all_numbers(text)
    known |= {share * 100 for share in known if 0 < share < 1}
    said = "\n".join([texts[f] for f in ("call", "confidence", "cost", "first")] + texts["why"] + texts["changes"])
    found += [line for line in check_draft(said, "file", known) if not line.startswith("LONG")]
    if not (seen["known"] or texts["approvals"]):
        found.append("APPROVAL: nobody is named. Add approval to the file, or brief.approvals, so the page shows who must say yes")
    if not texts["changes"]:
        found.append("CHANGES: say what would change the call")
    return page(texts, words, seen, label), found


def save(path, html):
    if path.exists() and (not path.is_file() or MARK not in path.read_text(encoding="utf-8", errors="replace")[:2000]):
        raise InputError(f"{path.name} already exists and is not a brief. Choose another name")
    path.write_text(html, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  brief.py --example ar > choice.json\n  brief.py choice.json --out brief.html\n\n"
               "Exit codes: 0 written, 1 written but something needs a look, 2 bad input and nothing written.")
    parser.add_argument("path", nargs="?", help="JSON file, or - for stdin")
    parser.add_argument("--out", type=Path, help="where to write the page. A brief made earlier is replaced")
    parser.add_argument("--example", nargs="?", const="en", choices=sorted(EXAMPLES), help="print a complete input file and exit")
    args = parser.parse_args(argv)
    if args.example is None and (args.path is None or args.out is None):
        parser.error("give a JSON file and --out, or --example")
    try:
        if args.example:
            print((ASSETS / "examples" / EXAMPLES[args.example]).read_text(encoding="utf-8").rstrip())
            return 0
        html, found = make(parse_json(compare.read_text(args.path)))
        save(args.out, html)
    except (OSError, ValueError) as exc:
        print(f"Cannot make the brief: {one_line(str(exc))}", file=sys.stderr)
        return 2
    except Exception as exc:  # a crash must not look like a finding
        print(f"Cannot make the brief: unexpected {type(exc).__name__}: {one_line(str(exc))}", file=sys.stderr)
        return 2
    print(f"Written: {args.out}")
    print("\n".join(found) if found else "Every number is in the sums. Open the page once and look at it.")
    return int(bool(found))


if __name__ == "__main__":
    sys.exit(main())
