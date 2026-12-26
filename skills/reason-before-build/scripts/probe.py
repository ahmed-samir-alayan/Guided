#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Try a running app the way a careful tester does, from one small JSON file.

access  each role calls each route, and the answers are compared with the rule
race    the same action is sent many times at once, and the effect is counted
pages   every page of a list is walked, to find rows that are lost or repeated
inputs  each field gets empty, huge, wrong, and hostile values

It calls only this computer, unless --allow-host names a test host. It sends
real requests, so point it at a copy with test data. It writes no file.
"""

import argparse
from collections import Counter, OrderedDict
import concurrent.futures
import http.client
import json
import re
import ssl
import sys
import threading
from pathlib import Path
import urllib.parse

sys.dont_write_bytecode = True

HELP = """
file, every part except base is optional:
  {
    "base": "http://localhost:3000",
    "roles": {
      "sara":    {"headers": {"x-user": "sara"}},
      "omar":    {"cookies": {"sid": "test-omar"}},
      "laila":   {"login": {"path": "/login", "form": {"user": "laila", "password": "test"}, "token": "data.token"}},
      "visitor": {}
    },
    "access": [
      {"name": "decide a claim", "method": "POST", "path": "/api/claims/C-1/decision", "json": {"decision": "approved"},
       "expect": {"omar": "allow", "*": "refuse"}},
      {"name": "export", "path": "/api/claims.csv", "expect": {"omar": 200, "sara": [403, 404]},
       "hide": {"omar": ["salary"]}, "show": {"omar": ["C-1"]}}
    ],
    "race": [
      {"name": "two approvers", "as": ["omar", "laila"], "times": 10, "method": "POST", "path": "/api/claims/C-2/decision",
       "json": {"decision": "approved"}, "headers": {"idempotency-key": "{same}"}, "succeed": 1,
       "after": {"as": "omar", "path": "/api/claims/C-2/history", "rows": "items", "where": {"type": "approved"}, "count": 1}}
    ],
    "pages": [{"name": "claims", "as": "omar", "path": "/api/claims?page={page}", "start": 1, "rows": "items", "id": "id",
               "total": "total", "has": ["C-41"]}],
    "inputs": [{"name": "new claim", "as": "sara", "method": "POST", "path": "/api/claims",
                "json": {"title": "Taxi", "amount": 10}, "fields": {"title": "text", "amount": "number"}}]
  }
  expect: allow (2xx), refuse (401, 403, 404, or a redirect to sign in), a status, or a list. "*" means every other role.
  Roles that must be refused go first, while the state is fresh. The others follow in the order you wrote them.
  {same} is one value for the whole race. {each} is new for every request. pages also takes {offset} with "size", and {cursor}
  with "next": "nextCursor". fields: text, number, date, email, id, or bool.
  race with different actions: "calls": [{"as": "sara", "path": "/x/cancel"}, {"as": "omar", "path": "/x/approve"}] instead of "as" and "path".
  after: "count" of matching rows, or "value": "path.in.answer" with "equals".

