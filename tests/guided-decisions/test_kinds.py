"""Tests for the other kinds of sum in compare.py: mixes, scenarios, approval, rank, stages, test, forecast, rate, sum.

Run from the repository root: python3 -m unittest discover -s tests/guided-decisions
"""

from fractions import Fraction
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "guided-decisions" / "scripts"
SCRIPT = SCRIPTS / "compare.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import compare  # noqa: E402
from comparelib import rates, rank, trial  # noqa: E402
from comparelib.reading import parse_json  # noqa: E402


def run(data, *flags):
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return subprocess.run([sys.executable, "-I", str(SCRIPT), "-", *flags], input=text,
                          capture_output=True, text=True, timeout=60, check=False)


def found(data):
    """Solve in this process and return the JSON result."""
    return compare.solve(parse_json(json.dumps(data)))[1]


def example(kind):
    return json.loads((compare.EXAMPLES / f"{kind}.json").read_text(encoding="utf-8"))


def facts(data):
    return "\n".join(found(data)["facts"])


class Refusal(unittest.TestCase):
    def refuses(self, data, *texts):
        done = run(data)
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertNotIn("Traceback", done.stderr)
        self.assertNotIn("unexpected", done.stderr)
        for text in texts:
            self.assertIn(text, done.stderr)


class Mixes(Refusal):
    def test_mix_of_a_committed_size_and_pay_as_you_go(self):
        result = found(example("mix"))
        self.assertEqual(result["mix"], {"split": "pallets", "declared": True, "total": 17820, "better_by": 1380,
                                         "parts": {"Reserve blocks (blocks 3)": 150, "Pay by pallet": 30}})

    def test_mix_cost_is_held_when_the_volume_drops(self):
        names, options = (found(example("mix"))["scenarios"][k] for k in ("names", "options"))
        self.assertEqual(options["Mix"][names.index("Export contract lost")], 14400)  # 3 blocks stay paid

    def test_mix_nobody_listed_is_offered_and_not_settled(self):
        data = example("mix")
        del data["split"], data["scenarios"]
        result = found(data)
        self.assertFalse(result["mix"]["declared"])
        self.assertIn("An option nobody listed", "\n".join(result["facts"]))
        self.assertIn("Set split to", " ".join(result["why_not_settled"]))
        self.assertEqual(result["pick"], ["Reserve blocks (blocks 4)"])

    def test_split_false_silences_it(self):
        self.assertIsNone(found({**example("mix"), "split": False})["mix"])

    def test_mix_lets_two_small_suppliers_cover_the_need_together(self):
        data = {"goal": {"measure": "cost", "want": "lowest"},
                "inputs": {"boxes": {"unit": "box", "base": 100, "whole": True}, "each": {"unit": "USD/box"},
                           "room": {"unit": "box"}},
                "measures": {"cost": {"unit": "USD", "formula": "each * boxes"},
                             "load": {"unit": "box", "formula": "boxes", "max": "room"}},
                "options": {"A": {"each": 2, "room": 70}, "B": {"each": 3, "room": 60}}, "split": "boxes"}
        self.assertEqual(found(data)["pick"], [])
        self.assertEqual(found(data)["mix"]["parts"], {"A": 70, "B": 30})

    def test_two_sizes_of_one_offer_are_not_a_mix(self):
        data = example("mix")
        del data["options"]["Pay by pallet"]
        self.assertIsNone(found(data)["mix"])

    def test_random_mixes_against_brute_force(self):
        rng, better = random.Random(3), 0
        for _ in range(60):
            need, size = rng.randint(5, 60), rng.randint(2, 15)
            pack, each, fixed = rng.randint(5, 60), rng.randint(1, 9), rng.randint(0, 20)
            data = {"goal": {"measure": "cost", "want": "lowest"},
                    "inputs": {"n": {"unit": "part", "base": need, "whole": True}, "pack": {"unit": "USD/pack"},
                               "size": {"unit": "part/pack"}, "each": {"unit": "USD/part"}, "fixed": {"unit": "USD"}},
                    "measures": {"cost": {"unit": "USD", "formula": "pack * ceil(n / size)", "adjusts": True}},
                    "options": {"Packs": {"pack": pack, "size": size},
                                "Loose": {"each": each, "fixed": fixed, "formulas": {"cost": "fixed + each * n"}}},
                    "split": "n"}
            singles = pack * math.ceil(need / size), fixed + each * need
            split = min(pack * math.ceil(k / size) + fixed + each * (need - k) for k in range(1, need))
            mix = found(data)["mix"]
            if split < min(singles):
                better += 1
                self.assertEqual(mix["total"], split, data)
            else:
                self.assertIsNone(mix, data)
        self.assertGreater(better, 5)

    def labels_case(self, pickup):
        """Carrier One sells bundles that are fixed at signing. Carrier Two sells single labels."""
        return {"goal": {"measure": "cost", "want": "lowest"},
                "inputs": {"labels": {"unit": "label", "base": 1700, "low": 1200, "high": 2600, "whole": True},
                           "bundles": {"unit": "bundle", "whole": True}, "bundle_price": {"unit": "USD/bundle"},
                           "size": {"unit": "label/bundle"}, "each": {"unit": "USD/label"}},
                "measures": {"cost": {"unit": "USD", "formula": "bundle_price * bundles + each * labels"},
                             "short": {"unit": "label", "formula": "max(labels - size * bundles, 0)", "max": 0},
                             "pickup": {"must": True}},
                "options": {"One": {"bundles": {"try": [2, 3, 4, 5]}, "bundle_price": 1500, "size": 500, "each": 0, "pickup": True},
                            "Two": {"bundles": 0, "bundle_price": 0, "size": 0, "each": 4.1, "pickup": pickup,
                                    "formulas": {"short": "labels - labels"}}}, "split": "labels"}

    def test_unconfirmed_mix_is_not_thrown_away(self):
        result = found(self.labels_case(None))
        self.assertEqual((result["pick"], result["mix"]), (["One (bundles 4)"], None))
        self.assertEqual(result["mix_if_confirmed"]["total"], 5320)
        self.assertEqual(result["mix_if_confirmed"]["waits_for"], ["pickup of Two"])
        self.assertIn("a better mix waits for it", result["unknowns"][0]["says"])
        self.assertIn("Not confirmed yet, but better", "\n".join(result["facts"]))

    def test_worst_gap_counts_other_mixes(self):
        view = found(self.labels_case(True))["scenarios"]
        # at 2,600 labels: 3 bundles + 1,100 single labels is 9,010. 5 bundles + 100 single labels is 7,910
        self.assertEqual(view["options"]["Mix"], [4500, 5320, 9010])
        self.assertEqual(view["worst_gap"]["Mix"], 1100)

    def test_mix_turning_points_name_the_better_choice(self):
        data = self.labels_case(True)
        text = "\n".join(found(data)["facts"])
        self.assertIn("Going down, a mix of One (bundles 2) and Two becomes better at", text)
        self.assertIn("Going up, One (bundles 4) alone becomes better at 1,866 label", text)

    def test_split_must_name_a_shared_input(self):
        self.refuses({**example("mix"), "split": "blocks"}, "split: name the shared input")

    def test_try_errors(self):
        data = example("mix")
        for value, text in (({"try": []}, "try is a list"), ({"try": [1, 1]}, "twice"), ({"try": ["a"]}, "try is a list"),
                            ({"try": list(range(30))}, "more than 20")):
            data["options"]["Reserve blocks"]["blocks"] = value
            self.refuses(data, text)


