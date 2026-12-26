"""Behavior tests for scripts/walk.py and assets/page-check.js in a real browser. Skipped when there is none."""

import json
import os
import subprocess
import sys
import time
import unittest
from unittest import mock

import desk_app
from helpers import SCRIPTS, TempRepo, run

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import walk  # noqa: E402

try:
    walk.find_browser()
    BROWSER = True
except walk.BadInput:
    BROWSER = False


@unittest.skipUnless(BROWSER, "no Chrome, Edge, or Chromium")
class Walks(TempRepo):
    def setUp(self):
        super().setUp()
        self.server, self.base = desk_app.serve()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.out = self.root.parent / "shots"

    def walk(self, steps, people=None, code=0, args=()):
        done = run("walk.py", "-", "--out", self.out, "--wait", "2", *args, stdin=json.dumps({"base": self.base, "people": people or {}, "steps": steps}), timeout=120)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        return done.stdout + done.stderr

    def send(self, title="Taxi"):
        return [{"as": "sara", "open": "/"}, {"fill": "Title", "with": title}, {"choose": "Type", "with": "Travel"}, {"fill": "Day", "with": "2026-03-02"}, {"click": "Send claim"}, {"see": f"{title} (tr, 2026-03-02): sent"}]

    def test_two_people_and_a_screen_opened_earlier(self):
        people = {"sara": {"session": {"user": "sara"}, "storage": {"note": "older note"}}, "omar": {"cookies": {"sid": "omar"}}, "laila": {"session": {"user": "laila"}}}
        out = self.walk([*self.send("Taxi"), *self.send("Paper")[1:], {"see": ["Signed in as sara", "older note"]},
                         {"as": "omar", "open": "/"}, {"see": "Signed in as omar"}, {"as": "laila", "open": "/"}, {"see": "Paper"},
                         {"as": "omar"}, {"dialog": "accept", "with": "No receipt"}, {"click": "Decline", "in": "Paper"}, {"see": "Paper (tr, 2026-03-02): declined because No receipt"},
                         {"as": "laila"}, {"click": "Approve", "in": "Paper"}, {"see": "already declined"},
                         {"as": "sara", "reload": True}, {"see": ["No receipt", "Taxi (tr, 2026-03-02): sent"]}, {"not": ": approved"}, {"check": [360]}, {"shot": "end"}], people)
        self.assertIn("answered 409", out)
        self.assertTrue((self.out / "end.png").read_bytes().startswith(b"\x89PNG"))

    def test_an_unanswered_prompt_is_dismissed_and_told(self):
        out = self.walk([*self.send(), {"click": "Decline"}, {"see": "A reason is needed"}])
        self.assertIn('a prompt box asked "Reason?" and was dismissed', out)

    def test_it_waits_for_a_late_control(self):
        self.walk([{"open": "/"}, {"click": "Late button"}])

    def test_failures_stop_and_explain(self):
        for step, says in (({"click": "Approve all"}, "not found. On screen: "), ({"click": "Closed action"}, "disabled"), ({"click": "Covered action"}, "covered by i.veil"),
                           ({"see": "Paid"}, "does not show 'Paid'"), ({"not": "Claims"}, "still shows"), ({"choose": "Type", "with": "Hotel"}, "has no option Hotel"),
                           ({"fill": "Day", "with": "2/3/2026"}, "standard format")):
            with self.subTest(step=step):
                out = self.walk([{"open": "/"}, step, {"see": "Claims"}], code=1)
                self.assertIn(says, out)
                self.assertIn("1 of 3 steps done, 1 not run", out)

    def test_two_equal_controls_need_a_row(self):
        out = self.walk([*self.send("Taxi"), *self.send("Paper")[1:], {"click": "Approve"}], code=1)
        self.assertIn('2 controls have this name. Add "in"', out)

    @unittest.skipIf(os.name == "nt", "needs signals")
    def test_a_stopped_run_closes_its_browser(self):
        self.write({"steps.json": json.dumps({"base": self.base, "steps": [{"open": "/"}, {"click": "Never there"}]})})
        temp = self.root.parent / "temp"
        temp.mkdir()
        process = subprocess.Popen([sys.executable, str(SCRIPTS / "walk.py"), str(self.root / "steps.json"), "--wait", "60"], env=dict(os.environ, TMPDIR=str(temp)),
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stop = time.time() + 30
        while not list(temp.glob("guided-walk-*/DevToolsActivePort")) and time.time() < stop:
            time.sleep(0.1)
        time.sleep(1)
        process.terminate()
        process.communicate(timeout=30)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(list(temp.glob("guided-walk-*")), [])

    def test_interrupted_start_releases_the_temporary_profile(self):
        temp = self.root.parent / "startup-profile"
        temp.mkdir()
        spec = {"base": self.base, "steps": [{"open": "/"}]}
        with mock.patch.object(walk.tempfile, "tempdir", str(temp)):
            with mock.patch.object(walk, "Socket", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    walk.run(spec, None, None, 1)
        self.assertEqual(list(temp.iterdir()), [])

    def test_script_errors_fail_the_step(self):
        self.assertIn("script error: ReferenceError", self.walk([{"open": "/broken"}], code=1))

    def test_an_address_alone_checks_two_widths(self):
        done = run("walk.py", self.base + "/")
        self.assertIn("at 360px", done.stdout)
        self.assertIn("at 1280px", done.stdout)
        self.assertEqual(done.returncode, 0, done.stdout)

    def page(self, body, lang='lang="en"'):
        self.write({"page.html": f"<!doctype html><html {lang}><meta charset=utf-8><body style=\"font:16px sans-serif\">{body}</body></html>"})
        done = run("walk.py", self.root / "page.html")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        return done.stdout

    def test_page_check_finds_real_faults(self):
        cells = "".join(f"<td style='min-width:120px'>c{i}</td>" for i in range(6))
        out = self.page(f"<table id=t><tr>{cells}</tr></table><p>Total: NaN</p><p>claim.status.cancelled</p><p>{{{{name}}}}</p><button></button><input placeholder=Search><i id=x>a</i><i id=x>b</i>"
                        "<p style='color:#bbb'>Faint text</p><img src=none.png><div style='width:60px;overflow:hidden;white-space:nowrap'>A very long line of text</div>")
        for text in ("wider than the 360px screen, because of table#t", 'raw value on screen: "Total: NaN"; "claim.status.cancelled"; "{{name}}"', "control without a name", "named only by its placeholder",
                     "one id used twice: x", "low contrast", "picture without alt text", "cut off"):
            self.assertIn(text, out)

    def test_page_check_is_quiet_on_a_sound_page(self):
        cells = "".join(f"<td style='min-width:120px'>c{i}</td>" for i in range(6))
        out = self.page(f"<h1>Claims for example.com</h1><div style='overflow-x:auto'><table><tr>{cells}</tr></table></div><label>Search <input></label> <button>Send v2.0</button><p>Nullable is a word.</p>")
        self.assertIn("0 problems, 0 to look at", out)

    def test_right_to_left(self):
        body = "<h1>طلبات الصيانة</h1><p>قسم أول</p><p>قسم ثان</p><p>قسم ثالث</p><p>لا توجد طلبات</p><button>Cancel request</button><p>C-12</p>"
        wrong, right = self.page(body, 'lang="ar"'), self.page(body, 'lang="ar" dir="rtl"')
        self.assertIn("the page direction is left to right", wrong)
        self.assertNotIn("the page direction", right)
        self.assertIn('Latin text on this page: "Cancel request"', right)
        self.assertNotIn("C-12", right)
        wide = self.page("<h1>طلبات</h1><p>نص</p><table dir=rtl id=t><tr>" + "<td style='min-width:120px'>خلية</td>" * 6 + "</tr></table>", 'lang="ar" dir="rtl"')
        self.assertIn("because of table#t", wide)


class BadInput(TempRepo):
    def test_other_hosts_are_refused_before_a_browser_starts(self):
        for address in ("https://example.com/", "http://localhost.example.com/", "http://192.168.1.5/"):
            done = run("walk.py", address)
            self.assertEqual(done.returncode, 2)
            self.assertIn("is not this computer", done.stderr)

    def test_bad_steps_exit_2(self):
        base = {"base": "http://localhost:1"}
        for spec, says in ((base, "needs 'base' and a list"), ({**base, "steps": [{"clik": "x"}]}, "step 1 needs one of"), ({**base, "steps": [{"open": "/", "click": "x"}]}, "step 1 needs one of"),
                           ({**base, "people": {"a": {}}, "steps": [{"as": "b", "open": "/"}]}, "no person named 'b'")):
            done = run("walk.py", "-", stdin=json.dumps(spec))
            self.assertEqual(done.returncode, 2)
            self.assertIn(says, done.stderr)
        self.assertEqual(run("walk.py", self.root / "none.json").returncode, 2)
        self.assertEqual(run("walk.py", "http://localhost:1/", "--widths", "a").returncode, 2)
        self.assertIn('"steps"', run("walk.py", "--help").stdout)

    def test_without_a_browser_it_says_what_to_do(self):
        old = walk.BROWSERS
        walk.BROWSERS = []
        try:
            os.environ.pop("CHROME_PATH", None)
            with self.assertRaisesRegex(walk.BadInput, "page-check.js"):
                walk.find_browser()
        finally:
            walk.BROWSERS = old


if __name__ == "__main__":
    unittest.main()
