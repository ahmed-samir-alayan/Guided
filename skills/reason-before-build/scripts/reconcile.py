#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Check that sample data tells one story across views.

With no rules it finds repeated IDs, links to missing records, and the same
record shown with different facts. With a rules file it also checks counts,
sums, rates, subsets, and allowed values. It only reads files.
"""

import argparse
from collections import Counter, OrderedDict, defaultdict
import json
from pathlib import Path
import re
import sys

ID_FIELDS = ("id", "_id", "uuid")
LINK = re.compile(r"^(?P<stem>.+?)(?:_id|Id|ID)(?P<many>s?)$")
CAP = 40

HELP = """
examples:
  python3 scripts/reconcile.py src/mock/data.json
  python3 scripts/reconcile.py src/mock --rules fixture-rules.json
  node -e "import('./src/mock/data.js').then(m => console.log(JSON.stringify(m)))" | python3 scripts/reconcile.py - --rules rules.json

data paths:
  One file: paths start inside it, like tickets or summary.open.
  Several files or a folder: paths start with the file name, like summary.open for summary.json.

rules file:
  {"ignore": ["events.id"], "checks": [
    {"check": "count",  "rows": "tickets", "where": {"status": "open"}, "equals": "summary.open"},
    {"check": "count",  "rows": "tickets", "by": "status", "equals": "chart", "key": "name", "value": "count"},
    {"check": "sum",    "rows": "teams", "field": "eligible", "equals": 12},
    {"check": "ratio",  "rows": "teams", "num": "resolved", "den": "eligible", "equals": "summary.rate"},
    {"check": "ratio",  "rows": "tickets", "num": {"status": "closed"}, "equals": "summary.closedShare", "as": "fraction"},
    {"check": "subset", "rows": "tickets", "where": {"overdue": true}, "within": {"status": "open"}},
    {"check": "values", "rows": "tickets", "field": "status", "allowed": ["open", "closed"]},
    {"check": "same",   "values": ["summary.total", "header.total", 10]}
  ]}
  where: a value, a list of allowed values, or {"gt"|"gte"|"lt"|"lte"|"ne": value}.
  ratio: num and den are a field to sum, or a where filter to count. Without den, all rows count.
  A tolerance is optional. The default allows only the rounding of the number shown.

exit codes: 0 consistent, 1 findings, 2 bad input
"""


class BadInput(Exception):
    """The data or rules cannot be used."""


# --- loading ------------------------------------------------------------------

def no_constant(value):
    raise ValueError(f"{value} is not a JSON number")


def unique_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"the key {key!r} appears twice in one object")
        out[key] = value
    return out


def parse(text, label):
    try:
        return json.loads(text, object_pairs_hook=unique_keys, parse_constant=no_constant)
    except ValueError as error:
        raise BadInput(f"{label}: {error}") from None


def read_json(path):
    try:
        return parse(path.read_text("utf-8-sig"), str(path))
    except (OSError, UnicodeDecodeError) as error:
        raise BadInput(f"cannot read {path}: {error}") from None


def load_data(names):
    if names == ["-"]:
        return parse(sys.stdin.read(), "standard input")
    files = []
    for name in names:
        path = Path(name)
        if path.is_dir():
            found = sorted(p for p in path.rglob("*.json") if "node_modules" not in p.parts)
            if not found:
                raise BadInput(f"no .json files in {name}. Dump a code module to JSON first. See --help.")
            files += found
        else:
            files.append(path)
    if len(files) == 1:
        return read_json(files[0])
    merged = {}
    for path in files:
        if path.stem in merged:
            raise BadInput(f"two files are named {path.stem}.json. Pass them in separate runs.")
        merged[path.stem] = read_json(path)
    return merged


def lookup(data, path):
    """Follow a dotted path. A key that itself contains dots also works."""
    if path in ("", "."):
        return data
    if isinstance(data, dict):
        parts = path.split(".")
        for size in range(len(parts), 0, -1):
            key = ".".join(parts[:size])
            if key in data:
                try:
                    return lookup(data[key], ".".join(parts[size:]))
                except KeyError:
                    continue
    elif isinstance(data, list):
        head, _, rest = path.partition(".")
        if head.isdigit() and int(head) < len(data):
            return lookup(data[int(head)], rest)
    raise KeyError(path)


def resolve(data, ref):
    """Return the value behind a path string, or the literal value itself."""
    if not isinstance(ref, str):
        return ref
    try:
        return lookup(data, ref)
    except KeyError:
        near = ", ".join(list(data)[:12]) if isinstance(data, dict) else f"a list of {len(data)}" if isinstance(data, list) else "a single value"
        raise BadInput(f"no data at path {ref!r}. The top level has: {near}") from None


def rows_at(data, ref):
    rows = resolve(data, ref)
    if isinstance(rows, dict) and rows and all(isinstance(v, dict) for v in rows.values()):
        rows = list(rows.values())
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise BadInput(f"{ref!r} must be a list of objects")
    return rows


# --- values -------------------------------------------------------------------

def number(value):
    """Return (number, decimals shown), or None when the value is not a number."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value, 0
    if isinstance(value, float):
        text = repr(value)
        return value, 12 if "e" in text else len(text.partition(".")[2])
    if isinstance(value, str):
        text = value.strip().rstrip("%").strip().replace(",", "")
        if re.fullmatch(r"[-+]?\d+(\.\d+)?", text):
            return float(text), len(text.partition(".")[2])
    return None