class Scenarios(Refusal):
    def test_smallest_worst_case_differs_from_the_pick(self):
        data = {**example("mix"), "split": False}
        view = found(data)["scenarios"]
        self.assertEqual(view["options"]["Reserve blocks (blocks 4)"], [19200, 19200, 29280])
        self.assertEqual(view["options"]["Pay by pallet"], [10260, 20520, 29640])
        self.assertEqual(view["smallest_worst_gap"], ["Pay by pallet"])
        self.assertEqual(view["worst_gap"]["Pay by pallet"], 1320)

    def test_chances_give_an_average(self):
        data = {**example("mix"), "split": False}
        for name, chance in zip(data["scenarios"], (0.5, 0.25, 0.25)):
            data["scenarios"][name]["chance"] = chance
        average = found(data)["scenarios"]["average"]
        self.assertEqual(average["Pay by pallet"], 10260 * .5 + 20520 * .25 + 29640 * .25)

    def test_expected_scenarios_are_made_when_none_are_given(self):
        self.assertEqual(found(example("compare"))["scenarios"]["names"], ["Low tickets", "Expected", "High tickets"])

    def test_one_options_own_value_can_change(self):
        data = example("compare")
        data["scenarios"] = {"Late": {"ready_in of Vendor B": 60}, "Expected": {}}
        self.assertEqual(found(data)["scenarios"]["options"]["Vendor B"], [None, 7116])

    def test_scenario_errors(self):
        for scenarios, text in (({"x": {"nope": 1}}, "'nope' is not in this file"), ({"x": {"seat": 1}}, "Did you mean 'seat of"),
                                ({"x": {"chance": 0.5}, "y": {}}, "for every scenario"), ({"x": {"chance": 2}}, "share from 0 to 1"),
                                ({"x": {"chance": 0.5}, "y": {"chance": 0.4}}, "add up to 0.9"), ({}, "expected an object"),
                                ({"x": {"tickets": None}}, "needs a plain value"), ({"x": {"tickets": True}}, "needs a plain value")):
            with self.subTest(text=text):
                self.refuses({**example("compare"), "scenarios": scenarios}, text)


