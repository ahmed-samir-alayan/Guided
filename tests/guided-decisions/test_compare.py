"""Tests for skills/guided-decisions/scripts/compare.py.

Run from the repository root: python3 -m unittest discover -s tests/guided-decisions
"""

from fractions import Fraction
import contextlib
import copy
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "guided-decisions" / "scripts"
SCRIPT = SCRIPTS / "compare.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import compare  # noqa: E402
from comparelib.finding import analyze  # noqa: E402
from comparelib.reading import InputError, build_model, parse_json  # noqa: E402

EXAMPLE = (compare.EXAMPLES / "compare.json").read_text(encoding="utf-8")


def run(data, *flags):
    text = data if isinstance(data, str) else json.dumps(data)
    return subprocess.run([sys.executable, "-I", str(SCRIPT), "-", *flags], input=text,
                          capture_output=True, text=True, timeout=30, check=False)


def report(data):
    done = run(data, "--json")
    if done.returncode == 2:
        raise AssertionError(done.stderr)
    return {**json.loads(done.stdout), "exit": done.returncode}


def base_case():
    """A is 100 fixed. B is 20 plus 2 for each part. They meet at 40 parts."""
    return {
        "decision": "Buy or make a jig",
        "goal": {"measure": "cost", "want": "lowest"},
        "inputs": {"parts": {"unit": "part", "base": 30, "whole": True},
                   "fixed": {"unit": "USD"}, "each": {"unit": "USD/part"}},
        "measures": {"cost": {"unit": "USD", "formula": "fixed + each * parts"},
                     "days": {"unit": "day", "max": 10}, "safe": {"must": True}},
        "options": {"A": {"fixed": 100, "each": 0, "days": 5, "safe": True},
                    "B": {"fixed": 20, "each": 2, "days": 8, "safe": True}},
    }


def changed(path, value):
    data = copy.deepcopy(base_case())
    spot = data
    for step in path[:-1]:
        spot = spot[step]
    spot[path[-1]] = value
    return data


def flip_of(result, name, direction="up"):
    return next((f for f in result["flips"] if f["input"] == name and f["direction"] == direction), None)


class Ranking(unittest.TestCase):
    def test_picks_lowest_and_reports_margin(self):
        result = report(base_case())
        self.assertEqual(result["pick"], ["B"])
        self.assertEqual(result["options"]["B"]["measures"]["cost"], 80)
        self.assertTrue(result["settled"])
        self.assertEqual(result["exit"], 0)
        self.assertIn("Margin: 20 USD (20%) better than A", run(base_case()).stdout)

    def test_highest_goal(self):
        self.assertEqual(report(changed(["goal", "want"], "highest"))["pick"], ["A"])

    def test_hard_requirement_beats_a_better_goal(self):
        result = report(changed(["options", "B", "days"], 11))
        self.assertEqual(result["pick"], ["A"])
        self.assertEqual(result["options"]["B"]["result"], "fails: days")
        self.assertEqual(result["requirement_costs"], [{"requirement": "days max", "to": ["B"], "better_by": 20}])

    def test_limit_is_inclusive(self):
        self.assertEqual(report(changed(["options", "B", "days"], 10))["pick"], ["B"])

    def test_must_false(self):
        data = changed(["measures", "safe"], {"must": False})
        data["options"]["A"]["safe"] = False
        self.assertEqual(report(data)["pick"], ["A"])

    def test_no_option_passes(self):
        data = base_case()
        data["options"]["A"]["days"] = data["options"]["B"]["days"] = 20
        result = report(data)
        self.assertEqual((result["pick"], result["exit"]), ([], 1))
        self.assertIn("no option is proven to pass", result["why_not_settled"][0])
        self.assertEqual(result["requirement_costs"][0]["to"], ["B"])

    def test_tie_is_reported_as_a_tie(self):
        result = report(changed(["inputs", "parts", "base"], 40))
        self.assertEqual((sorted(result["pick"]), result["exit"]), (["A", "B"], 1))

    def test_limit_can_be_a_named_input(self):
        data = base_case()
        data["inputs"]["budget"] = {"unit": "USD", "base": 90}
        data["measures"]["cost"]["max"] = "budget"
        result = report(data)
        self.assertEqual(result["options"]["A"]["result"], "fails: cost")
        self.assertEqual(flip_of(result, "budget", "down")["at"], 80)

    def test_decimals_are_exact(self):
        data = changed(["options", "A", "fixed"], 0.3)
        data["options"]["B"].update({"fixed": 0.1, "each": 0.2})
        data["inputs"]["parts"]["base"] = 1
        self.assertEqual(sorted(report(data)["pick"]), ["A", "B"])  # 0.1 + 0.2 equals 0.3 here