def show(value):
    if isinstance(value, float):
        return f"{value:.6g}"
    return json.dumps(value, ensure_ascii=False)


def close(actual, shown, tolerance):
    value, decimals = shown
    allowed = tolerance if tolerance is not None else 0.5 * 10 ** -decimals if decimals else 0.5
    return abs(actual - value) <= allowed + 1e-9


def test_value(value, rule):
    if isinstance(rule, list):
        return value in rule
    if isinstance(rule, dict):
        if not rule or set(rule) - {"gt", "gte", "lt", "lte", "ne"}:
            raise BadInput(f"unknown comparison {show(rule)}. Use gt, gte, lt, lte, or ne.")
        try:
            return all({"gt": lambda: value > w, "gte": lambda: value >= w, "lt": lambda: value < w,
                        "lte": lambda: value <= w, "ne": lambda: value != w}[op]() for op, w in rule.items())
        except TypeError:
            return False
    return value == rule and isinstance(value, bool) == isinstance(rule, bool)


def matching(rows, where):
    if where is None:
        return rows
    if not isinstance(where, dict):
        raise BadInput("where, within, and count filters must be objects such as {\"status\": \"open\"}")
    for field in where:
        if rows and not any(field in row for row in rows):
            raise BadInput(f"no row has the field {field!r}. Fields: {', '.join(list(rows[0])[:12])}")
    return [row for row in rows if all(test_value(row.get(f), rule) for f, rule in where.items())]


def add_up(rows, field):
    total = 0
    for index, row in enumerate(rows):
        value = number(row.get(field))
        if value is None:
            raise BadInput(f"row {label(row, index)} has no number in {field!r}: {show(row.get(field))}")
        total += value[0]
    return total


def label(row, index):
    found = next((row[f] for f in ID_FIELDS if f in row), None)
    return show(found) if found is not None else f"#{index}"


# --- checks from the rules file -----------------------------------------------

def compare(name, actual, data, rule):
    shown = resolve(data, need(rule, "equals"))
    parsed = number(shown)
    if parsed is None:
        return [f"{name}: the rows give {show(actual)}, but {where_text(rule)} shows {show(shown)}, which is not a number"]
    exact = isinstance(actual, int) and rule.get("tolerance") is None
    if actual == parsed[0] if exact else close(actual, parsed, rule.get("tolerance")):
        return []
    return [f"{name}: the rows give {show(actual)}, but {where_text(rule)} shows {show(shown)}"]