exit codes: 0 as expected, 1 findings, 2 bad input or the app does not answer
"""
LOCAL = re.compile(r"^(localhost|127(?:\.\d{1,3}){3}|::1|0\.0\.0\.0|[\w-]+\.localhost)$", re.I)
REFUSED = {401, 403, 404}
SIGN_IN = re.compile(r"log-?in|sign-?in|auth|sso|accounts?/", re.I)
LIMIT = 2_000_000
TEXT_VALUES = OrderedDict([("empty", ""), ("spaces only", "   "), ("missing", None), ("5,000 letters", "x" * 5000), ("Arabic and emoji", "طلب جديد 🧾"),
                           ("markup", "<img src=x onerror=alert(1)>"), ("quote", "O'Brien \"x\" ; --"), ("line break", "a\r\nb: c"), ("a number", 12), ("a list", ["x"])])
VALUES = {
    "text": TEXT_VALUES,
    "number": OrderedDict([("zero", 0), ("negative", -1), ("huge", 10 ** 18), ("many decimals", 0.1 + 0.2), ("text", "abc"), ("empty", ""), ("missing", None),
                           ("Arabic digits", "٢٥"), ("comma decimal", "1,5"), ("scientific", "1e9"), ("a list", [1])]),
    "date": OrderedDict([("not a day", "2026-02-30"), ("wrong order", "31/12/2026"), ("far past", "0001-01-01"), ("far future", "9999-12-31"), ("empty", ""), ("missing", None), ("text", "tomorrow"), ("a number", 5)]),
    "email": OrderedDict([("no at sign", "abc"), ("spaces", "a b@example.com"), ("line break", "a@example.com\nbcc: b@example.com"), ("empty", ""), ("missing", None), ("very long", "a" * 300 + "@example.com")]),
    "id": OrderedDict([("unknown", "no-such-id"), ("path", "../../etc/passwd"), ("quote", "1' OR '1'='1"), ("negative", -1), ("empty", ""), ("missing", None), ("a list", [1])]),
    "bool": OrderedDict([("text", "yes"), ("number", 2), ("missing", None), ("the word false", "false")]),
}
MUST_REFUSE = {"text": {"missing", "a list"}, "number": {"text", "a list", "missing"}, "date": {"not a day", "text", "wrong order", "missing"},
               "email": {"no at sign", "line break", "missing"}, "id": {"unknown", "a list", "missing"}, "bool": {"text", "missing"}}


class BadInput(Exception):
    """The file cannot be used, or the app does not answer."""


class Answer:
    def __init__(self, status, headers, body):
        self.status, self.headers, self.body = status, headers, body

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    @property
    def data(self):
        try:
            return json.loads(self.text)
        except ValueError:
            return None


class App:
    """A small HTTP client that stays on one host and keeps each role's session apart."""

    def __init__(self, base, roles, timeout):
        self.base = urllib.parse.urlsplit(base)
        self.roles, self.timeout = roles, timeout
        self.sessions = {}

    def call(self, role, method, path, body=None, form=None, headers=None):
        out = {"accept": "application/json, text/html;q=0.9, */*;q=0.8", "connection": "close"}
        raw = None
        if form is not None:
            raw, out["content-type"] = urllib.parse.urlencode(form).encode(), "application/x-www-form-urlencoded"
        elif body is not None:
            raw, out["content-type"] = json.dumps(body, ensure_ascii=False).encode(), "application/json"
        if role is not None:
            out.update(self.session(role))
        out.update({k.lower(): str(v) for k, v in (headers or {}).items()})
        port = self.base.port
        make = http.client.HTTPSConnection if self.base.scheme == "https" else http.client.HTTPConnection
        extra = {"context": ssl._create_unverified_context()} if self.base.scheme == "https" and LOCAL.match(self.base.hostname or "") else {}
        line = make(self.base.hostname, port, timeout=self.timeout, **extra)
        try:
            line.request(method, urllib.parse.quote(self.base.path.rstrip("/") + path, safe="/?&=%:@+,;~#!$'()*[]"), body=raw, headers=out)
            reply = line.getresponse()
            return Answer(reply.status, {k.lower(): v for k, v in reply.getheaders() if k.lower() != "set-cookie"} | {"set-cookie": "\n".join(reply.headers.get_all("set-cookie") or [])}, reply.read(LIMIT))
        except (OSError, http.client.HTTPException) as error:
            raise BadInput(f"{method} {path} did not answer ({type(error).__name__}). Is the app running at {self.base.scheme}://{self.base.netloc}?") from None
        finally:
            line.close()

    def session(self, role):
        if role not in self.roles:
            raise BadInput(f"no role named {role!r}. Roles: {', '.join(self.roles) or 'none'}")
        if role in self.sessions:
            return self.sessions[role]
        spec = self.roles[role]
        headers = {k.lower(): str(v) for k, v in spec.get("headers", {}).items()}
        cookies = dict(spec.get("cookies", {}))
        if "login" in spec:
            step = spec["login"]
            answer = self.call(None, step.get("method", "POST"), need(step, "path", "login"), step.get("json"), step.get("form"), step.get("headers"))
            if answer.status >= 400:
                raise BadInput(f"sign-in for {role} answered {answer.status}")
            for row in answer.headers["set-cookie"].split("\n"):
                name, _, value = row.split(";")[0].partition("=")
                if name.strip():
                    cookies[name.strip()] = value.strip()
            if "token" in step:
                headers["authorization"] = "Bearer " + str(dig(answer.data, step["token"], "the sign-in answer"))
        if cookies:
            headers["cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
        self.sessions[role] = headers
        return headers


def need(spec, key, where):
    if not isinstance(spec, dict) or key not in spec:
        raise BadInput(f"{where} needs {key!r}")
    return spec[key]


def dig(data, path, where):
    for part in [p for p in str(path).split(".") if p]:
        if isinstance(data, dict) and part in data:
            data = data[part]
        elif isinstance(data, list) and part.isdigit() and int(part) < len(data):
            data = data[int(part)]
        else:
            raise BadInput(f"{where} has no {path!r}")
    return data


def rows_in(answer, spec, where):
    if answer.data is None:
        raise BadInput(f"{where} answered {answer.status} without JSON")
    rows = dig(answer.data, spec.get("rows", ""), where)
    if not isinstance(rows, list):
        raise BadInput(f"{where}: 'rows' must point to a list")
    return rows


def is_refusal(answer):
    if answer.status in REFUSED:
        return True
    return answer.status in {301, 302, 303, 307, 308} and bool(SIGN_IN.search(answer.headers.get("location", "")))


def as_expected(answer, rule):
    if rule == "allow":
        return 200 <= answer.status < 300
    if rule == "refuse":
        return is_refusal(answer)
    return answer.status in (rule if isinstance(rule, list) else [rule])


def rule_text(rule):
    return rule if isinstance(rule, str) else "/".join(map(str, rule)) if isinstance(rule, list) else str(rule)


def words_for(spec, key, role):
    table = spec.get(key, {})
    return table if isinstance(table, list) else table.get(role, table.get("*", []))


# --- the four probes ----------------------------------------------------------

def access(app, checks, out):
    for index, spec in enumerate(checks, 1):
        path, expect = need(spec, "path", f"access {index}"), need(spec, "expect", f"access {index}")
        method, name = spec.get("method", "GET").upper(), spec.get("name") or f"{spec.get('method', 'GET').upper()} {path}"
        unknown = [r for r in expect if r != "*" and r not in app.roles]
        if unknown:
            raise BadInput(f"access {name!r} names unknown roles: {', '.join(unknown)}")
        for rule in expect.values():
            if not (rule in ("allow", "refuse") or isinstance(rule, int) or isinstance(rule, list) and all(isinstance(r, int) for r in rule)):
                raise BadInput(f"access {name!r}: expect takes allow, refuse, a status, or a list of statuses")
        silent = [r for r in app.roles if r not in expect and "*" not in expect]
        if silent:
            out.look(f"{name}: nothing is expected for {', '.join(silent)}, so they were not tried")
        plan = [(role, expect.get(role, expect.get("*"))) for role in app.roles if role in expect or "*" in expect]
        # Refusals first, while the state is fresh. The others follow in the order of the file.
        plan.sort(key=lambda row: (row[1] != "refuse" and not set(row[1] if isinstance(row[1], list) else [row[1]]) <= REFUSED,
                                   list(expect).index(row[0]) if row[0] in expect else len(expect)))
        cells = []
        for role, rule in plan:
            answer = app.call(role, method, path, spec.get("json"), spec.get("form"), spec.get("headers"))
            cells.append(f"{role} {answer.status}")
            if answer.status >= 500 and rule not in ([answer.status], answer.status):
                out.fail(f"{name}: {role} got a server error {answer.status}")
            elif not as_expected(answer, rule):
                out.fail(f"{name}: {role} got {answer.status}, expected {rule_text(rule)}" + (". The refusal is missing" if rule == "refuse" else ""))
            for word in words_for(spec, "hide", role):
                if str(word) in answer.text:
                    out.fail(f"{name}: the answer for {role} contains {word!r}, which that role must not get")
            for word in words_for(spec, "show", role):
                if str(word) not in answer.text:
                    out.fail(f"{name}: the answer for {role} does not contain {word!r}")
        out.row(f"access  {name}: " + ", ".join(cells))


def race(app, checks, out, salt):
    for index, spec in enumerate(checks, 1):
        name = spec.get("name") or f"race {index}"
        people = spec.get("as", [next(iter(app.roles), None)])
        people = people if isinstance(people, list) else [people]
        calls = spec.get("calls") or [{**{k: spec[k] for k in ("method", "json", "form", "headers") if k in spec}, "path": need(spec, "path", f"race {index}"), "as": who} for who in people]
        if not isinstance(calls, list) or not all(isinstance(c, dict) and "path" in c for c in calls):
            raise BadInput(f"race {name!r}: 'calls' must be a list of objects with 'path'")
        people = [c.get("as", people[0]) for c in calls]
        times = spec.get("times", 10)
        if not isinstance(times, int) or not 2 <= times <= 50:
            raise BadInput(f"race {name!r}: 'times' must be 2 to 50")
        for person in people:
            if person is not None:
                app.session(person)
        gate = threading.Barrier(times)

        def fire(number):
            fill = {"{same}": f"probe-{salt}-{index}", "{each}": f"probe-{salt}-{index}-{number}"}
            one = calls[number % len(calls)]
            raw = json.dumps([one.get("json"), one.get("headers")])
            for mark, value in fill.items():
                raw = raw.replace(mark, value)
            body, headers = json.loads(raw)
            gate.wait(timeout=30)
            return app.call(people[number % len(calls)], one.get("method", "POST").upper(), one["path"], body, one.get("form"), headers)

        with concurrent.futures.ThreadPoolExecutor(times) as pool:
            answers = list(pool.map(fire, range(times)))
        codes = Counter(a.status for a in answers)
        good = sum(n for code, n in codes.items() if 200 <= code < 300)
        out.row(f"race    {name}: {times} at once gave " + ", ".join(f"{n}x {code}" for code, n in sorted(codes.items())))
        if any(code >= 500 for code in codes):
            out.fail(f"{name}: {sum(n for c, n in codes.items() if c >= 500)} of {times} requests ended in a server error")
        if "succeed" in spec and good != spec["succeed"]:
            out.fail(f"{name}: {good} of {times} requests succeeded, expected {spec['succeed']}")
        if "after" in spec:
            after_effect(app, spec["after"], name, people, out)
        else:
            out.look(f"{name}: only the answers were counted. Add 'after' to count the effect")


def after_effect(app, spec, name, people, out):
    answer = app.call(spec.get("as", people[0]), "GET", need(spec, "path", f"after of {name}"))
    if "value" in spec:
        found = dig(answer.data, spec["value"], f"after of {name}")
        if found != need(spec, "equals", f"after of {name}"):
            out.fail(f"{name}: afterwards {spec['value']} is {json.dumps(found, ensure_ascii=False)}, expected {json.dumps(spec['equals'], ensure_ascii=False)}")
        return
    rows = [r for r in rows_in(answer, spec, f"after of {name}") if isinstance(r, dict) and all(r.get(k) == v for k, v in spec.get("where", {}).items())]
    if len(rows) != need(spec, "count", f"after of {name}"):
        out.fail(f"{name}: afterwards there are {len(rows)} matching rows, expected {spec['count']}")


def pages(app, checks, out):
    for index, spec in enumerate(checks, 1):
        path, name = need(spec, "path", f"pages {index}"), spec.get("name") or f"pages {index}"
        if not any(mark in path for mark in ("{page}", "{offset}", "{cursor}")):
            raise BadInput(f"pages {name!r}: the path needs {{page}}, {{offset}}, or {{cursor}}")
        seen, sizes, total, cursor, number = [], [], None, "", spec.get("start", 1)
        ended = grows = False
        for step in range(300):
            offset = step * spec.get("size", sizes[0] if sizes else 0)
            url = path.replace("{page}", str(number + step)).replace("{offset}", str(offset)).replace("{cursor}", urllib.parse.quote(str(cursor), safe=""))
            answer = app.call(spec.get("as", next(iter(app.roles), None)), "GET", url)
            if answer.status >= 400:
                if step and answer.status in {400, 404, 416}:
                    ended = True
                else:
                    out.fail(f"{name}: {url} answered {answer.status}")
                break
            rows = rows_in(answer, spec, name)
            total = dig(answer.data, spec["total"], name) if "total" in spec else total
            fresh = [r.get(spec.get("id", "id")) if isinstance(r, dict) else r for r in rows]
            if step and sizes[-1] and len(fresh) >= sizes[-1] and fresh[:sizes[-1]] == seen and (len(fresh) > sizes[-1] or grows):
                grows = True  # "Show more" lists send the earlier rows again.
                if len(fresh) == len(seen):
                    ended = True
                    break
                seen, sizes = fresh, sizes + [len(fresh)]
                continue
            if rows and seen and fresh == seen[-len(fresh):] and len(fresh) == sizes[-1]:
                out.fail(f"{name}: page {number + step} repeats the page before it, so later rows cannot be reached")
                break
            seen, sizes = seen + fresh, sizes + [len(rows)]
            cursor = dig(answer.data, spec["next"], name) if "next" in spec and isinstance(answer.data, dict) and spec["next"] in answer.data else None
            if not rows or "{cursor}" in path and not cursor:
                ended = True
                break
        if not ended and len(sizes) >= 300:
            out.look(f"{name}: stopped after 300 pages")
        twice = [str(k) for k, n in Counter(map(str, seen)).items() if n > 1]
        out.row(f"pages   {name}: {len(seen)} rows on {len([s for s in sizes if s])} pages" + (", each with the rows before it" if grows else "") + (f", total says {total}" if total is not None else ""))
        if twice:
            out.fail(f"{name}: rows shown on more than one page: {', '.join(twice[:6])}. Sort by a unique last key")
        if total is not None and total != len(set(map(str, seen))):
            out.fail(f"{name}: the pages hold {len(set(map(str, seen)))} different rows, but the total says {total}")
        lost = [str(i) for i in spec.get("has", []) if str(i) not in set(map(str, seen))]
        if lost:
            out.fail(f"{name}: not on any page: {', '.join(lost[:6])}")


def put(body, field, value):
    parts, copy = field.split("."), json.loads(json.dumps(body))
    spot = copy
    for part in parts[:-1]:
        spot = spot.setdefault(part, {})
    if value is None:
        spot.pop(parts[-1], None)
    else:
        spot[parts[-1]] = value
    return copy


def inputs(app, checks, out):
    for index, spec in enumerate(checks, 1):
        path, name, base = need(spec, "path", f"inputs {index}"), spec.get("name") or f"inputs {index}", need(spec, "json", f"inputs {index}")
        role, method = spec.get("as", next(iter(app.roles), None)), spec.get("method", "POST").upper()
        first = app.call(role, method, path, base)
        if not 200 <= first.status < 300:
            out.look(f"{name}: the plain example was refused with {first.status}, so the refusals below prove little")
        tally = Counter()
        for field, kind in need(spec, "fields", f"inputs {index}").items():
            if kind not in VALUES:
                raise BadInput(f"inputs {name!r}: {field} must be one of {', '.join(VALUES)}")
            taken = []
            for label, value in VALUES[kind].items():
                answer = app.call(role, method, path, put(base, field, value))
                tally[answer.status] += 1
                if answer.status >= 500:
                    out.fail(f"{name}: {field} with {label} ended in a server error {answer.status}")
                elif 200 <= answer.status < 300:
                    taken.append((label, label in MUST_REFUSE[kind]))
            wrong = [label for label, bad in taken if bad]
            if wrong and field not in spec.get("optional", []):
                out.look(f"{name}: {field} accepted {', '.join(wrong)}. Refuse it, unless the rule allows it")
            rest = [label for label, bad in taken if not bad]
            if rest:
                out.row(f"inputs  {name}: {field} also accepted {', '.join(rest)}")
        out.row(f"inputs  {name}: " + ", ".join(f"{n}x {code}" for code, n in sorted(tally.items())))


class Report:
    def __init__(self):
        self.fails, self.looks, self.rows = [], [], []

    def fail(self, text):
        self.fails.append(text)

    def look(self, text):
        self.looks.append(text)

    def row(self, text):
        self.rows.append(text)


def uncovered(repo, checks, base_path):
    """API routes in the code that no access check calls."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import scout
    root = Path(repo).expanduser().resolve()
    if not root.is_dir():
        raise BadInput(f"not a folder: {repo}")
    files, _, _ = scout.walk(root)
    sources, _ = scout.load_sources(root, files)
    known = OrderedDict((label, where) for src in sources if src.ext in scout.CODE and not src.is_test for label, where in scout.code_routes(src)
                        if re.match(r"(GET|POST|PUT|PATCH|DELETE|ALL) /|/api\b", label))
    out = []
    for label, where in known.items():
        verb, path = label.split(" ", 1) if " " in label else ("ALL", label)
        shape = re.compile("^" + re.sub(r":\w+|\\\{\w+\\\}|<[^>]+>|\\\[\w+\\\]", "[^/]+", re.escape(path).replace("\\:", ":").replace("\\<", "<").replace("\\>", ">")) + "$")
        if not any((verb == "ALL" or c.get("method", "GET").upper() == verb) and shape.match(str(c.get("path", "")).split("?")[0]) for c in checks if isinstance(c, dict)):
            out.append(f"{label} ({where})")
    return out


def load(name):
    try:
        text = sys.stdin.read() if name == "-" else Path(name).read_text("utf-8-sig")
        spec = json.loads(text)
    except (OSError, ValueError) as error:
        raise BadInput(f"cannot read {name}: {error}") from None
    if not isinstance(spec, dict) or "base" not in spec:
        raise BadInput("the file must be an object with 'base'. See --help")
    unknown = set(spec) - {"base", "roles", "access", "race", "pages", "inputs"}
    if unknown:
        raise BadInput(f"unknown parts: {', '.join(sorted(unknown))}")
    if not isinstance(spec.get("roles", {}), dict) or not all(isinstance(v, dict) for v in spec.get("roles", {}).values()):
        raise BadInput("'roles' must be an object of objects")
    for part in ("access", "race", "pages", "inputs"):
        if not isinstance(spec.get(part, []), list) or not all(isinstance(v, dict) for v in spec.get(part, [])):
            raise BadInput(f"{part!r} must be a list of objects")
    if not any(spec.get(part) for part in ("access", "race", "pages", "inputs")):
        raise BadInput("nothing to do. Add access, race, pages, or inputs")
    return spec


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", help="JSON file, or - for standard input. Keep it outside the project")
    parser.add_argument("--only", choices=("access", "race", "pages", "inputs"), help="run one part")
    parser.add_argument("--repo", metavar="DIR", help="also list routes in this code that no access check covers")
    parser.add_argument("--allow-host", metavar="NAME", help="a test host that the user named, when the app is not on this computer")
    parser.add_argument("--timeout", type=float, default=15, metavar="S", help="seconds per request (default 15)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = Report()
    try:
        spec = load(args.file)
        base = urllib.parse.urlsplit(str(spec["base"]))
        if base.scheme not in {"http", "https"} or not base.hostname:
            raise BadInput("'base' must look like http://localhost:3000")
        if not LOCAL.match(base.hostname) and base.hostname != args.allow_host:
            raise BadInput(f"{base.hostname} is not this computer. Pass --allow-host {base.hostname} only if the user named it as a test host")
        app = App(spec["base"], spec.get("roles", {}), args.timeout)
        salt = format(abs(hash((args.file, id(app)))) % 10 ** 8, "08d")
        for part, run in (("access", access), ("pages", pages), ("race", lambda a, c, o: race(a, c, o, salt)), ("inputs", inputs)):
            if spec.get(part) and args.only in (None, part):
                run(app, spec[part], out)
        missing = uncovered(args.repo, spec.get("access", []), base.path) if args.repo else []
        if missing:
            out.look(f"{len(missing)} routes have no access check: {', '.join(missing[:8])}" + (f" +{len(missing) - 8} more" if len(missing) > 8 else ""))
    except BadInput as error:
        for row in out.rows:
            print(row)
        print(f"probe: {error}", file=sys.stderr)
        return 2
    except Exception as error:  # Exit 1 means findings, so a failure must not use it.
        print(f"probe: could not finish ({type(error).__name__}: {str(error)[:200]})", file=sys.stderr)
        return 2
    for word, rows in (("", out.rows), ("FAIL  ", out.fails[:60]), ("LOOK  ", out.looks[:20])):
        for row in rows:
            print(word + "".join(ch if ch.isprintable() else "?" for ch in row)[:400])
    print(f"{len(out.fails)} problems, {len(out.looks)} to look at.")
    return 1 if out.fails else 0


if __name__ == "__main__":
    sys.exit(main())