class Flips(unittest.TestCase):
    def test_whole_input_flips_at_the_first_whole_value(self):
        found = flip_of(report(base_case()), "parts")
        self.assertEqual((found["at"], found["to"], found["exact"]), (41, ["A"], True))
        self.assertIn("At 41 part or more, 36.7% up (tie at 40) -> A", run(base_case()).stdout)

    def test_whole_input_rounds_past_a_fractional_break_even(self):
        self.assertEqual(flip_of(report(changed(["options", "B", "fixed"], 21)), "parts")["at"], 40)  # 39.5

    def test_continuous_input_gives_the_break_even(self):
        data = base_case()
        del data["inputs"]["parts"]["whole"]
        found = flip_of(report(data), "parts")
        self.assertEqual((found["at"], found["inclusive"]), (40, False))

    def test_option_value_flip(self):
        self.assertAlmostEqual(flip_of(report(base_case()), "each of B")["at"], 80 / 30)

    def test_limit_flip_when_a_cheaper_option_fails(self):
        found = flip_of(report(changed(["options", "B", "days"], 14)), "days max")
        self.assertEqual((found["at"], found["inclusive"], found["to"]), (14, True, ["B"]))

    def test_range_that_holds_the_flip_is_not_settled(self):
        data = changed(["inputs", "parts"], {"unit": "part", "base": 30, "low": 20, "high": 50, "whole": True})
        result = report(data)
        self.assertEqual((result["settled"], result["exit"]), (False, 1))
        self.assertEqual(result["combinations"], {"checked": 2, "leads": 1, "fails": 0, "pick_spread": [60, 120]})

    def test_range_that_misses_the_flip_is_settled(self):
        data = changed(["inputs", "parts"], {"unit": "part", "base": 30, "low": 20, "high": 35, "whole": True})
        self.assertTrue(report(data)["settled"])

    def test_two_ranges_that_flip_only_together(self):
        data = changed(["inputs", "parts"], {"unit": "part", "base": 30, "low": 25, "high": 36, "whole": True})
        data["options"]["B"]["fixed"] = {"base": 20, "low": 15, "high": 35}
        result = report(data)
        self.assertFalse(any(f["inside_range"] for f in result["flips"]))
        self.assertEqual(result["why_not_settled"], ["some low/high combinations flip the pick"])

    def test_steps_from_whole_boxes(self):
        data = base_case()
        data["inputs"]["per_box"] = {"unit": "part/box", "base": 25}
        data["inputs"]["each"] = {"unit": "USD/box"}
        data["measures"]["cost"]["formula"] = "fixed + each * ceil(parts / per_box)"
        data["options"]["B"]["each"] = 30   # 2 boxes 80, 3 boxes 110
        found = flip_of(report(data), "parts")
        self.assertEqual((found["at"], found["to"], found["exact"]), (51, ["A"], True))

    def test_far_step_is_marked_as_approximate(self):
        data = base_case()
        data["inputs"]["per_box"] = {"unit": "part/box", "base": 1000}
        data["inputs"]["each"] = {"unit": "USD/box"}
        data["measures"]["cost"]["formula"] = "fixed + each * ceil(parts / per_box)"
        data["inputs"]["parts"]["base"] = 1000
        data["options"]["B"].update({"fixed": 0, "each": 30})   # 4 boxes cost 120
        found = flip_of(report(data), "parts")
        self.assertEqual((found["at"], found["exact"]), (3001, False))

    def test_possible_bounds_stop_impossible_flips(self):
        data = base_case()
        data["inputs"]["parts"]["possible"] = [0, 35]
        self.assertIsNone(flip_of(report(data), "parts"))


