"""Behavior tests for scripts/probe.py against a good server and a leaky one."""

import copy
import json

from claims_server import serve
from helpers import TempRepo, run

ROLES = {"sara": {"headers": {"x-user": "sara"}}, "omar": {"cookies": {"sid": "omar"}},
         "laila": {"login": {"path": "/login", "form": {"user": "laila"}, "token": "data.token"}}, "visitor": {}}
DECIDE = {"name": "decide", "method": "POST", "path": "/api/claims/C-1/decision", "json": {"decision": "approved"}, "expect": {"omar": "allow", "laila": 409, "*": "refuse"}}
EXPORT = {"name": "export", "path": "/api/claims.csv", "expect": {"omar": 200, "laila": 200, "*": "refuse"}, "hide": {"omar": ["salary"]}, "show": {"omar": ["C-1"]}}
RACE = {"name": "two approvers", "as": ["omar", "laila"], "times": 10, "path": "/api/claims/C-2/decision", "json": {"decision": "approved"}, "succeed": 1,
        "after": {"path": "/api/history", "rows": "items", "where": {"id": "C-2"}, "count": 1}}
PAGES = {"name": "claims", "as": "omar", "path": "/api/claims?page={page}", "rows": "items", "total": "total", "has": ["C-23"]}
INPUTS = {"name": "new claim", "as": "sara", "path": "/api/claims", "json": {"title": "Taxi", "amount": 10}, "fields": {"title": "text", "amount": "number"}}


class ProbeCase(TempRepo):
    leaky = False

    def setUp(self):
        super().setUp()
        self.server, self.base = serve(self.leaky)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def probe(self, *args, code=None, **parts):
        done = run("probe.py", "-", *args, stdin=json.dumps({"base": self.base, "roles": ROLES, **parts}))
        self.assertNotIn("Traceback", done.stderr)
        if code is not None:
            self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done


class GoodServer(ProbeCase):
    def test_everything_passes(self):
        done = self.probe(access=[DECIDE, EXPORT], race=[RACE], pages=[PAGES], inputs=[INPUTS], code=0)
        self.assertIn("decide: sara 403, visitor 401, omar 200, laila 409", done.stdout)
        self.assertIn("10 at once gave 1x 200, 9x 409", done.stdout)
        self.assertIn("23 rows on 3 pages, total says 23", done.stdout)
        self.assertIn("0 problems, 0 to look at", done.stdout)

    def test_a_redirect_to_sign_in_is_a_refusal(self):
        self.probe(access=[{"path": "/admin", "expect": {"visitor": "refuse", "omar": "allow"}}], code=0)

    def test_untried_roles_and_wrong_expectations_are_named(self):
        done = self.probe(access=[{"name": "admin", "path": "/admin", "expect": {"visitor": "allow"}}], code=1)
        self.assertIn("nothing is expected for sara, omar, laila", done.stdout)
        self.assertIn("visitor got 302, expected allow", done.stdout)

    def test_a_missing_row_and_a_wrong_total(self):
        done = self.probe(pages=[{**PAGES, "has": ["C-23", "C-99"]}], code=1)
        self.assertIn("not on any page: C-99", done.stdout)

    def test_routes_without_a_check(self):
        self.write({"server.js": "app.get('/api/claims', h)\napp.post('/api/claims/:id/decision', h)\napp.delete('/api/claims/:id', h)\n"})
        done = self.probe("--repo", self.root, access=[DECIDE], code=0)
        self.assertIn("2 routes have no access check: GET /api/claims (server.js:1), DELETE /api/claims/:id (server.js:3)", done.stdout)

    def test_only_runs_one_part(self):
        done = self.probe("--only", "pages", access=[DECIDE], pages=[PAGES], code=0)
        self.assertNotIn("decide", done.stdout)

    def test_two_different_actions_at_once(self):
        calls = [{"as": "omar", "path": "/api/claims/C-4/decision", "json": {}}, {"as": "laila", "path": "/api/claims/C-4/decision", "json": {}}, {"as": "sara", "path": "/api/claims/C-4/decision", "json": {}}]
        done = self.probe(race=[{"name": "mixed", "calls": calls, "times": 6, "succeed": 1}], code=0)
        self.assertIn("6 at once gave 1x 200, 2x 403, 3x 409", done.stdout)

    def test_a_show_more_list_that_grows(self):
        done = self.probe(pages=[{**PAGES, "path": "/api/claims?upto={page}"}], code=0)
        self.assertIn("23 rows on 3 pages, each with the rows before it, total says 23", done.stdout)

    def test_rows_that_repeat_between_pages(self):
        done = self.probe(pages=[{**PAGES, "path": "/api/claims?overlap={page}"}], code=1)
        self.assertIn("rows shown on more than one page: C-10", done.stdout)

    def test_values_after_a_race(self):
        spec = {**RACE, "path": "/api/claims/C-3/decision", "after": {"path": "/api/history", "value": "items.0.by", "equals": "nobody"}}
        self.assertIn('afterwards items.0.by is', self.probe(race=[spec], code=1).stdout)

    def test_credentials_are_never_printed(self):
        roles = {"sara": {"headers": {"x-user": "sara", "authorization": "Bearer very-private-value"}}}
        done = run("probe.py", "-", stdin=json.dumps({"base": self.base, "roles": roles, "access": [{"path": "/nope", "expect": {"sara": "allow"}}]}))
        self.assertNotIn("very-private-value", done.stdout + done.stderr)


