#!/usr/bin/env python3
"""List the controls of a running page before you plan a tour.

Prints exact visible labels, lasting selectors, what is hidden and what opens it, twins, risky actions,
sticky bars, existing tour libraries, the app's colors and button classes, and a first draft of the stops.
Use --after to press something first: the controls that appear are listed as a second part.
It changes nothing in the project.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when Python runs isolated
sys.dont_write_bytecode = True  # leave no cache beside the skill
from guided_browser import BadInput, act, add_source_options, app_address, check_actions, load_playwright, open_browser

EPILOG = """actions for --after: click, press, check, goto, wait take one value; fill and select take [selector, text]

exit codes: 0 done, 2 bad input or no browser
examples:   survey.py index.html --serve .
            survey.py index.html --serve . --after '[{"click": "#add"}]'
            survey.py http://localhost:3000/ --run "node server.js" --app ."""


def print_page(data):
    page, look = data["page"], data["look"]
    print(f"PAGE      {page['title'] or '(no title)'}  lang={page['lang']} dir={page['dir']}  {page['size']}, {page['screens']} screens tall")
    for name, key in (("HEADINGS", "headings"), ("STICKY", "sticky"), ("SCROLLS", "scrollers")):
        if page[key]:
            print(f"{name.ljust(9)} {'; '.join(page[key])}")
    extra = [f"{page[key]} {word}" for key, word in (("frames", "iframe"), ("canvases", "canvas")) if page[key]] + (["page is wider than the screen"] if page["isWide"] else [])
    if extra:
        print(f"ALSO      {', '.join(extra)}")
    print(f"LIBRARY   {', '.join(data['library']) or 'no tour library seen on the page. Check package.json too'}")
    print(f"LOOK      page {look['background']} text {look['color']} color-scheme {look['colorScheme']}\n          font {look['font']}")
    for name in ("primary", "quiet"):
        if look[name]:
            one = look[name]
            print(f"          {name} button: class=\"{one['class']}\" background {one['background']} text {one['color']} radius {one['radius']}")
    if look["variables"]:
        print("          " + "; ".join(f"{k}: {v[:48]}" for k, v in list(look["variables"].items())[:24]))
    print(f"CARD CSS  {look['guideCss']}")


def print_controls(controls, title):
    if not controls:
        return
    print(f"\n{title}")
    for c in controls:
        flags = [word for word, key in (("RISKY", "isRisky"), ("HELP", "isHelp"), ("below the fold", "isBelow")) if c[key]]
        label = f'"{c["label"]}"' if c["label"] else f'(no text, name "{c["name"]}")' if c["name"] else "(no text, no name)"
        print(f"  {c['selector']}  {label}  {c['kind']}" + (f"  [{'; '.join(flags + c['notes'])}]" if flags or c["notes"] else ""))


def with_opener(parts, after):
    """The press that made the form appear is the first stop, even when nothing in the page links the two."""
    stops = parts[-1]["stops"]
    press = next((a["click"] for a in reversed(after) if "click" in a), None)
    if press and stops and stops[0]["id"] == "save" and not any(c["isShown"] for c in parts[0]["controls"] if c["selector"] == (stops[0].get("submit") or "")):
        label = next((c["label"] for c in parts[0]["controls"] if c["selector"] == press), "?")
        return [{"id": "open", "target": press, "label": label, "kind": "practice", "done": "the form is on the page"}, *stops]
    return stops