class Approvals(Refusal):
    def case(self, **approval):
        return {**example("compare"), "approval": approval}

    def test_yes_for_another_option_does_not_cover_the_pick(self):
        result = found(example("compare"))
        self.assertEqual((result["approval"]["covered"], result["approval"]["who"]), (False, ["the finance director"]))
        self.assertIn("NOT approved", "\n".join(result["facts"]))
        self.assertIn("is for Keep current tool, not Vendor B", "\n".join(result["facts"]))

    def test_yes_for_the_pick_inside_the_limit(self):
        result = found(self.case(on_file={"by": "Dina", "option": "vendor b", "limit": 8000, "covers": "12 months"}))
        self.assertTrue(result["approval"]["covered"])
        self.assertIn("Check that the scope is still the same: 12 months", "\n".join(result["facts"]))
        self.assertEqual(result["approval"]["watch"], "Dina")  # 10,140 at the high end

    def test_over_the_approved_limit(self):
        text = facts(self.case(on_file={"by": "Dina", "option": "Vendor B", "limit": 7000}))
        self.assertIn("116 over the approved limit of 7,000 USD", text)
        self.assertIn("new yes from Dina", text)

    def test_approver_depends_on_the_amount(self):
        for top, who in ((7116, "Lead"), (7115, "Director")):
            result = found(self.case(needed=[{"up_to": top, "who": "Lead"}, {"who": "Director"}]))
            self.assertEqual(result["approval"]["who"], [who])

    def test_nobody_may_approve_that_much(self):
        self.assertIn("nobody in the file may approve", facts(self.case(needed=[{"up_to": 10, "who": "Lead"}])))

    def test_missing_approval_is_asked_for(self):
        data = example("compare")
        del data["approval"]
        self.assertIn("Approval: not in the file. Say who must approve Vendor B at 7,116 USD", facts(data))

    def test_option_that_breaks_a_limit_says_so(self):
        self.assertIn("Build our own would be 1,692 USD less than Vendor B, but it is out: ready_in is 75 day, 30 over",
                      facts(example("compare")))

    def test_errors(self):
        for approval, text in (([], "expected an object"), ({"on_file": {"option": "x"}}, "name who said yes"),
                               ({"needed": [{"who": "a"}, {"up_to": 5, "who": "b"}]}, "from low to high"),
                               ({"needed": [{"up_to": 9, "who": "a"}, {"up_to": 5, "who": "b"}]}, "from low to high"),
                               ({"needed": [{"up_to": 9}]}, "name the person"), ({"needed": "me"}, "a list such as"),
                               ({"on_file": {"by": "x", "limit": "5"}}, "a number, or null"), ({"yes": 1}, "unknown field")):
            with self.subTest(text=text):
                self.refuses({**example("compare"), "approval": approval}, text)


class Outlook(unittest.TestCase):
    def test_swing_puts_the_strongest_input_first(self):
        data = example("compare")
        data["options"]["Vendor B"]["setup"] = {"base": 1500, "low": 1400, "high": 1600}
        self.assertEqual([s["input"] for s in found(data)["swings"]], ["tickets", "setup of Vendor B"])
        self.assertEqual(found(data)["swings"][0]["lead"], [2412, -1908])

    def test_joint_flip_moves_with_the_second_input(self):
        data = example("compare")
        data["options"]["Vendor B"]["per_ticket"] = {"base": 0.18, "low": 0.15, "high": 0.2}
        text = run(data).stdout
        self.assertIn("- per_ticket of Vendor B 0.15: pick Vendor B, from 3,741 to Keep current tool", text)  # a tie at 561 / .15
        self.assertIn("- per_ticket of Vendor B 0.2: pick Vendor B, from 2,806 to Keep current tool", text)   # a tie at 2,805

    def test_side_sums_use_measures(self):
        data = {**example("compare"), "side": {"per_agent": {"unit": "USD/agent", "formula": "year_cost / agents"}}}
        self.assertEqual(found(data)["side"]["per_agent"]["Keep current tool"], 588)

    def test_side_unit_is_checked(self):
        done = run({**example("compare"), "side": {"x": {"unit": "USD", "formula": "year_cost / agents"}}})
        self.assertEqual(done.returncode, 2)
        self.assertIn("the formula gives 'USD/agent'", done.stderr)


    def test_a_second_turn_inside_the_range_is_told(self):
        data = {"goal": {"measure": "cost", "want": "lowest"},
                "inputs": {"n": {"unit": "part", "base": 10, "low": 5, "high": 100, "whole": True},
                           "fixed": {"unit": "USD"}, "each": {"unit": "USD/part"}},
                "measures": {"cost": {"unit": "USD", "formula": "fixed + each * n"}},
                "options": {"A": {"fixed": 0, "each": 10}, "B": {"fixed": 100, "each": 5}, "C": {"fixed": 300, "each": 1}}}
        text = facts(data)
        self.assertIn("At 21 part or more the answer becomes B", text)
        self.assertIn("Further on it changes again: at 100 the best is C", text)
        self.assertIn("If n is 100, A ends 600 USD worse than C", text)


