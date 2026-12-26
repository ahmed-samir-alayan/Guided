"""Behavior tests for scripts/reconcile.py."""

import json
import unittest

from helpers import TempRepo, run

TICKETS = [{"id": f"T-{i}", "teamId": "A" if i < 4 else "B", "status": "open" if i < 6 else "closed", "overdue": i < 2}
           for i in range(10)]
TEAMS = [{"id": "A", "resolved": 1, "eligible": 2}, {"id": "B", "resolved": 9, "eligible": 10}]


class ReconcileCase(TempRepo):
    def check(self, data, checks=None, ignore=None):
        self.write({"data.json": json.dumps(data, ensure_ascii=False)})
        args = [self.root / "data.json"]
        if checks is not None or ignore is not None:
            self.write({"rules.json": json.dumps({"checks": checks or [], "ignore": ignore or []})})
            args += ["--rules", self.root / "rules.json"]
        return run("reconcile.py", *args)

    def assertClean(self, done):
        self.assertEqual((done.returncode, done.stderr), (0, ""), done.stdout)
        self.assertNotIn("FAIL", done.stdout)

    def assertFinds(self, done, *texts):
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        for text in texts:
            self.assertIn(text, done.stdout)

    def assertBad(self, done, *texts):
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertNotIn("Traceback", done.stderr)
        for text in texts:
            self.assertIn(text, done.stderr)


class Automatic(ReconcileCase):
    def test_consistent_data_passes_and_says_rules_are_missing(self):
        done = self.check({"teams": TEAMS, "tickets": TICKETS})
        self.assertClean(done)
        self.assertIn("0 problems. Checked 2 lists automatically and 0 rules.", done.stdout)
        self.assertIn("totals and rates were not compared", done.stdout)

    def test_repeated_id(self):
        self.assertFinds(self.check({"tickets": TICKETS + [TICKETS[0]]}), 'repeated ID in tickets: "T-0"')

    def test_same_id_in_separate_child_lists_is_fine(self):
        data = {"orders": [{"id": "o1", "lines": [{"id": 1}]}, {"id": "o2", "lines": [{"id": 1}]}]}
        self.assertClean(self.check(data))

    def test_broken_link_and_null_link(self):
        data = {"teams": TEAMS, "tickets": [{"id": "1x", "teamId": "Z"}, {"id": "2x", "teamId": None}]}
        done = self.check(data)
        self.assertFinds(done, 'broken link tickets.teamId: no team with ID "Z"')
        self.assertNotIn("null", done.stdout)

    def test_link_names_and_plurals(self):
        data = {"categories": [{"id": 1}], "boxes": [{"id": 1}],
                "items": [{"id": 9, "category_id": 1, "boxIds": [1, 2]}, {"id": 8, "categoryId": 3}]}
        self.assertFinds(self.check(data), "items.boxIds: no box with ID 2", "items.categoryId: no category with ID 3")

    def test_unknown_link_target_is_a_look_not_a_failure(self):
        done = self.check({"tickets": [{"id": "a", "ownerId": "u1"}]})
        self.assertClean(done)
        self.assertIn("LOOK  links not checked, no matching list was found: tickets.ownerId", done.stdout)

    def test_one_record_two_values(self):
        data = {"tickets": TICKETS, "recentTickets": [{"id": "T-0", "status": "closed"}]}
        self.assertFinds(self.check(data), 'one record, two values for status: "T-0" is "open" in tickets and "closed" in recentTickets')

    def test_same_id_in_unrelated_lists_only_asks_for_a_look(self):
        data = {"users": [{"id": "u1", "name": "Mona"}], "badges": [{"id": "u1", "name": "Gold"}]}
        done = self.check(data)
        self.assertClean(done)
        self.assertIn("LOOK  one record, two values for name", done.stdout)

    def test_same_list_in_two_periods_only_asks_for_a_look(self):
        done = self.check({"march": {"teams": [{"id": "A", "done": 1}]}, "april": {"teams": [{"id": "A", "done": 0}]}})
        self.assertClean(done)
        self.assertIn("LOOK  one record, two values for done", done.stdout)

    def test_ignore_list(self):
        self.assertClean(self.check({"events": [{"id": 1}, {"id": 1}]}, ignore=["events.id"]))

    def test_arabic_text_stays_readable(self):
        data = {"tickets": [{"id": "ط-1", "status": "مفتوح"}], "openTickets": [{"id": "ط-1", "status": "مغلق"}]}
        self.assertFinds(self.check(data), "مفتوح", "مغلق")

    def test_no_lists(self):
        self.assertIn("nothing was compared", self.check({"a": 1}).stdout)