def where_text(rule):
    return rule["equals"] if isinstance(rule["equals"], str) else "the rule"


TEXT_KEYS = ("field", "by", "key", "value", "as")


def check_types(rule):
    for key in TEXT_KEYS:
        if key in rule and not isinstance(rule[key], str):
            raise BadInput(f"{key!r} must be text, not {show(rule[key])}")
    allowed = rule.get("tolerance")
    if allowed is not None and (isinstance(allowed, bool) or not isinstance(allowed, (int, float)) or allowed < 0):
        raise BadInput(f"'tolerance' must be a number of 0 or more, not {show(allowed)}")


def need(rule, key):
    if key not in rule:
        raise BadInput(f"the {rule.get('check')} check needs {key!r}: {show(rule)}")
    return rule[key]


def check_total(data, rule, name):
    """count or sum, for all rows or per group."""
    rows = matching(rows_at(data, need(rule, "rows")), rule.get("where"))
    field = need(rule, "field") if rule["check"] == "sum" else None

    def measure(part):
        return add_up(part, field) if field else len(part)
    if "by" not in rule:
        return compare(name, measure(rows), data, rule)
    groups = defaultdict(list)
    for row in rows:
        groups[str(row.get(rule["by"]))].append(row)
    shown = resolve(data, need(rule, "equals"))
    if isinstance(shown, list):
        key, value = need(rule, "key"), need(rule, "value")
        shown = {str(item.get(key)): item.get(value) for item in rows_at(data, rule["equals"])}
    if not isinstance(shown, dict):
        raise BadInput(f"{rule['equals']!r} must be an object or a list when 'by' is used")
    out = []
    for group in list(OrderedDict.fromkeys([*groups, *map(str, shown)])):
        actual, seen = measure(groups.get(group, [])), number(shown.get(group))
        if seen is None and actual == 0 and shown.get(group) is None:
            continue
        if seen is None or not (actual == seen[0] or (isinstance(actual, float) and close(actual, seen, rule.get("tolerance")))):
            out.append(f"{name}: for {rule['by']} {group!r} the rows give {show(actual)}, but {where_text(rule)} shows {show(shown.get(group))}")
    return out


def check_ratio(data, rule, name):
    rows = matching(rows_at(data, need(rule, "rows")), rule.get("where"))
    scale = {"percent": 100, "fraction": 1}.get(rule.get("as", "percent"))
    if scale is None:
        raise BadInput("ratio 'as' must be percent or fraction")

    def part(spec, subset):
        if spec is None:
            return len(subset)
        return add_up(subset, spec) if isinstance(spec, str) else len(matching(subset, spec))
    num, den = part(need(rule, "num"), rows), part(rule.get("den"), rows)
    shown = resolve(data, need(rule, "equals"))
    parsed = number(shown)
    if den == 0:
        return [] if parsed is None else [
            f"{name}: nothing is eligible, so there is no rate, but {where_text(rule)} shows {show(shown)}. Show 'no data' instead"]
    actual = scale * num / den
    if parsed is None:
        return [f"{name}: the rate is {show(actual)} ({show(num)}/{show(den)}), but {where_text(rule)} shows {show(shown)}"]
    if scale == 1 and parsed[1] == 0 and rule.get("tolerance") is None:
        parsed = (parsed[0], 9)
    if close(actual, parsed, rule.get("tolerance")):
        return []
    message = f"{name}: the rate is {show(actual)} ({show(num)}/{show(den)}), but {where_text(rule)} shows {show(shown)}"
    if isinstance(rule["num"], str) and isinstance(rule.get("den"), str):
        rates = [scale * number(r[rule["num"]])[0] / number(r[rule["den"]])[0] for r in rows if number(r[rule["den"]])[0]]
        if rates and close(sum(rates) / len(rates), parsed, rule.get("tolerance")):
            message += ". That is the average of the row rates. Divide the totals instead"
    if close(actual * (100 if scale == 1 else 0.01), parsed, rule.get("tolerance")) and parsed[1]:
        message += ". The scale looks wrong. Check percent or fraction"
    return [message]