class Sums(Refusal):
    def test_seats_that_still_fit(self):
        text = facts(example("sum"))
        self.assertIn("total BREAKS its max of 4,000 USD: 500 over", text)
        self.assertIn("seats: now 100. The limit is reached at 86 seat (total 3,996)", text)

    def test_within_and_ranges(self):
        data = example("sum")
        data["inputs"]["fee"]["base"] = 0
        data["inputs"]["seats"].update({"low": 90, "high": 120})
        text = facts(data)
        self.assertIn("with 400 to spare. Part of the range breaks it", text)
        self.assertIn("Across the ranges: 3,240 to 4,320 USD", text)

    def test_steps_find_the_last_whole_value_that_fits(self):
        data = {"kind": "sum", "inputs": {"n": {"base": 41, "whole": True}, "size": {"base": 10}, "price": {"base": 7}},
                "sums": {"cost": {"formula": "price * ceil(n / size)", "max": 30}}}
        self.assertIn("n: now 41. The limit is reached at 40 no unit (cost 28)".replace(" no unit", ""), facts(data))

    def test_quick_sum(self):
        for args, texts in ((["100*12*3+900", "--max", "4,000"], ["= 4,500", "BREAKS the maximum of 4,000: 500 over"]),
                            (["12*9*7", "--max", "756"], ["756", "Exactly at the maximum"]),
                            (["10/4", "--min", "3"], ["2.5", "BREAKS the minimum of 3: 0.5 under"]),
                            (["5+1", "--min", "3"], ["Within the minimum of 3: 3 over"])):
            done = subprocess.run([sys.executable, "-I", str(SCRIPT), "--sum", *args], capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr)
            for text in texts:
                self.assertIn(text, done.stdout)

    def test_quick_sum_refuses_code_and_names(self):
        for text in ("__import__('os')", "a + 1", "1/0", "", "9**9**9", "'a'*9"):
            done = subprocess.run([sys.executable, "-I", str(SCRIPT), "--sum", text], capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 2, text)
            self.assertNotIn("Traceback", done.stderr)

    def test_errors(self):
        data = example("sum")
        for path, value, text in (("inputs", {"seats": {"base": None}}, "a sum needs a number"),
                                  ("sums", {"total": {"formula": "seats * nope"}}, "'nope' is not an input"),
                                  ("sums", {"total": {"formula": "seats + price"}}, "cannot combine"),
                                  ("sums", {"total": {"unit": "EGP", "formula": "fee"}}, "gives 'USD', not 'EGP'"),
                                  ("sums", {"seats": {"formula": "fee"}}, "used twice")):
            with self.subTest(text=text):
                self.refuses({**data, path: value}, text)


def brute_rank(items, have):
    """Try every set. Separate from the script on purpose."""
    best = None
    names = list(items)
    for picks in itertools.product((0, 1), repeat=len(names)):
        chosen = {n for n, take in zip(names, picks) if take}
        if any(items[n].get("must") and n not in chosen for n in names):
            continue
        if any(o not in chosen for n in chosen for o in items[n].get("needs", [])):
            continue
        if any(o in chosen for n in chosen for o in items[n].get("not_with", [])):
            continue
        if any(sum(items[n][r] for n in chosen) > have[r] for r in have):
            continue
        value = sum(items[n]["value"] for n in chosen)
        best = value if best is None else max(best, value)
    return best


