# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Say whose yes the final pick needs, and whether the yes on file covers it."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)


def approver(rules, amount):
    """Return the person for this amount, "" when no rule was given, or None when nobody may approve it."""
    if not rules:
        return ""
    return next((who for top, who in rules if top is None or (amount is not None and amount <= top)), None)


def check_approval(approval, option, amount, high=None):
    """Compare the yes on file with the option that would really be taken."""
    if approval is None:
        return {"option": option, "known": False, "covered": False, "who": [], "reasons": [], "watch": ""}
    on_file, rules = approval["on_file"], approval["needed"]
    reasons = []
    if on_file is None:
        reasons.append("nobody has approved anything yet")
    else:
        if not on_file["option"]:
            reasons.append(f"the yes from {on_file['by']} does not name an option")
        elif option.casefold() != on_file["option"].casefold():
            reasons.append(f"the yes from {on_file['by']} is for {on_file['option']}, not {option}")
        if on_file["limit"] is not None and amount is not None and amount > on_file["limit"]:
            reasons.append(("over", amount - on_file["limit"], on_file["limit"]))
    who = approver(rules, amount)
    names = []
    if reasons:
        names = [who] if who else ([on_file["by"]] if on_file and who == "" else [])
    watch = ""
    if high is not None and amount is not None and high > amount:
        later = approver(rules, high)
        if rules and later != who:
            watch = later or "nobody named"
        elif not reasons and on_file and on_file["limit"] is not None and amount <= on_file["limit"] < high:
            watch = on_file["by"]
    return {"option": option, "known": True, "covered": not reasons, "who": names, "reasons": reasons,
            "watch": watch, "high": high, "nobody": who is None, "on_file": on_file}
