#!/usr/bin/env python3
"""Find tour steps whose anchors or translation keys no longer exist in the source.

Reads the selectors written as text after target, element, avoid, submit, spotlightTarget or
scrollTarget in the tour files, and the keys in t('...') calls. Then it looks for each
one in the app source and in the JSON locale files. It reads files only.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

SOURCE_TYPES = {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte", ".astro", ".php", ".erb", ".cshtml", ".hbs", ".twig", ".liquid"}
SKIP_DIRS = {"node_modules", "dist", "build", "coverage", "vendor", "out"}
TARGET = re.compile(r"""(?<![\w-])["']?(target|element|avoid|submit|spotlightTarget|scrollTarget)["']?\s*[:=]\s*\{?\s*(?:(["'`])(.+?)\2|(\S[^\n,}]{0,60}))""")
KEY = re.compile(r"""(?<![\w])\$?t\(\s*(["'`])([^"'`$]+)\1""")
PART = re.compile(r"""\[\s*([\w:-]+)\s*(?:[~|^$*]?=\s*["']?([^"'\]]+)["']?)?\s*\]|\#([\w-]+)|\.([A-Za-z_][\w-]*)""")
EPILOG = """results: missing = not in the source; unsure = the word exists, but not as a literal attribute,
id or class, so it may be built at run time; not checked = the target is code, not text.

exit codes: 0 nothing missing, 1 something missing, 2 bad input
example:    check_anchors.py --tour src/tours/*.ts --src src --locales src/locales/*.json"""


class BadInput(Exception):
    """The check cannot start. The message says what to change."""


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        raise BadInput(f"Cannot read {path}: {error.strerror}.") from error


def source_text(folders, tours):
    skip = {Path(p).resolve() for p in tours}
    texts = []
    for folder in folders:
        root = Path(folder)
        if not root.is_dir():
            raise BadInput(f"--src needs a folder. Received: {folder}")
        for here, folders_in, files in os.walk(root):
            folders_in[:] = sorted(d for d in folders_in if d not in SKIP_DIRS and not d.startswith("."))
            for path in (Path(here) / name for name in sorted(files)):
                if path.suffix in SOURCE_TYPES and path.resolve() not in skip:
                    texts.append(read(path))
    if not texts:
        raise BadInput(f"No source files found in: {', '.join(map(str, folders))}")
    return "\n".join(texts)


def find_part(name, value, ident, css_class, source):
    """Return found, unsure or missing for one piece of a selector."""
    if name:
        camel = re.sub(r"-(\w)", lambda m: m.group(1).upper(), name.removeprefix("data-"))
        if value is None:
            return "found" if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])|dataset\.{camel}\b", source) else "missing"
        literal = rf"""(?<![\w-])(?:{re.escape(name)}|dataset\.{camel})["']?\s*[=:]\s*\{{?\s*["'`]?{re.escape(value)}(?![\w-])"""
        word = value
    elif ident:
        literal = rf"""(?<![\w-])id["']?\s*[=:]\s*\{{?\s*["'`]?{re.escape(ident)}(?![\w-])"""
        word = ident
    else:
        literal = rf"""class(?:Name|List)?[^\n]{{0,200}}(?<![\w-]){re.escape(css_class)}(?![\w-])"""
        word = css_class
    if re.search(literal, source):
        return "found"
    return "unsure" if re.search(rf"""["'`]{re.escape(word)}["'`]""", source) else "missing"


def check_targets(path, source):
    results = []
    for match in TARGET.finditer(text := read(path)):
        line = text.count("\n", 0, match.start()) + 1
        _, quote, selector, code = match.groups()
        if not quote or (quote == "`" and "${" in selector):
            results.append(("not checked", path, line, (code or selector).strip()))
            continue
        states = [find_part(*part.groups(), source) for part in PART.finditer(selector)]
        state = next((s for s in ("missing", "unsure") if s in states), "found" if states else "not checked")
        results.append((state, path, line, selector))
    return results


def flatten(value, prefix=""):
    if not isinstance(value, dict):
        return {prefix[:-1]}
    return set().union({prefix[:-1]}, *(flatten(v, f"{prefix}{k}.") for k, v in value.items()))


def check_keys(path, locales):
    text = read(path)
    results = []
    for match in KEY.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        key = match.group(2)
        for name, keys in locales.items():
            is_known = key.split(":")[-1] in keys
            results.append(("found" if is_known else "missing", path, line, f"{key} in {name}"))
    return results


def load_locales(paths):
    locales = {}
    for path in paths:
        try:
            locales[str(path)] = flatten(json.loads(read(path)))
        except json.JSONDecodeError as error:
            raise BadInput(f"{path} is not valid JSON: line {error.lineno}, {error.msg}.") from error
    return locales


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tour", nargs="+", required=True, metavar="FILE", help="files that define the steps")
    parser.add_argument("--src", nargs="+", required=True, metavar="DIR", help="app source folders")
    parser.add_argument("--locales", nargs="*", default=[], metavar="FILE", help="JSON locale files")
    args = parser.parse_args()
    try:
        source = source_text(args.src, args.tour)
        locales = load_locales(args.locales)
        results = [r for path in args.tour for r in check_targets(path, source) + check_keys(path, locales)]
    except BadInput as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    if not results:
        print("Error: no targets or keys found in the tour files. Check the --tour paths.", file=sys.stderr)
        return 2
    for state, path, line, what in results:
        if state != "found":
            print(f"{state}  {path}:{line}  {what}")
    count = {s: sum(r[0] == s for r in results) for s in ("found", "missing", "unsure", "not checked")}
    print(", ".join(f"{number} {state}" for state, number in count.items()))
    return 1 if count["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