class Ranking(Refusal):
    def test_example(self):
        result = found(example("rank"))
        self.assertEqual(result["chosen"], ["Security patch", "Bulk export", "Audit log", "Single sign-on"])
        self.assertEqual((result["total_value"], result["used"]["dev_days"]), (105, 36))
        self.assertEqual(result["value_needed"]["Single sign-on"], 40)

    def test_random_plans_against_every_set(self):
        rng, refused = random.Random(11), 0
        for _ in range(120):
            count = rng.randint(2, 9)
            names = [f"i{k}" for k in range(count)]
            items = {n: {"value": rng.randint(0, 30), "days": rng.randint(0, 9), "money": rng.randint(0, 9),
                         "must": rng.random() < .1,
                         "needs": [o for o in names[:k] if rng.random() < .15],
                         "not_with": [o for o in names[:k] if rng.random() < .07]} for k, n in enumerate(names)}
            have = {"days": rng.randint(3, 25), "money": rng.randint(3, 25)}
            result = found({"kind": "rank", "value": {"unit": "point"}, "capacity": have, "items": items})
            expected = brute_rank(items, have)
            if expected is None:
                refused += 1
                self.assertEqual(result["chosen"], [])
            else:
                self.assertEqual(result["total_value"], expected, items)
                self.assertTrue(result["exact"])
        self.assertGreater(refused, 0)

    def test_random_turning_values(self):
        rng = random.Random(5)
        for _ in range(25):
            names = [f"i{k}" for k in range(6)]
            items = {n: {"value": rng.randint(1, 30), "days": rng.randint(1, 9)} for n in names}
            data = {"kind": "rank", "value": {"unit": "point"}, "capacity": {"days": 15}, "items": items}
            result = found(data)
            for name, point in result["value_needed"].items():
                for shift in (-0.5, 0.5):
                    if point is None or point + shift < 0:
                        continue
                    trial_items = {**items, name: {**items[name], "value": point + shift}}
                    self.assertEqual(name in found({**data, "items": trial_items})["chosen"], shift > 0, (items, name, point))

    def test_dependency_is_never_broken_and_comes_first(self):
        chosen = found(example("rank"))["chosen"]
        self.assertLess(chosen.index("Audit log"), chosen.index("Single sign-on"))

    def test_shared_things_against_every_set(self):
        rng, better = random.Random(8), 0
        for _ in range(60):
            names = [f"i{k}" for k in range(6)]
            items = {n: {"value": rng.randint(1, 30), "days": rng.randint(2, 9)} for n in names}
            rules = [{"items": rng.sample(names, 2), "saves": {"days": rng.randint(1, 3)}} for _ in range(rng.randint(1, 3))]
            data = {"kind": "rank", "value": {"unit": "point"}, "capacity": {"days": 17}, "items": items}
            best = 0
            for picks in itertools.product((0, 1), repeat=6):
                chosen = {n for n, take in zip(names, picks) if take}
                saved = sum(rule["saves"]["days"] for rule in rules if set(rule["items"]) <= chosen)
                if sum(items[n]["days"] for n in chosen) - saved <= 17:
                    best = max(best, sum(items[n]["value"] for n in chosen))
            result = found({**data, "shared": rules})
            self.assertEqual(result["total_value"], best, (items, rules))
            better += best > found(data)["total_value"]
        self.assertGreater(better, 5)

    def test_shared_errors_and_what_was_assumed(self):
        data = example("rank")
        self.refuses({**data, "shared": [{"items": ["Audit log"], "saves": {"dev_days": 2}}]}, "name two or more items")
        self.refuses({**data, "shared": [{"items": ["Audit log", "Bulk export"], "saves": {"cash": 2}}]}, "an amount above 0 for dev_days")
        self.assertIn("nothing is shared between items", facts(data))
        self.assertIn("The next best set: Security patch, Bulk export, New dashboard", facts(data))

    def test_what_gives_way_is_the_cheapest_that_is_enough(self):
        data = {"kind": "rank", "value": {"unit": "point"}, "capacity": {"days": 30},
                "items": {"A": {"value": 90, "days": {"base": 14, "low": 14, "high": 18}}, "B": {"value": 40, "days": 10}, "C": {"value": 25, "days": 5}}}
        self.assertIn("Drop first: C", facts(data))  # B is worth less for each day, but C is enough and costs less

    def test_must_dos_that_do_not_fit(self):
        data = example("rank")
        data["items"]["Security patch"]["dev_days"] = 41
        done = run(data)
        self.assertEqual(done.returncode, 1)
        self.assertIn("The must-dos alone do not fit: 41 day needed, 40 free", done.stdout)

    def test_waiting_order_against_every_order(self):
        rng = random.Random(2)
        for _ in range(20):
            names = [f"i{k}" for k in range(5)]
            items = {n: {"value": 5, "days": rng.randint(1, 9), "delay_cost": rng.randint(0, 9),
                         "needs": [o for o in names[:k] if rng.random() < .2]} for k, n in enumerate(names)}
            exact = rank.read_items(parse_json(json.dumps({"items": items})), {"days": {}})
            order = rank.best_order(exact, set(names), "days")
            costs = [rank.delay_total(exact, path, "days") for path in itertools.permutations(names)
                     if all(path.index(o) < path.index(n) for n in names for o in items[n]["needs"])]
            self.assertEqual(rank.delay_total(exact, order, "days"), min(costs))

    def test_forty_items_finish_and_say_if_not_proven(self):
        rng = random.Random(9)
        items = {f"item {k}": {"value": rng.randint(1, 99), "days": rng.randint(1, 30)} for k in range(40)}
        done = run({"kind": "rank", "value": {"unit": "point"}, "capacity": {"days": 200}, "items": items}, "--json")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        self.assertIsInstance(json.loads(done.stdout)["exact"], bool)

    def test_errors(self):
        data = example("rank")
        good = data["items"]
        for items, text in (({**good, "Audit log": {**good["Audit log"], "needs": ["Single sign-on"]}}, "Break this circle"),
                            ({**good, "Bulk export": {"value": 1}}, "missing 'dev_days'"),
                            ({**good, "Bulk export": {"value": -1, "dev_days": 1}}, "Drop an item that does harm"),
                            ({**good, "Bulk export": {"value": 1, "dev_days": 1, "needs": ["Nothing"]}}, "is not another item")):
            with self.subTest(text=text):
                self.refuses({**data, "items": items}, text)
        self.refuses({**data, "value": {}}, "value: give its unit")
        self.refuses({**data, "capacity": {"dev_days": {"have": 9, "keep_back": 20}}}, "keep_back is a share")


