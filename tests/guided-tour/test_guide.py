"""guide.py: one command to begin, one to prove, and the audit of saves that go over the network."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from browser import SKILL
from test_survey import HERE, free_port, run

GUIDE = SKILL / "scripts" / "guide.py"
APP = HERE / "small_app"
WORDS = {"openTitle": "Start here", "saveTitle": "Name the tool", "field1": "The name on the tag.", "field2": "Where it hangs.",
         "resultTitle": "It is on the list", "resultBody": "New tools come first.", "resultElseTitle": "Tools show up here", "resultElseBody": "Yours comes first once you save it."}


class Guide(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app, self.work = Path(folder.name) / "app", Path(folder.name) / "work"
        shutil.copytree(APP, self.app)

    def guide(self, *args):
        return run(*args, script=GUIDE)

    def begin(self, *extra):
        return self.guide("start", "index.html", "--serve", self.app, "--after", '[{"click": "#add"}]', "--work", self.work, *extra)

    def answer(self):
        sheet = self.work / "worksheet.md"
        sheet.write_text(re.sub(r"Answer:\n", "Answer: decided with the owner\n", sheet.read_text(encoding="utf-8")), encoding="utf-8")

    def test_from_the_request_to_the_proof(self):
        done = self.begin("--into", self.app)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Launcher: #help", done.stdout)
        refused = self.guide("check", "--work", self.work)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("REFUSED", refused.stdout)
        self.assertIn("worksheet: who-may has no answer", refused.stdout)
        code = self.app / "tour.js"
        text = code.read_text(encoding="utf-8")
        self.assertIn('"saveBody": "Press Save tool."', text)  # the exact label
        for key, words in WORDS.items():
            text = re.sub(rf'"{key}": "TODO[^"]*"', f'"{key}": "{words}"', text)
        code.write_text(text, encoding="utf-8")
        self.assertIn("REFUSED", self.guide("check", "--work", self.work).stdout)
        self.answer()
        passed = self.guide("check", "--work", self.work)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertEqual(passed.stdout.count("PASS"), 3)
        self.assertTrue((self.work / "shots" / "sheet.png").exists())
        self.assertEqual(sorted(p.name for p in self.app.iterdir()), ["guided-tour.one.js", "index.html", "tour.js"])

    def test_questions_carry_evidence_and_only_what_the_app_raises(self):
        self.begin()
        sheet = (self.work / "worksheet.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (\S+)", sheet, re.M), ["phone-differs", "who-may", "full-or-refused"])
        self.assertIn("index.html:", sheet)
        self.assertIn("#swipe-hint", sheet)

    def test_without_into_the_project_is_untouched(self):
        before = (self.app / "index.html").read_text(encoding="utf-8")
        self.begin()
        self.assertEqual([p.name for p in self.app.iterdir()], ["index.html"])
        self.assertEqual((self.app / "index.html").read_text(encoding="utf-8"), before)

    def test_one_hint_stays_light(self):
        done = self.begin("--pattern", "hint", "--target", "#export", "--into", self.app)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("NEXT  0 questions", done.stdout)
        code = self.app / "tour.js"
        text = code.read_text(encoding="utf-8")
        self.assertEqual(text.count("TODO"), 2)
        self.assertNotIn("fields", text)
        code.write_text(re.sub(r'"hintBody": "TODO[^"]*"', '"hintBody": "A file for your spreadsheet."', re.sub(r'"hintTitle": "TODO[^"]*"', '"hintTitle": "Take the list with you"', text)), encoding="utf-8")
        passed = self.guide("check", "--work", self.work)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)

    def test_an_app_with_a_tour_library_gets_no_second_one(self):
        (self.app / "package.json").write_text('{"dependencies": {"driver.js": "^1.14.0"}}', encoding="utf-8")
        done = self.begin("--into", self.app)
        self.assertIn("Nothing copied: the app has driver.js", done.stdout)
        self.assertFalse((self.app / "tour.js").exists())

    def test_a_checklist_gets_the_extras(self):
        done = self.begin("--pattern", "checklist", "--into", self.app)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("createChecklist", (self.app / "guided.js").read_text(encoding="utf-8"))
        self.assertIn("load", (self.app / "setup-list.js").read_text(encoding="utf-8"))
        sheet = (self.work / "worksheet.md").read_text(encoding="utf-8")
        for name in ("own-rule", "waits-for-others", "who-may", "finished-or-paused", "hide-with-account"):
            self.assertIn(f"## {name}", sheet)
        self.assertEqual(json.loads((self.work / "audit.json").read_text(encoding="utf-8"))["kind"], "checklist")
        self.assertIn("REFUSED", self.guide("check", "--work", self.work).stdout)

    def test_news_draft_is_wired_and_the_audit_tracks_the_right_file(self):
        page = self.app / "index.html"
        original = page.read_text(encoding="utf-8")
        page.write_text(original.replace("<body>", '<body><button id="news">What’s new</button>'), encoding="utf-8")
        done = self.begin("--pattern", "whatsnew", "--into", self.app)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        draft = self.app / "news.js"
        source = draft.read_text(encoding="utf-8")
        self.assertIn('document.querySelector("#news")', source)
        self.assertIn("news.open()", source)
        self.assertIn("exists already", self.begin("--pattern", "whatsnew", "--into", self.app).stderr)
        config = json.loads((self.work / "audit.json").read_text(encoding="utf-8"))
        self.assertEqual(config["launcher"], "#news")
        self.assertEqual(config["dot"], ":is(#news) > .gt-badge")
        self.answer()
        refused = self.guide("check", "--work", self.work)
        self.assertIn("REFUSED", refused.stdout)
        self.assertIn("news.js:", refused.stdout)
        for old, new in (("TODO: release date", "2026-12-10"), ("TODO: earlier release date", "2026-12-01"),
                         ("TODO: what changed", "Export readings"), ("TODO: how it helps", "Keep a copy of the readings.")):
            source = source.replace(old, new)
        draft.write_text(re.sub(r"// TODO:[^\n]*", "", source), encoding="utf-8")
        page.write_text(page.read_text(encoding="utf-8").replace(
            "</body>", '<script src="guided.js"></script><script src="news.js"></script></body>'), encoding="utf-8")
        (self.app / "setup-list.js").write_text("// TODO: an unrelated draft", encoding="utf-8")
        passed = self.guide("check", "--work", self.work)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertIn("read once", passed.stdout)

    def test_news_without_its_own_button_does_not_reuse_help(self):
        done = self.begin("--pattern", "whatsnew", "--into", self.app)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        config = json.loads((self.work / "audit.json").read_text(encoding="utf-8"))
        self.assertTrue(config["launcher"].startswith("TODO"))
        self.assertNotIn('document.querySelector("#help")', (self.app / "news.js").read_text(encoding="utf-8"))

    def test_a_board_gets_a_draft_that_follows_the_item(self):
        text = (HERE / "board.html").read_text(encoding="utf-8")
        page = text[:text.index("  const crate = (id) =>")].replace("  import { createTour } from '../../skills/guided-tour/assets/guided-tour.js';\n", "").replace('type="module"', "") + "</script></body></html>"
        (self.app / "index.html").write_text(page, encoding="utf-8")
        done = self.guide("start", "index.html", "--serve", self.app, "--into", self.app, "--work", self.work)
        self.assertEqual(done.returncode, 0, done.stderr)
        code = self.app / "tour.js"
        text = code.read_text(encoding="utf-8")
        self.assertIn('items: "[data-crate]"', text)
        self.assertIn("for: 'mouse'", text)
        self.assertIn('"moveAlso": "Without a mouse, press Move on."', text)
        code.write_text(re.sub(r'"TODO[^"]*"', '"Look at the crate"', text), encoding="utf-8")
        config = self.work / "audit.json"
        config.write_text(re.sub(r'"TODO: the actions that undo.*"', '{"click": "#undo"}', config.read_text(encoding="utf-8")), encoding="utf-8")
        self.answer()
        passed = self.guide("check", "--work", self.work)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertIn("used another item than the suggested one", passed.stdout)

    def test_a_guide_built_by_hand_is_checked_too(self):
        done = self.begin("--by-hand", "--into", self.app)
        self.assertIn("Nothing copied", done.stdout)
        self.assertEqual([p.name for p in self.app.iterdir()], ["index.html"])
        page = self.app / "index.html"
        page.write_text(page.read_text(encoding="utf-8").replace("<p><button class=\"main\" id=\"add\">", """<div id="guide" hidden tabindex="-1" style="padding:12px;border-inline-start:4px solid #234b7a"><p>Press Add a tool. A short form opens.</p><button id="leave" style="min-width:60px">Close</button></div>
