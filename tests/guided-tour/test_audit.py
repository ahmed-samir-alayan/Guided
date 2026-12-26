"""The auditor must pass a good tour and name each planted bug."""
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from browser import REPO, SKILL, BrowserCase

RUNNER = SKILL / "scripts" / "audit_tour.py"
ENGINE = {"card": ".t-card", "ring": ".t-ring", "next": ".t-next", "exit": ".t-exit"}
# planted bug -> check that must report it
BUGS = {
    "ring-off": "ring-on-target", "card-over": "card-off-target", "card-out": "card-in-view", "contrast": "text-contrast",
    "no-exit": "exit-visible", "twin": "target-unique", "gone": "target-found", "direction": "card-direction",
    "overflow": "no-page-overflow", "blocked": "target-clickable", "focus-lost": "focus-kept",
    "moves": "motion-calm", "layout": "motion-cheap", "stale": "after-cancel", "closer": "card-click", "message": "message-covered",
    "leftover": "nothing-left", "focus-return": "focus-returned", "escape": "tour-closes", "launcher-name": "launcher-named",
}

# faults.html?bug=name -> check that must report it. The bundled engine, used wrongly.
FAULTS = {
    "label": "label-on-screen", "case": "label-on-screen", "hidden": "label-on-screen", "empty": "label-on-screen", "any": "ring-covers-all",
    "blocked": "blocked-look", "claims": "claims-after-skip", "progress": "progress-unique", "autostart": "opens-by-itself",
    "replay": "replay", "escape": "escape-order", "result-far": "result-visible", "one-form": "one-form-step",
}


def run(*args):
    return subprocess.run([sys.executable, str(RUNNER), *map(str, args)], capture_output=True, text=True, timeout=120)


def audit(config, *args):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "audit.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        return run(path, "--serve", REPO, *args)


def broken(bug, **extra):
    target = {"twin": ".twin, #target", "gone": "#removed"}.get(bug, "#target")
    if bug == "flash":
        extra = {"steps": [{"id": "first", "target": "#target", "do": [{"click": ".t-next"}]}, {"id": "second", "target": "#second"}], **extra}
    if bug == "stale":
        extra = {"steps": [{"id": "form", "target": "#form", "do": [{"click": "#keep"}]}], **extra}
    return {
        "url": f"tests/guided-tour/broken.html?bug={bug}", "engine": ENGINE, "open": [{"click": "#start"}], "launcher": "#start",
        "sizes": [[800, 600]], "steps": [{"id": "first", "target": target}, {"id": "second", "target": "#second"}], **extra,
    }