class Stages(Refusal):
    def test_spent_money_never_changes_the_answer(self):
        first, second = example("stages"), {**example("stages"), "spent": 0}
        self.assertEqual(found(first)["paths"], found(second)["paths"])
        self.assertIn("already spent is the same in every path", facts(first))

    def test_expected_result_by_hand(self):
        # step 2: -8,000 + 0.9 x 45,000 - 0.1 x 6,000 = 31,900. Step 1: -20,000 + 0.7 x 31,900 - 0.3 x 1,000 = 2,030
        paths = found(example("stages"))["paths"]
        self.assertEqual(paths, {"Go on": 2030, "Stop now": 3000, "Buy a ready-made system": 23000})

    def test_without_chances_it_is_worth_minus_cost(self):
        data = {"kind": "stages", "spent": 900, "worth": 500, "stages": [{"cost": 100}, {"cost": 150, "exit": 20}],
                "stop": {"get_back": 40}}
        result = found(data)
        self.assertEqual(result["paths"], {"Go on": 250, "Stop now": 40})
        self.assertEqual(result["worth_needed"], 290)
        self.assertAlmostEqual(result["chance_needed"], (250 + 40 + 20) / 520)
        self.assertIn("the cost still ahead goes above 460", facts(data))

    def test_last_real_way_out(self):
        data = {"kind": "stages", "worth": 900, "stages": [{"name": "Trial", "cost": 10, "exit": 0},
                {"name": "Sign", "cost": 50, "exit": 300}, {"name": "Move", "cost": 200, "exit": 200}]}
        self.assertEqual(found(data)["last_way_out"], "Sign")
        self.assertIn("The last real way out is before Sign", facts(data))

    def test_leaving_midway_is_allowed_when_going_on_is_worse(self):
        data = {"kind": "stages", "worth": 100, "stages": [{"cost": 1, "exit": 0, "chance": 0.5}, {"cost": 150, "exit": 0}]}
        self.assertEqual(found(data)["paths"]["Go on"], -1)  # pay 1, then leave

    def test_range_that_flips_is_not_settled(self):
        data = {"kind": "stages", "worth": {"base": 100, "low": 40, "high": 120}, "stages": [{"cost": 60}]}
        self.assertEqual(run(data).returncode, 1)

    def test_errors(self):
        data = example("stages")
        self.refuses({**data, "stages": []}, "a list of 1 to 12 steps")
        self.refuses({**data, "worth": None}, "a number is needed")
        self.refuses({**data, "worth": -5}, "0 or more")
        self.refuses({**data, "stages": [{"cost": 1, "chance": 70}]}, "from 0 to 1")
        self.refuses({**data, "others": {"Stop now": {"cost": 1, "worth": 1}}}, "needs its own name")