<script>const hint = (is) => { guide.hidden = !is; (is ? guide : help).focus(); }; addEventListener('load', () => { help.onclick = () => hint(true); leave.onclick = () => hint(false); add.addEventListener('click', () => { if (!guide.hidden) guide.hidden = true; }); addEventListener('keydown', (e) => { if (e.key === 'Escape' && !guide.hidden) hint(false); }); });</script>
<p><button class="main" id="add">"""), encoding="utf-8")
        config = {"url": "index.html", "engine": {"card": "#guide", "exit": "#leave"}, "open": [{"click": "#help"}], "launcher": "#help", "steps": [{"id": "add", "target": "#add", "do": [{"click": "#add"}], "expect": "#name"}]}
        (self.work / "audit.json").write_text(json.dumps(config), encoding="utf-8")
        self.answer()
        passed = self.guide("check", "--work", self.work)
        self.assertNotIn("Traceback", passed.stderr)
        self.assertIn("PASS  1280x800-ltr", passed.stdout, passed.stdout + passed.stderr)

    def test_bad_input_exits_2(self):
        for args, words in ((["check", "--work", self.work], "is missing"), (["start", "index.html", "--serve", self.app, "--pattern", "hint"], "needs --target"),
                            (["start", "index.html", "--serve", self.app, "--pattern", "hint", "--target", "#nope"], "is not one of the controls"),
                            (["start", "index.html", "--serve", self.app, "--after", "["], "JSON list")):
            with self.subTest(words=words):
                done = self.guide(*args)
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(words, done.stderr)
        self.begin("--into", self.app)
        self.assertIn("exists already", self.begin("--into", self.app).stderr)


class NetworkSaves(unittest.TestCase):
    """The auditor fails the app's own request, then answers it late."""

    def audit(self, bug=""):
        port = free_port()
        config = {"url": f"http://127.0.0.1:{port}/", "open": [{"click": "#help"}], "launcher": "#help", "sizes": [[900, 700]],
                  "steps": [{"id": "open", "do": [{"click": "#add"}]}, {"id": "save", "do": [{"fill": ["#name", "Saw"]}, {"click": "#save"}], "expect": "#list li"}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            done = run(path, "--json", "-", "--run", f"{sys.executable} server.py {port} {SKILL / 'assets' / 'guided-tour.one.js'} {bug}", "--app", HERE / "server_app", script=SKILL / "scripts" / "audit_tour.py")
        return json.loads(done.stdout)["runs"][0], done

    def test_a_sound_guide_survives_a_failed_and_a_late_save(self):
        result, done = self.audit()
        self.assertEqual(result["findings"], [], done.stderr)
        self.assertIn("a failed save, then a good one", result["did"])
        self.assertIn("left during a slow save and started again", result["did"])
        self.assertIn("cancelled the form", result["did"])
        self.assertEqual(sorted(p.name for p in (HERE / "server_app").iterdir()), ["server.py"])

    def test_the_app_never_hears_a_press_on_the_card(self):
        result, done = self.audit("drawer")  # this app closes its form on any press outside, listening on window in the capture phase
        self.assertEqual(result["findings"], [], done.stdout)

    def test_faults_with_saves_are_named(self):
        for bug, check in (("click", "failure-stays"), ("stale", "late-save")):
            with self.subTest(bug=bug):
                result, done = self.audit(bug)
                self.assertIn(check, {f["check"] for f in result["findings"]}, done.stdout)


if __name__ == "__main__":
    unittest.main()