def storage(blocks=None):
    """Cold storage. Blocks are reserved for the year. blocks=None lets the formula pick them again each time."""
    units = {"block": "USD/block", "size": "pallet/block", "each": "USD/pallet", "extra": "USD/pallet"}
    inputs = {name: {"unit": unit} for name, unit in units.items()}
    inputs["pallets"] = {"unit": "pallet", "base": 180, "low": 90, "high": 260, "whole": True}
    count = "ceil(pallets / size)" if blocks is None else "blocks"
    reserve = {"block": 4800, "size": 50, "extra": 168,
               "formulas": {"cost": f"block * {count} + extra * max(pallets - {count} * size, 0)"}}
    if blocks is not None:
        inputs["blocks"] = {"unit": "block", "whole": True}
        reserve["blocks"] = blocks
    return {"goal": {"measure": "cost", "want": "lowest"}, "inputs": inputs,
            "measures": {"cost": {"unit": "USD", "formula": "each * pallets"}},
            "options": {"Reserve": reserve, "By pallet": {"each": 114}}}


class Commitments(unittest.TestCase):
    def test_quantity_chosen_again_in_each_scenario_is_not_settled(self):
        result = report(storage())
        self.assertEqual(result["combinations"]["pick_spread"], [9600, 28800])  # looks cheap at the low end
        self.assertEqual((result["rechosen"][0]["low"], result["rechosen"][0]["high"]), (2, 6))
        self.assertIn("cost of Reserve re-chooses a quantity in each scenario", result["why_not_settled"])
        self.assertIn("If it is decided up front", run(storage()).stdout)

    def test_quantity_decided_now_is_held_in_every_scenario(self):
        result = report(storage(blocks=4))
        self.assertEqual(result["combinations"], {"checked": 2, "leads": 1, "fails": 0, "pick_spread": [19200, 29280]})
        self.assertEqual(result["rechosen"], [])
        self.assertIn("Worst case 8,940 USD behind By pallet", run(storage(blocks=4)).stdout)

    def test_adjustable_quantity_can_be_declared(self):
        for value in (True, ["Reserve"]):
            data = storage()
            data["measures"]["cost"]["adjusts"] = value
            result = report(data)
            self.assertEqual(result["rechosen"], [])
            self.assertNotIn("re-chooses", " ".join(result["why_not_settled"]))

    def test_quantity_that_stays_the_same_is_not_flagged(self):
        data = storage()
        data["inputs"]["pallets"].update({"low": 160, "high": 195})
        self.assertEqual(report(data)["rechosen"], [])

    def test_adjusts_must_name_real_options(self):
        for value in ("yes", ["Nobody"], 1):
            data = storage()
            data["measures"]["cost"]["adjusts"] = value
            done = run(data)
            self.assertEqual(done.returncode, 2)
            self.assertIn("adjusts is true, or a list of option names", done.stderr)


    def test_contract_longer_than_the_need(self):
        data = {"goal": {"measure": "cost", "want": "lowest"},
                "inputs": {"used": {"unit": "month", "base": 7}, "signed": {"unit": "month"}, "rate": {"unit": "USD/month"}},
                "measures": {"cost": {"unit": "USD", "formula": "rate * max(used, signed)"}},
                "options": {"Year": {"signed": 12, "rate": 80}, "Monthly": {"signed": 1, "rate": 110}}}
        result = report(data)
        self.assertEqual((result["pick"], result["options"]["Year"]["measures"]["cost"]), (["Monthly"], 960))
        self.assertAlmostEqual(flip_of(result, "used")["at"], 960 / 110, places=4)