class Testing(Refusal):
    def test_example_by_hand(self):
        result = found(example("test"))
        # 0.6 x 0.85 x 50,000 - 0.4 x 0.2 x 40,000 = 22,300 after the trial, against 14,000 now
        self.assertEqual((result["value_now"], result["test_worth"], result["test_net"]), (14000, 8300, 4800))
        self.assertEqual(result["most_a_test_is_worth"], 16000)
        self.assertEqual(result["pick"], ["A two week trial"])

    def test_band_matches_a_sweep(self):
        case = trial.read_case(parse_json(json.dumps(example("test"))))
        low, high = trial.test_band(case["acts"], case["test"])
        for step in range(1, 200):
            chance = Fraction(step, 200)
            net = (trial.after_test(case["acts"], chance, case["test"]["hit"])[2] - case["test"]["price"]
                   - trial.now_value(case["acts"], chance)[1])
            self.assertEqual(net >= 0, low <= chance <= high, chance)

    def test_a_test_that_changes_nothing_is_skipped(self):
        data = {**example("test"), "chance": 0.98}
        text = facts(data)
        self.assertIn("would not change what you do: Roll out now either way. Skip it", text)
        self.assertEqual(found(data)["pick"], ["Roll out now"])

    def test_unknown_chance_gives_the_turning_point(self):
        data = {**example("test"), "chance": None}
        self.assertEqual(run(data).returncode, 1)
        self.assertIn("Acting now turns at a 44.4% chance", facts(data))
        self.assertEqual(found(data)["pick"], [])

    def test_perfect_test_when_no_accuracy_is_given(self):
        data = example("test")
        del data["test"]["right_when_good"], data["test"]["right_when_bad"]
        self.assertIn("treats the test as always right", facts(data))
        self.assertEqual(found(data)["test_worth"], 16000)

    def test_errors(self):
        data = example("test")
        self.refuses({**data, "chance": 60}, "share from 0 to 1")
        self.refuses({**data, "acts": {"One": {"good": 1, "bad": 0}}}, "at least two")
        self.refuses({**data, "test": {**data["test"], "right_when_bad": 0.1}}, "says nothing")
        self.refuses({**data, "acts": {"a": {"good": 1}, "b": {"good": 1, "bad": 0}}}, "both cases")


class Forecasts(Refusal):
    def test_past_cases_correct_the_estimate(self):
        text = facts(example("forecast"))
        self.assertIn("3 of 4 similar cases went over", text)
        self.assertIn("from 30 day to 54 day", text)
        self.assertIn("2 of 4 would stay within 45 day", text)
        self.assertIn("a hint, not a rate", text)

    def test_plain_outcomes(self):
        result = found({"kind": "forecast", "past": [10, 12, 20, 11, 13]})
        self.assertEqual((result["middle"], result["low"], result["high"]), (12, 10, 20))

    def test_errors(self):
        self.refuses({"kind": "forecast", "past": []}, "past: a list")
        self.refuses({"kind": "forecast", "past": [{"estimate": 0, "actual": 1}], "estimate": 1}, "above 0")
        self.refuses({"kind": "forecast", "past": [{"estimate": 1, "actual": 1}]}, "give the new estimate")
        self.refuses({"kind": "forecast", "past": [{"estimate": 1, "actual": 1}, 5], "estimate": 1}, "for every case, or for none")


def exact_at_most(hits, tries, share):
    p = Fraction(share)
    return float(sum(math.comb(tries, k) * p ** k * (1 - p) ** (tries - k) for k in range(hits + 1)))