class LeakyServer(ProbeCase):
    leaky = True

    def test_leaks_in_the_export(self):
        done = self.probe(access=[EXPORT], code=1)
        self.assertIn("sara got 200, expected refuse. The refusal is missing", done.stdout)
        self.assertIn("the answer for omar contains 'salary'", done.stdout)

    def test_a_check_then_write_race(self):
        done = self.probe(race=[RACE], code=1)
        self.assertRegex(done.stdout, r"([2-9]|10) of 10 requests succeeded, expected 1")
        self.assertRegex(done.stdout, r"there are ([2-9]|10) matching rows, expected 1")

    def test_rows_that_no_page_shows(self):
        done = self.probe(pages=[PAGES], code=1)
        self.assertIn("repeats the page before it", done.stdout)
        self.assertIn("the pages hold 20 different rows, but the total says 23", done.stdout)
        self.assertIn("not on any page: C-23", done.stdout)

    def test_server_errors_and_accepted_nonsense(self):
        done = self.probe(inputs=[INPUTS], code=1)
        self.assertIn("title with missing ended in a server error 500", done.stdout)
        self.assertIn("title accepted a list", done.stdout)


class Refusals(ProbeCase):
    def test_it_calls_only_this_computer(self):
        for base in ("https://example.com", "http://localhost.example.com", "http://127.0.0.1.example.com", "ftp://localhost", "http://10.0.0.5"):
            done = run("probe.py", "-", stdin=json.dumps({"base": base, "access": [{"path": "/", "expect": {}}]}))
            self.assertEqual(done.returncode, 2, base)

    def test_bad_input_exits_2(self):
        spec = {"base": self.base, "roles": ROLES}
        cases = [({}, "with 'base'"), (spec, "nothing to do"), ({**spec, "acces": []}, "unknown parts"), ({**spec, "access": [{"expect": {}}]}, "needs 'path'"),
                 ({**spec, "access": [{"path": "/", "expect": {"nobody": 200}}]}, "unknown roles"), ({**spec, "access": [{"path": "/", "expect": {"sara": "maybe"}}]}, "expect takes"),
                 ({**spec, "pages": [{"path": "/api/claims"}]}, "{page}"), ({**spec, "race": [{"path": "/", "times": 500}]}, "2 to 50"),
                 ({**spec, "inputs": [{"path": "/api/claims", "json": {}, "fields": {"a": "colour"}}]}, "must be one of"),
                 ({**spec, "pages": [{"as": "omar", "path": "/api/claims?page={page}", "rows": "rows"}]}, "has no 'rows'")]
        for data, says in cases:
            done = run("probe.py", "-", stdin=json.dumps(copy.deepcopy(data)))
            self.assertEqual(done.returncode, 2, says)
            self.assertIn(says, done.stderr)
        self.assertEqual(run("probe.py", "-", stdin="{").returncode, 2)

    def test_an_app_that_is_not_running(self):
        done = run("probe.py", "-", stdin=json.dumps({"base": "http://127.0.0.1:9", "access": [{"path": "/", "expect": {"*": 200}}], "roles": {"a": {}}}))
        self.assertEqual(done.returncode, 2)
        self.assertIn("Is the app running", done.stderr)

    def test_help(self):
        self.assertIn('"race"', run("probe.py", "--help").stdout)


if __name__ == "__main__":
    import unittest
    unittest.main()