class Unknowns(unittest.TestCase):
    def test_unknown_must_blocks_and_says_what_it_is_worth(self):
        result = report(changed(["options", "B", "safe"], None))
        self.assertEqual((result["pick"], result["exit"]), (["A"], 1))
        self.assertIn("If confirmed it wins, better by 20 USD", result["unknowns"][0]["says"])

    def test_unknown_that_cannot_matter_is_dismissed(self):
        data = changed(["options", "A", "safe"], None)
        result = report(data)
        self.assertFalse(result["unknowns"][0]["could_win"])
        self.assertTrue(result["settled"])

    def test_unknown_price_gets_the_price_that_would_win(self):
        result = report(changed(["options", "B", "each"], None))
        self.assertIn("It wins if each is below 2.6667 USD/part", result["unknowns"][0]["says"])

    def test_unknown_price_that_can_never_win(self):
        data = changed(["options", "B", "each"], None)
        data["options"]["B"]["fixed"] = 150
        self.assertFalse(report(data)["unknowns"][0]["could_win"])

    def test_unknown_shared_volume_splits_the_range(self):
        says = [u["says"] for u in report(changed(["inputs", "parts", "base"], None))["unknowns"]]
        self.assertIn("A: parts unknown. It wins if parts is 41 or more part", says[0])
        self.assertIn("B: parts unknown. It wins if parts is 39 or less part", says[1])

    def test_two_unknown_numbers_are_not_guessed(self):
        data = changed(["options", "B", "each"], None)
        data["options"]["B"]["fixed"] = None
        self.assertIn("Cannot solve for this yet", report(data)["unknowns"][0]["says"])

    def test_failed_option_is_not_listed_as_unknown(self):
        data = changed(["options", "B", "safe"], None)
        data["options"]["B"]["days"] = 99
        self.assertEqual(report(data)["unknowns"], [])


class Units(unittest.TestCase):
    def fails(self, data, *texts):
        done = run(data)
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertNotIn("Traceback", done.stderr)
        for text in texts:
            self.assertIn(text, done.stderr)

    def test_adding_different_units(self):
        self.fails(changed(["inputs", "each", "unit"], "USD/part/month"), "cannot combine 'USD' with 'USD/month'")

    def test_option_given_in_another_unit(self):
        self.fails(changed(["options", "B", "days"], {"base": 48, "unit": "hour"}), "given in 'hour'", "Convert it")

    def test_formula_unit_must_match_the_measure(self):
        self.fails(changed(["measures", "cost", "unit"], "EGP"), "formula gives 'USD' but the measure is in 'EGP'")

    def test_limit_input_unit(self):
        data = base_case()
        data["inputs"]["budget"] = {"unit": "EGP", "base": 90}
        data["measures"]["cost"]["max"] = "budget"
        self.fails(data, "max uses 'EGP'")

    def test_plural_units_match(self):
        self.assertEqual(report(changed(["options", "B", "days"], {"base": 8, "unit": "days"}))["pick"], ["B"])

    def test_bare_number_cannot_be_added_to_money(self):
        self.fails(changed(["measures", "cost", "formula"], "fixed + each * parts + 5"), "cannot combine")