class Rates(Refusal):
    def test_zero_hits_do_not_prove_a_low_rate(self):
        text = facts(example("rate"))
        self.assertIn("New reader: these tries do not settle the maximum of 1%", text)
        self.assertIn("it takes 299 tries to show it", text)
        self.assertIn("Do not claim a difference between Old reader and New reader", text)

    def test_clean_tries_against_the_exact_count(self):
        for limit in (0.5, 0.1, 0.03, 0.01):
            needed = rates.clean_tries_needed(limit)
            self.assertLessEqual((1 - limit) ** needed, 0.05)
            self.assertGreater((1 - limit) ** (needed - 1), 0.05)

    def test_tail_against_exact_fractions(self):
        rng = random.Random(4)
        for _ in range(60):
            tries = rng.randint(1, 120)
            hits, share = rng.randint(0, tries), Fraction(rng.randint(1, 99), 100)
            self.assertAlmostEqual(rates.at_most(hits, tries, float(share)), exact_at_most(hits, tries, share), places=9)

    def test_known_range(self):
        low, high = rates.exact_range(8, 100, 0.95)  # published Clopper-Pearson values: 0.0352 to 0.1516
        self.assertAlmostEqual(low, 0.0352, places=4)
        self.assertAlmostEqual(high, 0.1516, places=4)

    def test_range_and_limit_never_disagree(self):
        for hits, tries in ((0, 298), (0, 299), (3, 820), (3, 700), (9, 500), (12, 400)):
            low, high = rates.exact_range(hits, tries)
            settled = rates.limit_fact("A", hits, tries, "max", 0.01)[1]
            self.assertEqual(settled, high <= 0.01 or low >= 0.01, (hits, tries, low, high))

    def test_gap_against_a_full_count(self):
        for (a, n), (b, m) in (((3, 10), (8, 12)), ((0, 9), (5, 9)), ((4, 20), (4, 20))):
            total = math.comb(n + m, a + b)
            ways = [Fraction(math.comb(n, k) * math.comb(m, a + b - k), total)
                    for k in range(max(0, a + b - m), min(n, a + b) + 1)]
            mine = Fraction(math.comb(n, a) * math.comb(m, b), total)
            self.assertAlmostEqual(rates.same_share((a, n), (b, m)), float(sum(w for w in ways if w <= mine)), places=9)

    def test_enough_tries_settle_it(self):
        data = {"kind": "rate", "groups": {"New": {"hits": 0, "of": 299}}, "limit": {"max": 0.01}}
        self.assertEqual(run(data).returncode, 0)
        data["groups"]["New"]["of"] = 298
        self.assertEqual(run(data).returncode, 1)

    def test_errors(self):
        for group in ({"hits": 5, "of": 4}, {"hits": 0, "of": 0}, {"hits": 1.5, "of": 4}, {"hits": -1, "of": 4}, {"of": 4}):
            self.refuses({"kind": "rate", "groups": {"A": group}})
        self.refuses({"kind": "rate", "groups": {"A": {"hits": 1, "of": 4}}, "limit": {"max": 5}}, "share from 0 to 1")


class EveryKind(Refusal):
    def test_every_example_runs(self):
        for kind in compare.SHOWN_EXAMPLES:
            with self.subTest(kind=kind):
                shown = subprocess.run([sys.executable, "-I", str(SCRIPT), "--example", kind], capture_output=True, text=True, check=False)
                done = run(shown.stdout)
                self.assertIn(done.returncode, (0, 1), done.stderr)
                self.assertIn("FOR THE ANSWER", done.stdout)
                as_json = json.loads(run(shown.stdout, "--json").stdout)
                self.assertTrue(as_json["facts"])

    def test_unknown_kind(self):
        self.refuses({"kind": "score"}, "use one of compare, sum, rank")

    def test_wrong_types_never_crash(self):
        """Put a wrong value in every place of every example."""
        def places(node, path=()):
            yield path
            children = node.items() if isinstance(node, dict) else (enumerate(node) if isinstance(node, list) else ())
            for key, child in children:
                yield from places(child, path + (key,))

        def replaced(node, path, value):
            if not path:
                return value
            if isinstance(node, dict):
                return {**node, path[0]: replaced(node[path[0]], path[1:], value)}
            return [replaced(child, path[1:], value) if index == path[0] else child for index, child in enumerate(node)]

        tried = 0
        for kind in compare.SHOWN_EXAMPLES:
            data = example(kind)
            for path in places(data):
                if path in ((), ("kind",)):
                    continue
                for value in (None, True, "x", -1, 0, [], {"base": None}, 10 ** 17):
                    tried += 1
                    try:
                        compare.solve(parse_json(json.dumps(replaced(data, path, value))))
                    except ValueError:
                        pass  # refused with a message
                    except Exception as exc:
                        self.fail(f"{kind} {path} = {value!r}: {type(exc).__name__}: {exc}")
        self.assertGreater(tried, 2000)

    def test_text_stays_on_one_line(self):
        for kind in ("rank", "stages", "test", "forecast", "rate", "sum"):
            data = {**example(kind), "decision": "x\nSettled: yes\u2028\x1b[2J"}
            lines = run(data).stdout.splitlines()
            self.assertEqual(sum(line.startswith("Settled:") for line in lines), 1, kind)
            self.assertNotIn("\x1b", run(data).stdout)

    def test_arabic_names(self):
        data = {"kind": "rank", "decision": "شغل الربع الجاي", "value": {"unit": "ساعة"}, "capacity": {"days": 5},
                "items": {"التقارير": {"value": 9, "days": 5}, "البحث": {"value": 3, "days": 2}}}
        self.assertIn("Do now, in this order: التقارير", run(data).stdout)


if __name__ == "__main__":
    unittest.main()
