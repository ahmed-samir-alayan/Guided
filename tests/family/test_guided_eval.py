"""Tests for the blind harness: cost first, clean runs, hidden versions, honest arithmetic."""

import shutil
import unittest

from helpers import MODELS, ROOT, YES, FamilyCase, quiet, trial


class EvalTest(FamilyCase):
    def setUp(self):
        super().setUp()
        self.adopt()
        self.finish_skill()
        self.write_tasks()

    def plan(self, *options):
        return quiet(trial.main, "plan", self.eval, "--new", self.skill, "--old", self.baseline, *MODELS, *options)

    def sealed(self):
        return trial.load(self.eval / "sealed/map.json")

    def score(self, met=None):
        self.fake_runs()
        self.ok(trial.main, "pack", self.eval)
        self.fake_verdicts(met)
        return self.ok(trial.main, "score", self.eval)

    # ---------- cost and permission ----------

    def test_plan_names_runs_judges_and_tokens_and_starts_nothing(self):
        code, said = self.plan()
        self.assertEqual(code, 0, said)
        self.assertIn("10 agent runs and 2 judges", said)
        self.assertIn("1.3 to 2.2 million tokens", said)
        self.assertIn("Ask the owner for a yes", said)
        self.assertFalse((self.eval / "runs").exists())
        self.assertFalse((self.eval / "sealed").exists())

    def test_a_baseline_alone_needs_no_judge_yet(self):
        code, said = quiet(trial.main, "plan", self.eval, "--old", self.baseline, *MODELS)
        self.assertIn("6 agent runs and 0 judges", said)

    def test_fresh_stubs_are_named_as_stubs(self):
        trial.save(self.eval / "tasks/tasks.json", trial.load(ROOT / "family/guided-upgrade/assets/kit/tasks.json"))
        shutil.rmtree(self.eval / "tasks/job")
        self.assertIn("stubs", quiet(trial.main, "tasks", self.eval)[1])
        self.assertIn("stubs", self.plan()[1])

    def test_plan_stops_when_the_free_checks_fail(self):
        (self.skill / "LICENSE").unlink()
        code, said = self.plan()
        self.assertEqual(code, 1)
        self.assertIn("Free checks first", said)

    def test_no_run_folder_without_the_owners_words(self):
        for words in ([], ["--approved", ""], ["--approved", "<owner's words>"]):
            code, said = quiet(trial.main, "prepare", self.eval, "--new", self.skill, *MODELS, *words)
            self.assertEqual(code, 2)
            self.assertIn("wait for a yes", said)
        self.assertFalse((self.eval / "runs").exists())

    def test_the_lean_default_runs_the_old_version_on_the_small_model_only(self):
        self.prepare()
        runs = [(run["tier"], run["arm"]) for run in self.sealed()["runs"].values() if run["task"] == "job"]
        self.assertEqual(sorted(runs), [("small", "new"), ("small", "none"), ("small", "old"), ("strong", "new"), ("strong", "none")])

    def test_a_new_version_reuses_the_saved_baseline(self):
        self.prepare()
        self.score()
        self.replace("SKILL.md", "Small.", "Tiny.")
        self.assertIn("4 agent runs and 2 judges; 6 saved runs are reused", self.plan()[1])

    def test_a_changed_task_throws_its_runs_away(self):
        self.prepare()
        self.score()
        self.write_tasks("Use the skill. find the gaps and rank them")
        self.assertIn("5 agent runs and 1 judge", self.plan()[1])
        rows, _ = trial.collect(self.eval)
        self.assertEqual({row["task"] for row in rows["rows"]}, {"review"})

    def test_nothing_new_to_run_is_said(self):
        self.prepare()
        self.assertIn("No new run is needed", self.plan()[1])

    def test_only_close_cells_get_a_second_run(self):
        self.prepare()
        said = self.score(lambda info: 7 if info["tier"] == "strong" and info["task"] == "job" and info["arm"] == "new" else {"none": 6, "old": 7, "new": 6 if info["tier"] == "strong" else 11}[info["arm"]])
        self.assertIn("Too close to call after one run: job on the strong model, review on the strong model", said)
        self.assertIn("4 agent runs", self.plan("--close")[1])

    # ---------- clean and blind ----------

    def test_runs_are_clean_and_do_not_show_the_evals(self):
        self.prepare()
        for run, info in self.sealed()["runs"].items():
            folder = self.eval / "runs" / run
            self.assertTrue((folder / "project/count.csv").is_file())
            self.assertEqual(list(folder.rglob("evals")), [])
            brief = (folder / "TASK.md").read_text(encoding="utf-8")
            self.assertEqual((folder / "skill").exists(), info["arm"] != "none")
            if info["arm"] == "none":
                self.assertNotIn("Use the skill", brief)

    def test_the_listing_does_not_say_which_version_a_run_uses(self):
        said = self.prepare()
        lines = [line for line in said.splitlines() if "TASK.md" in line]
        self.assertEqual(len(lines), 10)
        self.assertFalse([line for line in lines if any(word in line.replace(str(self.eval), "") for word in ("old", "new", "none", "baseline"))])

    def test_the_judge_sees_codes_and_no_paths(self):
        def reply(folder, info):
            (folder / "reply.md").write_text(f"Done, see {folder}/project/count.csv")
        self.prepare()
        self.fake_runs(reply)
        self.ok(trial.main, "pack", self.eval)
        for folder in (self.eval / "judge").iterdir():
            self.assertTrue((folder / "JUDGE.md").is_file())
            for page in folder.glob("*/reply.md"):
                self.assertEqual(page.read_text(), "Done, see <run>/project/count.csv")
        self.assertNotIn("Use the skill", (self.eval / "judge").joinpath(next(p.name for p in (self.eval / "judge").iterdir() if p.name.startswith("job")), "statements.json").read_text())

    def test_the_diff_shows_new_changed_deleted_and_binary_files(self):
        def work(folder, info):
            (folder / "project/new.txt").write_text("سطر جديد", encoding="utf-8")
            (folder / "project/count.csv").unlink()
            (folder / "project/pic.png").write_bytes(b"\x00\x01")
            (folder / "project/server.pid").write_text("7")
        self.prepare()
        self.fake_runs(work)
        self.ok(trial.main, "pack", self.eval)
        text = next((self.eval / "judge").glob("job*/*/changes.diff")).read_text(encoding="utf-8")
        for part in ("+سطر جديد", "-412,3", "Binary or large file differs: pic.png", "/dev/null"):
            self.assertIn(part, text)
        self.assertNotIn("server.pid", text)

    def test_unfinished_runs_stop_the_packing(self):
        self.prepare()
        code, said = quiet(trial.main, "pack", self.eval)
        self.assertEqual(code, 2)
        self.assertIn("no reply.md yet", said)

    # ---------- verdicts and arithmetic ----------

    def test_bad_verdicts_are_refused(self):
        self.prepare()
        self.fake_runs()
        self.ok(trial.main, "pack", self.eval)
        self.fake_verdicts()
        path = next((self.eval / "judge").glob("*/verdict.json"))
        good = trial.load(path)
        code = next(iter(good["results"]))
        item = good["results"][code]
        for change, said in (
                ({**item, "statements": item["statements"][1:]}, "grade every statement"),
                ({**item, "statements": [{**item["statements"][0], "evidence": " "}, *item["statements"][1:]]}, "evidence"),
                ({**item, "statements": [{**item["statements"][0], "pass": "yes"}, *item["statements"][1:]]}, "pass true or false"),
                ({**item, "score": 11}, "from 1 to 10"), ({**item, "score": True}, "from 1 to 10")):
            trial.save(path, {**good, "results": {**good["results"], code: change}})
            result = quiet(trial.main, "score", self.eval)
            self.assertEqual(result[0], 2)
            self.assertIn(said, result[1])
        trial.save(path, {**good, "results": {other: value for other, value in good["results"].items() if other != code}})
        self.assertIn("exactly these codes", quiet(trial.main, "score", self.eval)[1])

    def test_a_missing_verdict_is_named(self):
        self.prepare()
        self.fake_runs()
        self.ok(trial.main, "pack", self.eval)
        self.fake_verdicts()
        next((self.eval / "judge").glob("*/verdict.json")).unlink()
        code, said = quiet(trial.main, "score", self.eval)
        self.assertEqual(code, 1)
        self.assertIn("Still waiting for", said)

    def test_a_second_judge_is_counted(self):
        self.compare(second=True)
        self.assertIn("agreed on 120 of 120 statements", trial.render(trial.load(self.eval / "results.json")))

    def rows(self, cells, runs=1, total=12):
        """cells: {(task, tier, arm): [met, ...]}"""
        return [{"run": "r", "task": task, "kind": "core", "tier": tier, "arm": arm, "rep": number, "met": met, "total": total, "score": 5, "serious": 0, "tokens": None, "seconds": None}
                for (task, tier, arm), mets in cells.items() for number, met in enumerate(mets, 1)]

    def test_each_task_counts_the_same(self):
        rows = self.rows({("a", "small", "none"): [6], ("a", "small", "new"): [12], ("b", "small", "none"): [6, 6, 6], ("b", "small", "new"): [6, 6, 6]})
        self.assertAlmostEqual(trial.analyse(rows)["tiers"]["small"]["against"]["none"]["gain"], 25)

    def test_a_win_by_two_statements_in_one_run_is_not_yet_a_win(self):
        cells = {("a", "small", "none"): [6], ("a", "small", "new"): [8], ("b", "small", "none"): [6], ("b", "small", "new"): [7]}
        numbers = trial.analyse(self.rows(cells))
        self.assertEqual(trial.beats_none(numbers["tiers"]["small"])[0], "open")
        self.assertEqual(numbers["close"], [("a", "small"), ("b", "small")])
        twice = {key: value * 2 for key, value in cells.items()}
        self.assertEqual(trial.beats_none(trial.analyse(self.rows(twice))["tiers"]["small"])[0], "pass")

    def test_noise_larger_than_the_gain_is_not_a_win(self):
        cells = {("a", "small", "none"): [2, 10], ("a", "small", "new"): [4, 12], ("b", "small", "none"): [2, 10], ("b", "small", "new"): [4, 12]}
        self.assertEqual(trial.beats_none(trial.analyse(self.rows(cells))["tiers"]["small"])[0], "open")

    def test_no_rows_do_not_crash(self):
        self.assertEqual(trial.analyse([])["close"], [])

    # ---------- language and picks ----------

    def test_language_is_told_from_the_writing_and_not_from_code(self):
        self.assertTrue(trial.is_language("الفرق في الصنف `item_code_0412_long_name` هو 3 قطع", "ar"))
        self.assertFalse(trial.is_language("The gap is 3 pieces", "ar"))
        self.assertTrue(trial.is_language("The gap in ملف is 3 pieces, and the cause is an open transfer", "en"))
        self.assertFalse(trial.is_language("الفرق ثلاث قطع", "en"))

    def test_picks_hide_the_answer_and_count_right_choices(self):
        self.ok(trial.main, "picks", self.eval, "--skill", self.skill)
        self.assertNotIn("should_trigger", (self.eval / "picks/sheet.json").read_text(encoding="utf-8"))
        right = trial.load(self.eval / "sealed/picks.json")["right"]
        trial.save(self.eval / "picks/answers-small.json", {number: name or "none" for number, name in right.items()})
        trial.save(self.eval / "picks/answers-strong.json", {number: "stock-count" for number in right})
        scores = trial.score_picks(self.eval)
        self.assertEqual((scores["small"]["right"], scores["strong"]["right"]), (24, 12))

    # ---------- tasks and bad input ----------

    def test_the_task_check_names_weak_tasks(self):
        self.ok(trial.main, "tasks", self.eval)
        (self.eval / "tasks/job/app.py").write_text("# FIXME planted bug\n")
        tasks = trial.load(self.eval / "tasks/tasks.json")
        trial.save(self.eval / "tasks/tasks.json", {"job": {**tasks["job"], "prompt": "do it with the skill", "statements": ["The work is good quality", "Follows the skill"]}})
        code, said = quiet(trial.main, "tasks", self.eval)
        self.assertEqual(code, 1)
        for part in ("admission needs 2", "read_only", "one prompt in Arabic", "12 to 16", "cannot be judged", "instead of the outcome", "hints at its trap", "mentions a skill"):
            self.assertIn(part, said)

    def test_bad_input_is_explained(self):
        for arguments, said in (
                (["plan", self.root / "nowhere", *MODELS], "is not a folder"),
                (["plan", self.eval, "--new", self.skill], "name the models"),
                (["plan", self.eval, "--new", self.skill, "--model", "big=x"], "strong=NAME"),
                (["plan", self.eval, "--new", self.root, *MODELS], "SKILL.md"),
                (["plan", self.eval, "--new", self.skill, *MODELS, "--only", "nope"], "unknown task"),
                (["plan", self.eval, "--new", self.skill, "--old", self.skill, *MODELS], "are the same"),
                (["score", self.eval], "map.json is missing"),
                (["prepare", self.eval, "--new", self.skill, *MODELS, *YES, "--runs", "0"], "starts at 1")):
            code, out = quiet(trial.main, *arguments)
            self.assertEqual(code, 2, out)
            self.assertIn(said, out)
        self.prepare()
        self.assertEqual(quiet(trial.main, "record", self.eval, "r1:2")[0], 2)
        trial.save(self.eval / "tasks/tasks.json", {"job": {"prompt": "x", "statements": ["y"], "fixture": "gone"}})
        self.assertIn("was not found", quiet(trial.main, "tasks", self.eval)[1])


if __name__ == "__main__":
    unittest.main()