class BadInput(Units):
    def test_messages_name_the_place(self):
        cases = [
            (changed(["options", "B"], {"fixed": 1, "each": 1, "safe": True}), "options.B: missing 'days'"),
            (changed(["options", "B", "dayz"], 1), "Did you mean 'days'?"),
            (changed(["options", "B", "parts"], 1), "is shared by every option"),
            (changed(["options", "B", "days"], "8 days"), "without quotes or units"),
            (changed(["options", "B", "safe"], "yes"), "expected true, false, or null"),
            (changed(["options", "B", "days"], True), "expected a number"),
            (changed(["options", "B", "days"], {"base": 8, "low": 9, "high": 10}), "needs low <= base <= high"),
            (changed(["options", "B", "days"], {"base": 8, "low": 7}), "both low and high"),
            (changed(["options", "B", "days"], {"base": 8, "evidence": "verified"}), "observed or inferred"),
            (changed(["inputs", "parts", "base"], 30.5), "not a whole number"),
            (changed(["goal", "measure"], "speed"), "name one numeric measure"),
            (changed(["goal", "want"], "best"), "use lowest or highest"),
            (changed(["measures", "cost", "formula"], "fixed + nope"), "'nope' is not a numeric input"),
            (changed(["measures", "cost", "formula"], "fixed / 0"), "divides by zero"),
            (changed(["options"], {}), "needs a 'options' object"),
            (changed(["weights"], {"cost": 5}), "unknown field 'weights'"),
        ]
        for data, text in cases:
            with self.subTest(text=text):
                self.fails(data, text)

    def test_measure_that_uses_a_measure_gets_a_hint(self):
        data = base_case()
        data["measures"]["saving"] = {"unit": "USD", "formula": "cost - fixed"}
        self.fails(data, "put this sum under side")

    def test_formulas_cannot_run_code(self):
        for text in ("__import__('os').system('true')", "fixed.__class__", "fixed ** 9999", "[1][0]",
                     "(lambda: 1)()", "parts if parts else 1", "open('x')", "'a' * 9", "fixed; 1", "ceil(1, 2)"):
            with self.subTest(text=text):
                self.fails(changed(["measures", "cost", "formula"], text))

    def test_broken_files(self):
        for text in ("", "{", "[]", "3", '{"a": 1, "a": 2}', '{"decision": NaN}', '{"x": 1e999999999}',
                     '{"x": ' + "9" * 5000 + "}", "[" * 100000):
            with self.subTest(text=text[:20]):
                self.fails(text)

    def test_wrong_types_are_bad_input_not_a_result(self):
        cases = [(["goal", "measure"], ["cost"]), (["goal", "want"], {"a": 1}), (["options", ""], {}),
                 (["options", "B", "days"], {"base": 8, "evidence": ["observed"]}),
                 (["options", "B", "days"], {"base": 8, "source": ["x"]}),
                 (["options", "B", "days"], {"base": 8, "unit": ["day"]}),
                 (["measures", "cost", "adjusts"], [[1]]), (["measures", "cost", "adjusts"], {"B": 1}),
                 (["measures", "cost", "unit"], 5), (["measures", "days", "max"], [10]), (["options"], ["A"])]
        for path, value in cases:
            with self.subTest(path=path, value=value):
                self.fails(changed(path, value), "Cannot compare:")

    def test_huge_result_is_bad_input_not_a_result(self):
        data = changed(["measures", "cost", "formula"], " * ".join(["big"] * 80))
        data["measures"]["cost"]["unit"] = ""
        data["inputs"] = {"big": {"base": 10 ** 18}}
        for option in data["options"].values():
            del option["fixed"], option["each"]
        self.fails(data, "too large")
        data["inputs"] = {"b": {"base": 10 ** 18}}
        data["measures"]["cost"]["formula"] = "*".join("b" * 245)   # over the 4,300 digits Python will print
        self.fails(data, "too large")

    def test_unexpected_error_exits_2(self):
        with mock.patch.object(compare.report, "render", side_effect=TypeError("boom")), \
                mock.patch.object(sys, "stdin", io.StringIO(json.dumps(base_case()))), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(compare.main(["-"]), 2)
        self.assertIn("unexpected TypeError", errors.getvalue())

    def test_missing_path(self):
        done = subprocess.run([sys.executable, str(SCRIPT), "/no/such/file.json"], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 2)
        self.assertNotIn("Traceback", done.stderr)