class Runner(unittest.TestCase):
    def early(self, *steps):
        fill = {"fill": ["#name", "Q3"]}
        return {"url": "tests/guided-tour/early.html", "open": [{"click": "#help"}], "launcher": "#help", "sizes": [[800, 600]],
                "steps": [{"id": "open", "do": [{"click": "#add"}]}, *(steps or [
                    {"id": "fields", "do": [fill]}, {"id": "save", "do": [fill, {"click": "#save"}], "expect": ".row"}])]}

    def test_reads_the_tour_and_does_its_practice_one_step_early(self):
        done = audit(self.early(), "--json", "-")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(json.loads(done.stdout)["runs"][0]["early"], ["save on fields"])

    def test_a_practice_without_actions_is_skipped_and_reported(self):
        done = audit(self.early({"id": "fields", "do": [{"fill": ["#name", "Q3"]}]}))
        self.assertIn('NOT RUN  practice on "save"', done.stdout)

    def test_a_step_that_waits_for_input_asks_for_actions(self):
        done = audit(self.early({"id": "save", "do": [{"click": "#save"}]}))
        self.assertEqual(done.returncode, 1)
        self.assertIn('Add this step to "steps" with "do"', done.stdout)

    def test_a_step_the_tour_does_not_have_is_bad_input(self):
        done = audit(self.early({"id": "sav", "do": []}))
        self.assertEqual(done.returncode, 2)
        self.assertIn('no step "sav". It has: open, fields, save, row', done.stderr)

    def closes(self, query, **extra):
        return {"url": f"tests/guided-tour/closes.html{query}", "open": [{"click": "#help"}], "launcher": "#help", "sizes": [[800, 600]], **extra}

    def test_a_tour_that_closes_before_its_later_steps_fails(self):
        done = audit(self.closes("?early"))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("step-opens", done.stdout)
        self.assertIn('NOT RUN  step "gone"', done.stdout)

    def test_an_optional_step_that_never_shows_passes_and_is_listed(self):
        done = audit(self.closes(""))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('NOT RUN  step "gone"', done.stdout)

    def test_a_step_id_cannot_write_outside_the_shots_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            shots = Path(folder) / "one" / "two" / "shots"
            steps = [{"id": "a/../../../ESCAPED", "target": "#target"}, {"id": "second", "target": "#second"}]
            audit(broken("none", steps=steps), "--shots", shots)
            written = [p for p in Path(folder).rglob("*.png")]
            self.assertEqual(len(written), 3)
            self.assertTrue(all(p.parent == shots for p in written), written)

    def test_wrong_types_are_bad_input(self):
        good = self.closes("")
        for key, value in (("url", 5), ("open", 5), ("steps", 5), ("steps", [1]), ("sizes", [5]), ("rtl", 5), ("launcher", 5), ("engine", 5)):
            with self.subTest(key=key, value=value):
                done = audit({**good, key: value})
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertNotIn("Traceback", done.stderr)

    def test_a_tour_left_behind_by_an_early_practice_fails(self):
        target = {"target": "#target"}
        done = audit(broken("none", steps=[{"id": "first", **target}, {"id": "second", **target, "do": [{"click": "#target"}]}]))
        self.assertIn("early-action", done.stdout)

    def test_stops_after_a_failing_first_run_unless_told(self):
        sizes = {"sizes": [[800, 600], [700, 600]]}
        self.assertIn("STOPPED  Fix these first. 1 more run", audit(broken("contrast", **sizes)).stdout)
        self.assertEqual(audit(broken("contrast", **sizes), "--all").stdout.count("FAIL"), 2)

    def test_reads_stdin_and_makes_one_sheet(self):
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(RUNNER), "-", "--serve", str(REPO), "--shots", folder],
                                  input=json.dumps(self.early()), capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertTrue((Path(folder) / "sheet.png").exists())

    def test_a_sound_tour_with_custom_selectors_passes(self):
        done = audit(broken("none"))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("NOT RUN  right-to-left", done.stdout)

    def test_each_planted_bug_is_named(self):
        with ThreadPoolExecutor(6) as pool:
            runs = dict(zip(BUGS, pool.map(lambda bug: audit(broken(bug), "--json", "-"), BUGS)))
        for bug, check in BUGS.items():
            with self.subTest(bug=bug):
                done = runs[bug]
                self.assertEqual(done.returncode, 0 if bug == "layout" else 1, done.stdout + done.stderr)  # layout is a warning
                found = {f["check"] for r in json.loads(done.stdout)["runs"] for f in r["findings"]}
                self.assertIn(check, found)

    def test_each_misuse_of_the_engine_is_named(self):
        config = lambda bug: {"url": f"tests/guided-tour/faults.html?bug={bug}", "open": [{"click": "#help"}], "launcher": "#help",
                              "sizes": [[360, 640]] if bug == "one-form" else [[1000, 700]],
                              "steps": [{"id": "open", "do": [{"click": "#add"}]}, {"id": "save", "do": [{"fill": ["#name", "Saw"]}, {"click": "#save"}], "expect": ".made"}]}
        with ThreadPoolExecutor(5) as pool:
            runs = dict(zip(["none", *FAULTS], pool.map(lambda bug: audit(config(bug), "--json", "-"), ["none", *FAULTS])))
        self.assertEqual(json.loads(runs["none"].stdout)["runs"][0]["findings"], [], runs["none"].stdout)
        for bug, check in FAULTS.items():
            with self.subTest(bug=bug):
                found = [f for r in json.loads(runs[bug].stdout)["runs"] for f in r["findings"]]
                self.assertIn(check, {f["check"] for f in found}, found)
                self.assertTrue(all(f["fix"] for f in found), found)

    def test_a_flash_is_seen_frame_by_frame(self):
        self.assertIn("flashes", audit(broken("flash"), "--json", "-").stdout)

    def test_a_redraw_that_replaces_the_card_is_reported(self):
        done = audit(broken("blink"), "--json", "-")
        runs = json.loads(done.stdout)["runs"]
        self.assertIn("blinks", {finding["check"] for run in runs for finding in run["findings"]}, done.stdout)

    def test_a_board_is_followed_and_its_faults_are_named(self):
        for query, check in (("", None), ("static", "follows-item"), ("forgets", "undo-leads-back")):
            with self.subTest(query=query):
                config = {"url": f"tests/guided-tour/board.html?{query}", "open": [{"click": "#help"}], "launcher": "#help", "sizes": [[1000, 700]],
                          "steps": [{"id": "move", "do": [{"click": "[data-crate] .on"}], "undo": [{"click": "#undo"}]}]}
                if not query:
                    config["steps"] += [{"id": "open", "do": [{"click": "[data-crate=c1] .open"}]}, {"id": "day", "do": [{"click": "#day"}, {"click": "#days button >> nth=3"}]}]
                done = audit(config, "--json", "-")
                result = json.loads(done.stdout)["runs"][0]
                if check:
                    self.assertIn(check, {f["check"] for f in result["findings"]}, done.stdout)
                    continue
                self.assertEqual(result["findings"], [])
                for words in ("Undo", "used another item than the suggested one", "pressed the card with a menu or calendar open", "redrew the page under the guide"):
                    self.assertIn(words, result["did"])

    def test_a_practice_whose_result_never_comes_fails(self):
        done = audit(broken("none", steps=[{"id": "first", "target": "#target", "do": [{"click": "#target"}], "expect": "#never"}]))
        self.assertEqual(done.returncode, 1)
        self.assertIn("app-result", done.stdout)

    def test_bad_input_exits_2_with_a_next_step(self):
        cases = [
            ([], "Create one with --example"),
            (["/nowhere/audit.json"], "Cannot read"),
        ]
        for args, words in cases:
            done = run(*args)
            self.assertEqual(done.returncode, 2)
            self.assertIn(words, done.stderr)
        self.assertIn("The config needs: open", audit({"url": "x", "engine": "driver", "steps": [{"id": "a", "target": "#a"}]}).stderr)
        self.assertIn("Unknown action", audit({"url": "x", "open": [{"tap": "#a"}], "steps": [{"id": "a", "target": "#a"}]}).stderr)
        self.assertIn("takes two values", audit({"url": "x", "open": [{"select": "#a"}], "steps": [{"id": "a", "target": "#a"}]}).stderr)

    def test_help_and_example(self):
        self.assertIn("exit codes", run("--help").stdout)
        self.assertIn("steps", json.loads(run("--example").stdout))