def check_subset(data, rule, name):
    rows = rows_at(data, need(rule, "rows"))
    inside = {id(r) for r in matching(rows, need(rule, "within"))}
    chosen = {id(r) for r in matching(rows, need(rule, "where"))}
    outside = [label(r, i) for i, r in enumerate(rows) if id(r) in chosen - inside]
    return [f"{name}: {len(outside)} rows match {show(rule['where'])} but not {show(rule['within'])}: {', '.join(outside[:6])}"] if outside else []


def check_values(data, rule, name):
    rows, field, allowed = rows_at(data, need(rule, "rows")), need(rule, "field"), need(rule, "allowed")
    matching(rows, {field: allowed})
    bad = Counter(show(r.get(field)) for r in rows if not test_value(r.get(field), allowed))
    return [f"{name}: {field} has values outside the allowed set: " + ", ".join(f"{v} ×{n}" for v, n in bad.most_common(6))] if bad else []


def check_same(data, rule, name):
    refs = need(rule, "values")
    if not isinstance(refs, list) or len(refs) < 2:
        raise BadInput("the same check needs a list of two or more values")
    seen = [(ref, resolve(data, ref)) for ref in refs]
    if all(test_value(value, seen[0][1]) for _, value in seen):
        return []
    return [f"{name}: these should match: " + ", ".join(f"{ref} = {show(v)}" if isinstance(ref, str) else show(v) for ref, v in seen)]


CHECKS = {"count": check_total, "sum": check_total, "ratio": check_ratio, "subset": check_subset,
          "values": check_values, "same": check_same}


def run_rules(data, rules):
    findings, checks = [], rules.get("checks", [])
    if not isinstance(checks, list):
        raise BadInput("'checks' must be a list")
    for index, rule in enumerate(checks, 1):
        if not isinstance(rule, dict) or not isinstance(rule.get("check"), str) or rule["check"] not in CHECKS:
            raise BadInput(f"check {index} must be an object with 'check' set to one of: {', '.join(CHECKS)}")
        check_types(rule)
        name = str(rule.get("name") or f"{rule['check']} {rule.get('rows', '')}".strip()) + f" (rule {index})"
        findings += CHECKS[rule["check"]](data, rule, name)
    return findings, len(checks)


# --- automatic checks ---------------------------------------------------------

def collections(node, path=""):
    """Yield (path, rows) for every list of objects, however deep."""
    if isinstance(node, list):
        rows = [item for item in node if isinstance(item, dict)]
        if rows and len(rows) == len(node):
            yield path or "(top level)", rows
        for item in rows:
            for key, value in item.items():
                yield from collections(value, f"{path}[].{key}")
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from collections(value, f"{path}.{key}" if path else key)