def print_rest(data):
    if data["lists"]:
        print("\nLISTS AND MESSAGES")
        for one in data["lists"]:
            state = "message area" if one["kind"] in ("alert", "status", "live") else "hidden" if not one["isShown"] and one["rows"] else "EMPTY now" if not one["rows"] and one["kind"] in ("table", "ul", "ol", "list", "grid") else f"{one['rows']} rows"
            print(f"  {one['selector']}  {one['kind']}, {state}" + (f", row actions: {', '.join(one['actions'])}" if one["actions"] else ""))
    for one in data["items"]:
        ways = (["drag"] if one["canDrag"] else []) + [f'button "{a["label"] or a["name"]}" ({a["selector"]})' for a in one["actions"]]
        print(f"ITEMS     {one['count']} x {one['selector']} \"{one['label']}\"" + (f" in {one['place']}" if one["place"] else "") + f". Ways to act: {'; '.join(ways) or 'none seen'}")
    for note in data["notes"]:
        print(f"NOTE      {note}")
    print("\nDRAFT STOPS (a guess from the page: correct it)")
    for stop in data["stops"]:
        parts = [stop["id"].ljust(8), stop["target"], f'"{stop["label"]}"', stop["kind"], f"done when: {stop['done']}"]
        print("  " + "  ".join(parts) + "".join(f"  {k}: {stop[k]}" for k in ("after", "warning") if stop.get(k)))
        if stop.get("fields"):
            print(f"           fields: {', '.join(f['target'] + ' ' + repr(f['label']) + (' (optional)' if f.get('optional') else '') for f in stop['fields'])}; submit: {stop['submit']}")


def print_parts(parts, after):
    parts[-1]["stops"] = with_opener(parts, after)
    first, last = parts[0], parts[-1]
    print_page(first)
    print_controls(first["controls"], "CONTROLS (exact visible label in quotes)")
    if len(parts) > 1:
        old = {(c["selector"], c["isShown"]) for c in first["controls"]}
        print_controls([c for c in last["controls"] if (c["selector"], c["isShown"]) not in old and c["isShown"]], "NEW AFTER THE ACTIONS")
        gone = [c["selector"] for c in first["controls"] if c["isShown"] and (c["selector"], True) not in {(n["selector"], n["isShown"]) for n in last["controls"]}]
        if gone:
            print(f"  gone now: {', '.join(gone[:8])}")
    if last["left"] or last["repeats"]:
        print(f"  ({last['repeats']} repeated row controls and {last['left']} more not listed. --json has the rest)")
    print_rest(last)


def survey(page, address, after):
    page.goto(address, wait_until="load")
    page.wait_for_timeout(300)
    page.evaluate((Path(__file__).parent / "survey.js").read_text(encoding="utf-8"))
    parts = [page.evaluate("GuidedSurvey.read()")]
    if after:
        try:
            act(page, after)
        except Exception as error:
            raise BadInput(f"--after did not work: {' '.join(str(error).split())[:240]}") from error
        page.wait_for_timeout(500)
        if not page.evaluate("Boolean(window.GuidedSurvey)"):
            page.evaluate((Path(__file__).parent / "survey.js").read_text(encoding="utf-8"))
        parts.append(page.evaluate("GuidedSurvey.read()"))
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", help="page to read, or a path with --serve")
    parser.add_argument("--after", metavar="JSON", help="actions to do first, as a JSON list")
    parser.add_argument("--size", default="1280x800", help="window size (default 1280x800)")
    parser.add_argument("--json", metavar="FILE", help="write everything to FILE, or - for stdout")
    add_source_options(parser)
    args = parser.parse_args()
    try:
        try:
            after = json.loads(args.after) if args.after else []
            width, height = (int(n) for n in args.size.lower().split("x"))
        except ValueError as error:
            raise BadInput(f"--after takes a JSON list and --size takes WIDTHxHEIGHT: {error}") from error
        check_actions(after)
        Error, sync_playwright = load_playwright()
        with app_address(args.url, args.serve, args.run, args.app) as address, sync_playwright() as playwright:
            browser = open_browser(playwright, args.headed)
            try:
                parts = survey(browser.new_page(viewport={"width": width, "height": height}), address, after)
            except Error as error:
                raise BadInput(f"The page could not be read: {str(error).splitlines()[0]}") from error
            finally:
                browser.close()
    except BadInput as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    parts[-1]["stops"] = with_opener(parts, after)
    if args.json:
        text = json.dumps(parts, indent=2, ensure_ascii=False)
        print(text) if args.json == "-" else Path(args.json).write_text(text + "\n", encoding="utf-8")
        if args.json == "-":
            return 0
    print_parts(parts, after)
    return 0


if __name__ == "__main__":
    sys.exit(main())