class Rules(ReconcileCase):
    def data(self, **summary):
        return {"teams": TEAMS, "tickets": TICKETS, "summary": summary,
                "chart": [{"name": "open", "n": 6}, {"name": "closed", "n": 4}]}

    def test_count_with_filter(self):
        rule = [{"check": "count", "rows": "tickets", "where": {"status": "open"}, "equals": "summary.open"}]
        self.assertClean(self.check(self.data(open=6), rule))
        self.assertFinds(self.check(self.data(open=7), rule), "the rows give 6, but summary.open shows 7")

    def test_a_count_must_match_exactly(self):
        rule = [{"check": "count", "rows": "tickets", "equals": "summary.n"}]
        self.assertFinds(self.check(self.data(n=10.4), rule), "shows 10.4")

    def test_count_by_group_against_a_chart(self):
        rule = [{"check": "count", "rows": "tickets", "by": "status", "equals": "chart", "key": "name", "value": "n"}]
        self.assertClean(self.check(self.data(), rule))
        data = self.data()
        data["chart"] = [{"name": "open", "n": 5}, {"name": "late", "n": 2}]
        self.assertFinds(self.check(data, rule), "'open' the rows give 6, but chart shows 5",
                         "'closed' the rows give 4, but chart shows null", "'late' the rows give 0, but chart shows 2")

    def test_sum_and_formatted_numbers(self):
        rule = [{"check": "sum", "rows": "teams", "field": "eligible", "equals": "summary.total"}]
        self.assertClean(self.check(self.data(total="12"), rule))
        self.assertFinds(self.check(self.data(total="1,200"), rule), "the rows give 12")

    def test_float_sums_do_not_fail_on_rounding_noise(self):
        rule = [{"check": "sum", "rows": "x", "field": "v", "equals": 0.3}]
        self.assertClean(self.check({"x": [{"v": 0.1}, {"v": 0.2}]}, rule))

    def test_rate_uses_totals_and_names_the_averaging_mistake(self):
        rule = [{"check": "ratio", "rows": "teams", "num": "resolved", "den": "eligible", "equals": "summary.rate"}]
        for shown in (83.3, 83, "83.3%", 83.33):
            self.assertClean(self.check(self.data(rate=shown), rule))
        self.assertFinds(self.check(self.data(rate=70), rule), "83.3333 (10/12)", "average of the row rates")
        self.assertFinds(self.check(self.data(rate=0.833), rule), "scale looks wrong")
        self.assertFinds(self.check(self.data(rate=83.4), rule), "shows 83.4")

    def test_rate_from_filters_as_fraction(self):
        rule = [{"check": "ratio", "rows": "tickets", "num": {"status": "closed"}, "equals": "summary.share", "as": "fraction"}]
        self.assertClean(self.check(self.data(share=0.4), rule))
        self.assertFinds(self.check(self.data(share=0), rule), "the rate is 0.4 (4/10)")

    def test_empty_denominator_must_not_show_a_number(self):
        rule = [{"check": "ratio", "rows": "teams", "num": "resolved", "den": "eligible", "equals": "rate"}]
        empty = {"teams": [{"id": "C", "resolved": 0, "eligible": 0}]}
        self.assertClean(self.check(dict(empty, rate=None), rule))
        self.assertClean(self.check(dict(empty, rate="No data"), rule))
        self.assertFinds(self.check(dict(empty, rate=0), rule), "nothing is eligible", "Show 'no data' instead")

    def test_subset(self):
        rule = [{"check": "subset", "rows": "tickets", "where": {"overdue": True}, "within": {"status": "open"}}]
        self.assertClean(self.check(self.data(), rule))
        bad = [dict(TICKETS[9], overdue=True), *TICKETS[:9]]
        self.assertFinds(self.check({"teams": TEAMS, "tickets": bad}, rule), "1 rows match", '"T-9"')

    def test_values_and_comparisons(self):
        rules = [{"check": "values", "rows": "tickets", "field": "status", "allowed": ["open", "closed"]},
                 {"check": "values", "rows": "teams", "field": "eligible", "allowed": {"gte": 0, "lte": 10}}]
        self.assertClean(self.check(self.data(), rules))
        rules[0]["allowed"] = ["open"]
        self.assertFinds(self.check(self.data(), rules), '"closed" ×4')

    def test_same(self):
        self.assertClean(self.check(self.data(total=10, header=10), [{"check": "same", "values": ["summary.total", "summary.header", 10]}]))
        self.assertFinds(self.check(self.data(total=10, header=12), [{"check": "same", "values": ["summary.total", "summary.header"]}]),
                         "summary.total = 10, summary.header = 12")