def plain(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def singular(name):
    word = plain(name)
    if word.endswith("ies"):
        return word[:-3] + "y"
    if re.search(r"(s|x|ch|sh)es$", word):
        return word[:-2]
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word


def id_of(row):
    return next(((f, row[f]) for f in ID_FIELDS if isinstance(row.get(f), (str, int)) and not isinstance(row.get(f), bool)), (None, None))


def auto_checks(data, ignore):
    """Return (findings, items worth a look, collection count)."""
    groups = OrderedDict()
    findings, look = [], []
    total = 0
    for path, rows in collections(data):
        total += 1
        groups.setdefault(path, []).extend(rows)
        field = next((id_of(r)[0] for r in rows if id_of(r)[0]), None)
        if field and f"{path}.{field}" not in ignore:
            repeated = [show(v) for v, n in Counter(id_of(r)[1] for r in rows).items() if v is not None and n > 1]
            if repeated:
                findings.append(f"repeated ID in {path}: {', '.join(repeated[:6])}")
    by_name = defaultdict(set)
    for path, rows in groups.items():
        ids = {id_of(r)[1] for r in rows} - {None}
        if ids:
            by_name[singular(path.split(".")[-1].rstrip("[]"))] |= ids
    unresolved = OrderedDict()
    for path, rows in groups.items():
        for field in OrderedDict.fromkeys(f for r in rows for f in r):
            match = LINK.match(field)
            if not match or f"{path}.{field}" in ignore:
                continue
            target = plain(match.group("stem"))
            known = by_name.get(singular(target))
            if known is None:
                unresolved[f"{path}.{field}"] = True
                continue
            values = [v for r in rows if r.get(field) is not None for v in (r[field] if isinstance(r[field], list) else [r[field]])]
            missing = [show(v) for v in OrderedDict.fromkeys(v for v in values if isinstance(v, (str, int))) if v not in known]
            if missing:
                findings.append(f"broken link {path}.{field}: no {match.group('stem')} with ID {', '.join(missing[:6])}")
    if unresolved:
        look.append("links not checked, no matching list was found: " + ", ".join(list(unresolved)[:8]))
    drift, unsure = conflicting_facts(groups, ignore)
    return findings + drift, look + unsure, total


def conflicting_facts(groups, ignore):
    """The same ID with different values in two places."""
    findings, look = [], []
    indexed = [(path, {id_of(r)[1]: r for r in rows if isinstance(id_of(r)[1], str)}) for path, rows in groups.items()]
    for i, (path_a, a) in enumerate(indexed):
        for path_b, b in indexed[i + 1:]:
            name_a, name_b = singular(path_a.split(".")[-1]), singular(path_b.split(".")[-1])
            # "tickets" and "recentTickets" are two views of one list. "march.teams" and "april.teams" may be two periods.
            related = name_a != name_b and (name_a.endswith(name_b) or name_b.endswith(name_a))
            differences = OrderedDict()
            for key in (k for k in a if k in b):
                for field in a[key]:
                    va, vb = a[key][field], b[key].get(field)
                    if (field in b[key] and field not in ID_FIELDS and va != vb and f"{path_a}.{field}" not in ignore
                            and f"{path_b}.{field}" not in ignore and not isinstance(va, (dict, list)) and not isinstance(vb, (dict, list))):
                        differences.setdefault(field, f"{show(key)} is {show(va)} in {path_a} and {show(vb)} in {path_b}")
            for field, text in differences.items():
                (findings if related else look).append(f"one record, two values for {field}: {text}")
    return findings, look


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("data", nargs="+", help="JSON files, a folder of JSON files, or - for standard input")
    parser.add_argument("--rules", metavar="FILE", help="JSON rules file")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        data = load_data(args.data)
        rules = read_json(Path(args.rules)) if args.rules else {}
        if not isinstance(rules, dict) or set(rules) - {"checks", "ignore"}:
            raise BadInput("the rules file must be an object with 'checks' and optional 'ignore'")
        ignore = rules.get("ignore", [])
        if not isinstance(ignore, list) or not all(isinstance(item, str) for item in ignore):
            raise BadInput("'ignore' must be a list of paths such as [\"events.id\"]")
        findings, look, lists = auto_checks(data, set(ignore))
        broken, ran = run_rules(data, rules)
    except BadInput as error:
        print(f"reconcile: {error}", file=sys.stderr)
        return 2
    except RecursionError:
        print("reconcile: the data is nested too deeply", file=sys.stderr)
        return 2
    except Exception as error:  # Exit 1 means findings, so a failure of the checker must not use it.
        print(f"reconcile: could not finish ({type(error).__name__}: {error})", file=sys.stderr)
        return 2
    findings += broken
    for text in findings[:CAP]:
        print(f"FAIL  {text}")
    if len(findings) > CAP:
        print(f"      +{len(findings) - CAP} more")
    for text in look[:10]:
        print(f"LOOK  {text}")
    print(f"{len(findings)} problems. Checked {lists} lists automatically and {ran} rules.")
    if not lists and not ran:
        print("LOOK  no lists of records found, so nothing was compared.")
    elif not ran:
        print("LOOK  totals and rates were not compared. Add --rules to check them.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