class BrowserSide(BrowserCase):
    path = "tests/guided-tour/broken.html"

    def test_practice_can_choose_from_a_list_by_label_or_value(self):
        sys.path.insert(0, str(RUNNER.parent))
        self.addCleanup(sys.path.remove, str(RUNNER.parent))
        from audit_tour import act
        self.open()
        self.page.evaluate("document.body.innerHTML = '<select id=s><option value=>Pick</option><option value=c>Cairo</option><option value=t>Tanta</option></select>'")
        for wanted, value in (("Tanta", "t"), ("c", "c")):
            act(self.page, [{"select": ["#s", wanted]}])
            self.assertEqual(self.page.input_value("#s"), value)

    def test_runs_without_playwright_driving(self):
        for bug, is_ok in (("none", True), ("card-over", False)):
            page = self.open(f"{self.path}?bug={bug}")
            page.evaluate((SKILL / "scripts" / "tour-audit.js").read_text())
            page.focus("#start")
            result = page.evaluate("(engine) => GuidedAudit.run({ engine, open: '#start', launcher: '#start', steps: [{ id: 'a', target: '#target' }, { id: 'b', target: '#second' }] })", ENGINE)
            self.assertEqual(result["ok"], is_ok, result)


if __name__ == "__main__":
    unittest.main()