class Inputs(ReconcileCase):
    def test_folder_uses_file_names_as_paths(self):
        self.write({"mock/tickets.json": json.dumps(TICKETS), "mock/teams.json": json.dumps(TEAMS), "mock/summary.json": '{"n": 9}',
                    "rules.json": '{"checks": [{"check": "count", "rows": "tickets", "equals": "summary.n"}]}'})
        self.assertFinds(run("reconcile.py", self.root / "mock", "--rules", self.root / "rules.json"), "the rows give 10, but summary.n shows 9")

    def test_standard_input(self):
        done = run("reconcile.py", "-", stdin=json.dumps({"teams": [{"id": 1}, {"id": 1}]}))
        self.assertFinds(done, "repeated ID in teams: 1")

    def test_bad_inputs_exit_2_with_a_reason(self):
        self.assertBad(run("reconcile.py", self.root / "none.json"), "cannot read")
        self.assertBad(run("reconcile.py", self.root), "no .json files", "Dump a code module")
        self.assertBad(run("reconcile.py", "-", stdin="{nope"), "standard input")
        self.assertBad(run("reconcile.py", "-", stdin='{"a": NaN}'), "not a JSON number")
        self.assertBad(run("reconcile.py", "-", stdin='{"a": 1, "a": 2}'), "appears twice")

    def test_bad_rules_name_the_problem(self):
        data = {"tickets": TICKETS, "summary": {"open": 6}}
        for rule, text in (
            ({"check": "total"}, "one of: count"),
            ({"check": "count", "rows": "ticket", "equals": 1}, "The top level has: tickets, summary"),
            ({"check": "count", "rows": "summary.open", "equals": 1}, "must be a list of objects"),
            ({"check": "count", "rows": "tickets"}, "needs 'equals'"),
            ({"check": "count", "rows": "tickets", "where": {"state": "open"}, "equals": 6}, "no row has the field 'state'"),
            ({"check": "count", "rows": "tickets", "where": {"status": {"like": "o"}}, "equals": 6}, "unknown comparison"),
            ({"check": "sum", "rows": "tickets", "field": "status", "equals": 6}, "has no number in 'status'"),
            ({"check": "ratio", "rows": "tickets", "num": {"status": "open"}, "equals": 60, "as": "x"}, "percent or fraction"),
            ({"check": "same", "values": ["summary.open"]}, "two or more"),
        ):
            with self.subTest(rule=rule):
                self.assertBad(self.check(data, [rule]), text)

    def test_wrong_types_in_rules_exit_2_with_a_reason(self):
        data = {"teams": TEAMS, "tickets": TICKETS, "chart": [{"name": "open", "n": 6}]}
        rate = {"check": "ratio", "rows": "teams", "num": "resolved", "den": "eligible", "equals": 83}
        for rule, text in (
            ({"check": [1]}, "one of: count"),
            ({"check": "sum", "rows": "teams", "field": [1], "equals": 1}, "'field' must be text"),
            ({"check": "values", "rows": "teams", "field": {}, "allowed": [1]}, "'field' must be text"),
            ({"check": "count", "rows": "tickets", "by": [1], "equals": "chart", "key": "name", "value": "n"}, "'by' must be text"),
            ({"check": "count", "rows": "tickets", "by": "status", "equals": "chart", "key": [1], "value": "n"}, "'key' must be text"),
            (dict(rate, tolerance="a little"), "'tolerance' must be a number"),
            (dict(rate, tolerance=True), "'tolerance' must be a number"),
            (dict(rate, tolerance=-1), "'tolerance' must be a number"),
            (dict(rate, **{"as": [1]}), "'as' must be text"),
        ):
            with self.subTest(rule=rule):
                self.assertBad(self.check(data, [rule]), text)
        for ignore in (5, "events.id", [1]):
            with self.subTest(ignore=ignore):
                self.write({"rules.json": json.dumps({"ignore": ignore})})
                self.assertBad(run("reconcile.py", self.root / "data.json", "--rules", self.root / "rules.json"), "'ignore' must be a list")

    def test_an_unexpected_failure_is_not_reported_as_a_finding(self):
        rule = {"check": "ratio", "rows": "x", "num": "n", "den": "d", "equals": 1}
        self.assertBad(self.check({"x": [{"n": 10 ** 400, "d": 3}]}, [rule]), "could not finish")

    def test_never_writes(self):
        self.write({"d.json": json.dumps({"teams": TEAMS})})
        before = self.snapshot()
        run("reconcile.py", self.root / "d.json")
        self.assertEqual(self.snapshot(), before)

    def test_long_reports_are_capped(self):
        data = {"teams": TEAMS, **{f"list{i}": [{"id": 1}, {"id": 1}] for i in range(60)}}
        done = self.check(data)
        self.assertFinds(done, "+20 more", "60 problems")
        self.assertLess(len(done.stdout.splitlines()), 50)

    def test_help_shows_the_rule_format(self):
        done = run("reconcile.py", "--help")
        self.assertEqual(done.returncode, 0)
        self.assertIn('"check": "ratio"', done.stdout)


if __name__ == "__main__":
    unittest.main()
