# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Find fragments of another language, and codes that nobody can read out, in text for a reader."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of decide.py. Run: decide.py --help")
    raise SystemExit(0)

import re

LINK_WORDS = {"of", "the", "and", "for", "at", "de", "al", "el", "bin", "ibn"}
CODE = re.compile(r"[A-Z]{1,4}[-_ ]?\d{1,4}[A-Za-z]?(?: (?:phase|part|lot|stage|step) [A-Z0-9]{1,2})?", re.I)
KEEP = re.compile(r"\S+@\S+|https?://\S+|\S+\.(?:md|csv|xlsx|docx|pdf|txt|eml)\b|`[^`]*`")


def is_code(title):
    """'P2', 'WP-14', or 'P2 phase A' says nothing to somebody who hears it."""
    return CODE.fullmatch(title.strip()) is not None


def looks_like_a_name(run):
    """'Nile Drip' or 'Bank of the North': every word that carries meaning starts with a capital."""
    words = re.findall(r"[A-Za-z][\w'’&-]*", run)
    words = words[1:] if words and words[0] in ("The", "A", "An") else words
    return all(word[0].isupper() or word.lower() in LINK_WORDS for word in words) and any(word[0].isupper() for word in words)


def fragments(text, language, names=()):
    """Runs of the other language that a reader of this page would trip over."""
    plain = KEEP.sub(" ", str(text))
    for name in sorted((str(n) for n in names if n), key=len, reverse=True):
        plain = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", " | ", plain, flags=re.I)
    if language == "ar":
        runs = re.findall(r"[A-Za-z][\w'’&-]*(?:[ ,/]+(?:\d+ )?[A-Za-z][\w'’&-]*)+", plain)
        return [run for run in runs if not looks_like_a_name(run)]
    return re.findall(r"[\u0600-\u06ff]+(?:[ ،]+[\u0600-\u06ff]+)+", plain)


def codes_in(text, codes):
    """Codes that stand in a sentence. The plain name belongs there."""
    return [code for code in codes if re.search(rf"(?<!\w){re.escape(code)}(?!\w)", text)]