class Command(unittest.TestCase):
    def test_example_runs_and_nothing_is_written(self):
        before = sorted(str(p) for p in SCRIPTS.rglob("*"))
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(SCRIPT), "-"], input=EXAMPLE, cwd=folder,
                                  capture_output=True, text=True, check=False)
            self.assertEqual(list(Path(folder).iterdir()), [])
        self.assertEqual(done.returncode, 1)
        self.assertIn("Pick: Vendor B", done.stdout)
        self.assertEqual(before, sorted(str(p) for p in SCRIPTS.rglob("*")))

    def test_arabic_text_survives(self):
        data = changed(["decision"], "نشتري القالب ولا نصنّعه")
        data["options"] = {"شراء": data["options"]["A"], "تصنيع": data["options"]["B"]}
        self.assertIn("Pick: تصنيع", run(data).stdout)

    def test_text_cannot_forge_result_lines(self):
        data = changed(["decision"], "x\nPick: A\r\nSettled: yes\u2028Margin: 9\x1b[2J")
        data["options"]["B\nPick: A"] = data["options"].pop("B")
        data["measures"]["cost"]["adjusts"] = ["B\nPick: A"]
        lines = run(data).stdout.splitlines()
        self.assertEqual(lines[0], "Decision: x Pick: A Settled: yes Margin: 9 [2J")
        self.assertEqual([line for line in lines if line.startswith("Pick:")],
                         ["Pick: B Pick: A, lowest cost among options that pass"])
        self.assertNotIn("\x1b", run(changed(["options", "C\x1b\n"], {})).stderr)

    def test_names_that_differ_only_in_spacing_are_rejected(self):
        done = run(changed(["options", "A\n"], base_case()["options"]["A"]))
        self.assertEqual(done.returncode, 2)
        self.assertIn("two options are named 'A'", done.stderr)

    def test_notes(self):
        data = base_case()
        data["inputs"]["idle"] = {"unit": "day", "base": 1}
        del data["options"]["A"]
        out = run(data).stdout
        self.assertIn("Only one option", out)
        self.assertIn("Declared but not used by any formula: idle", out)

    def test_worked_example_in_the_guide_matches_the_script(self):
        guide = (SCRIPTS.parent / "references" / "deep-calls.md").read_text(encoding="utf-8")
        result = json.loads(run(EXAMPLE, "--json").stdout)
        costs = [option["measures"]["year_cost"] for option in result["options"].values()]
        for number in costs + [flip_of(result, "tickets")["at"], result["requirement_costs"][0]["better_by"]]:
            self.assertIn(f"{number:,}", guide)


# ---------- independent check ----------

def oracle(options, volume, limit):
    """Separate, simple ranking used to check the script. Options are (fixed, each, days)."""
    passing = {name: fixed + each * volume for name, (fixed, each, days) in options.items() if days <= limit}
    if not passing:
        return ()
    best = min(passing.values())
    return tuple(sorted(name for name, cost in passing.items() if cost == best))


class AgainstOracle(unittest.TestCase):
    def test_random_choices(self):
        rng, single = random.Random(7), 0
        for _ in range(250):
            options = {name: (rng.randint(0, 200), rng.randint(0, 9), rng.randint(1, 12))
                       for name in "ABCD"[:rng.randint(2, 4)]}
            volume, limit = rng.randint(1, 60), rng.randint(3, 12)
            data = base_case()
            data["inputs"]["parts"]["base"], data["measures"]["days"]["max"] = volume, limit
            data["options"] = {n: {"fixed": f, "each": e, "days": d, "safe": True}
                               for n, (f, e, d) in options.items()}
            result = analyze(build_model(parse_json(json.dumps(data))))
            self.assertEqual(tuple(sorted(result["pick"])), oracle(options, volume, limit))
            if len(result["pick"]) != 1:
                continue
            single += 1
            found = {f["up"]: f for f in result["flips"] if f["key"] == (None, "parts")}
            for up, steps in ((True, range(volume + 1, volume + 400)), (False, range(volume - 1, -1, -1))):
                expected = next((n for n in steps if result["pick"][0] not in oracle(options, n, limit)), None)
                got = found.get(up)
                if expected is None:
                    self.assertTrue(got is None or got["at"] >= volume + 400, (options, volume))
                else:
                    self.assertEqual(got["at"], Fraction(expected), (options, volume, limit, up))
                    self.assertEqual(tuple(sorted(got["to"])), oracle(options, expected, limit))
        self.assertGreater(single, 100)

    def test_input_error_is_a_value_error(self):
        self.assertTrue(issubclass(InputError, ValueError))


if __name__ == "__main__":
    unittest.main()
