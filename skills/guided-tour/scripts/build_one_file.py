#!/usr/bin/env python3
"""Join the guide engine into one script with its styles inside.

One <script src> tag, no import, no stylesheet, and it also runs from a file:// page.
It defines window.GuidedTour with createTour and watchOperation, plus createHint, createNudge,
createChecklist, createNews and createQuiet with --extras.
assets/guided-tour.one.js is the ready core build. Use this script to add the extras, or after changing the engine.
"""
import argparse
import gzip
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CORE = ["guided-tour-geometry.js", "guided-tour-motion.js", "guided-tour-strip.js", "guided-tour-subject.js", "guided-tour.js"]
CORE_NAMES = ["createTour", "watchOperation"]
EXTRA_NAMES = ["createHint", "createNudge", "createChecklist", "landOn", "createNews", "createQuiet", "browserStore"]
MINIFIERS = {
    "terser": ["-c", "passes=3", "-m", "--comments", "/^!/"],
    "esbuild": ["--minify", "--legal-comments=inline"],
}
EPILOG = """--minify needs terser or esbuild, on the PATH or named with --minify=/path/to/terser. It takes off about a fifth more.

exit codes: 0 written, 2 bad input
example:    build_one_file.py --extras --out src/vendor/guided.js"""
TOKEN = re.compile(r"""
    (?P<comment>/\*.*?\*/|(?<![:\\])//[^\n]*)
  | (?P<string>'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|\$\{(?:[^{}`]|`[^`]*`|\{[^{}]*\})*\}|[^`\\])*`)
  | (?P<regex>(?<=[(,=:!&|?;\[])\s*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n])+/[a-z]*)
  | (?P<space>\s+)
  | (?P<word>[\w$]+)
  | (?P<mark>.)""", re.X | re.S)


def shrink_js(text):
    """Drop comments and spare spaces. Names stay, so an error in the browser is still readable."""
    out = []
    for match in TOKEN.finditer(text):
        kind, value = match.lastgroup, match.group()
        if kind == "comment":
            continue
        if kind == "space":
            value = "\n" if "\n" in value else " "
            if out and out[-1] in (" ", "\n"):
                if value == "\n":
                    out[-1] = value
                continue
        out.append(value.lstrip() if kind == "regex" else value)
    kept = []
    for index, piece in enumerate(out):
        before = kept[-1][-1] if kept else ""
        after = out[index + 1][0] if index + 1 < len(out) else ""
        is_word = lambda c: c.isalnum() or c in "_$"
        if piece == " " and not (is_word(before) and is_word(after)) and not (before in "+-" and after == before):
            continue
        if piece == "\n" and (before in ";{,(" or after in ")]}.?:&|" or not before):
            continue
        kept.append(piece)
    return "".join(kept)


def shrink_css(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r" ?([{};,]) ?", r"\1", text)
    return re.sub(r"(?<=[\w-]): ", ":", text).replace(";}", "}").strip()


def strip_modules(text):
    text = re.sub(r"^import\s.*?;\n", "", text, flags=re.S | re.M)
    return re.sub(r"^export (?=const|function|async|let)", "", text, flags=re.M)


def parts_of(has_extras):
    return CORE + ["guided-tour.css"] + (["guided-extras.js", "guided-extras.css"] if has_extras else [])


def mark(has_extras=False):
    """A short print of the source files, so a test can tell when the built file is old."""
    return hashlib.sha256(b"".join((ASSETS / name).read_bytes() for name in parts_of(has_extras))).hexdigest()[:12]


def minify(text, tool):
    path = shutil.which(tool) if tool != "auto" else shutil.which("terser") or shutil.which("esbuild")
    if not path:
        raise FileNotFoundError("--minify found no terser or esbuild. Name one with --minify=PATH, or leave --minify out.")
    name = "terser" if "terser" in Path(path).name else "esbuild"
    done = subprocess.run([path, *MINIFIERS[name]], input=text, capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise RuntimeError(f"{name} failed: {done.stderr.strip()[:300]}")
    return done.stdout.rstrip() + "\n"


def build(has_extras=False):
    scripts = CORE + (["guided-extras.js"] if has_extras else [])
    styles = ["guided-tour.css"] + (["guided-extras.css"] if has_extras else [])
    names = CORE_NAMES + (EXTRA_NAMES if has_extras else [])
    # Each module keeps its own scope; what it exports lands in one shared object.
    parts = []
    for name in scripts:
        text = (ASSETS / name).read_text(encoding="utf-8")
        exported = re.findall(r"^export (?:const|function|async function|let) (\w+)", text, flags=re.M)
        needed = sorted({one.strip().split(" as ") [0] + (": " + one.strip().split(" as ")[1] if " as " in one else "")
                         for group in re.findall(r"^import \{(.*?)\} from", text, flags=re.S | re.M) for one in group.split(",") if one.strip()})
        head = f"const{{{','.join(needed).replace(': ', ':')}}}=$;" if needed else ""
        parts.append(f"(()=>{{{head}{shrink_js(strip_modules(text)).strip()}\nObject.assign($,{{{','.join(exported)}}});}})();")
    css = "".join(shrink_css((ASSETS / name).read_text(encoding="utf-8")) for name in styles)
    version = re.search(r"engine (\d+\.\d+\.\d+)", (ASSETS / "guided-tour.js").read_text(encoding="utf-8")).group(1)
    quoted = css.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    return (f"/*! Guided Tour {version}, one file{' with extras' if has_extras else ''}. MIT. Made by Eng. Ahmed Samir. "
            f"Built by build_one_file.py from parts {mark(has_extras)}: change those, not this file. */\n"
            f"(()=>{{'use strict';const $={{}};\n" + "\n".join(parts)
            + f"\nconst style=new CSSStyleSheet();style.replaceSync(`{quoted}`);document.adoptedStyleSheets=[...document.adoptedStyleSheets,style];\n"
            f"window.GuidedTour={{{','.join(f'{n}:$.{n}' for n in names)}}};}})();\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--extras", action="store_true", help="add hint, nudge, checklist and what's new")
    parser.add_argument("--out", metavar="FILE", required=True, help="file to write, or - for stdout")
    parser.add_argument("--minify", nargs="?", const="auto", metavar="TOOL", help="also run terser or esbuild, when you have one")
    args = parser.parse_args()
    text = build(args.extras)
    if args.minify:
        try:
            text = minify(text, args.minify)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2
    if args.out == "-":
        sys.stdout.write(text)
        return 0
    try:
        Path(args.out).write_text(text, encoding="utf-8")
    except OSError as error:
        print(f"Error: cannot write {args.out}: {error.strerror}. Give a file in an existing folder.", file=sys.stderr)
        return 2
    raw = text.encode()
    print(f"{args.out}: {len(raw) / 1024:.1f} KB, {len(gzip.compress(raw, 9)) / 1024:.1f} KB compressed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
