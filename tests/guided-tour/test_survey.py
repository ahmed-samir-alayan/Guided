"""The survey reads a page as a person sees it, and the shared runner leaves nothing in the project."""
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from browser import REPO, SKILL

SURVEY = SKILL / "scripts" / "survey.py"
PAGE = "tests/guided-tour/survey.html"
HERE = Path(__file__).resolve().parent


def run(*args, script=SURVEY):
    return subprocess.run([sys.executable, "-B", str(script), *map(str, args)], capture_output=True, text=True, timeout=90)


def read(*args):
    done = run(PAGE, "--serve", REPO, "--json", "-", *args)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def free_port():
    with socket.socket() as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


class Survey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = read("--after", '[{"click": "#add"}]')
        cls.first = cls.parts[0]
        cls.controls = {c["selector"]: c for c in cls.first["controls"]}

    def test_labels_are_what_people_read(self):
        self.assertEqual(self.controls["#add"]["label"], "أضف أداة")
        self.assertEqual(self.controls["#export"]["label"], "EXPORT LIST")  # capitals come from CSS
        self.assertIn("no name", self.controls["#icon"]["notes"])
        self.assertEqual(self.controls["#name"]["label"], "الاسم")

    def test_hidden_controls_say_where_and_what_opens_them(self):
        self.assertIn("hidden in #form, opened by #add", self.controls["#name"]["notes"])
        after = {c["selector"]: c for c in self.parts[1]["controls"] if c["isShown"]}
        self.assertIn("#name", after)

    def test_twins_and_weak_selectors_are_marked(self):
        self.assertTrue(any("selector matches 2" in note for note in self.controls['[data-tour="save"]']["notes"]))
        self.assertTrue(any("also exists in a hidden place" in note for note in self.parts[1]["notes"]))
        self.assertFalse(any("radix" in selector for selector in self.controls))

    def test_risky_and_help_controls_are_marked_in_arabic_too(self):
        risky = [c["label"] for c in self.first["controls"] if c["isRisky"]]
        self.assertEqual(risky, ["حذف الكل"])
        self.assertTrue(self.controls["#help"]["isHelp"])

    def test_page_facts_and_the_look(self):
        self.assertEqual((self.first["page"]["lang"], self.first["page"]["dir"]), ("ar", "rtl"))
        self.assertTrue(self.first["page"]["sticky"])
        self.assertEqual(self.first["look"]["primary"]["class"], "btn")
        self.assertIn("--gt-accent: var(--brand)", self.first["look"]["guideCss"])
        self.assertIn("--gt-bg: var(--surface)", self.first["look"]["guideCss"])

    def test_the_draft_opens_the_form_first_and_ties_the_result_to_the_save(self):
        stops = self.first["stops"]
        self.assertEqual([s["id"] for s in stops], ["open", "save", "result"])
        self.assertEqual(stops[0]["target"], "#add")
        self.assertEqual(stops[1]["label"], "حفظ الأداة")
        self.assertEqual([f["target"] for f in stops[1]["fields"]], ["#name", "#shelf"])
        self.assertTrue(stops[1]["fields"][1]["optional"])
        self.assertEqual(stops[2]["after"], "save")

    def test_text_output_is_short_and_shares_no_secret(self):
        done = run(PAGE, "--serve", REPO)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertLess(len(done.stdout), 6000)
        self.assertNotIn("very-secret", done.stdout)
        self.assertIn("#tools  ul, EMPTY now", done.stdout)

    def test_bad_input_exits_2(self):
        for args, words in (
            (["page.html"], "use --serve"), ([PAGE, "--serve", "/nowhere"], "needs a folder"), ([PAGE, "--serve", REPO, "--after", "{"], "JSON list"),
            ([PAGE, "--serve", REPO, "--after", '[{"tap": "#a"}]'], "Unknown action"), (["http://127.0.0.1:9/", "--run", "x"], "belong together"),
            ([PAGE, "--serve", REPO, "--after", '[{"click": "#gone"}]'], "--after did not work"),
        ):
            with self.subTest(args=args):
                done = run(*args)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn(words, done.stderr)
                self.assertNotIn("Traceback", done.stderr)


class RunningCopy(unittest.TestCase):
    def test_starts_a_copy_stops_it_and_leaves_the_project_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder) / "app"
            shutil.copytree(HERE / "server_app", app)
            port = free_port()
            done = run(f"http://127.0.0.1:{port}/", "--run", f"{sys.executable} server.py {port}", "--app", app)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('"Add a tool"', done.stdout)
            self.assertEqual([p.name for p in app.iterdir()], ["server.py"])
            with socket.socket() as one:
                self.assertNotEqual(one.connect_ex(("127.0.0.1", port)), 0, "the server is still running")

    def test_a_command_that_dies_shows_its_last_lines(self):
        done = run(f"http://127.0.0.1:{free_port()}/", "--run", f"{sys.executable} -c 'raise SystemExit(\"no database\")'", "--app", HERE / "server_app")
        self.assertEqual(done.returncode, 2)
        self.assertIn("no database", done.stderr)

    def test_an_address_in_use_is_not_taken_over(self):
        with socket.socket() as one:
            one.bind(("127.0.0.1", 0))
            one.listen()
            port = one.getsockname()[1]
            import threading

            def answer():
                line, _ = one.accept()
                line.recv(500)
                line.sendall(b"HTTP/1.0 200 OK\r\n\r\nhi")
                line.close()
            threading.Thread(target=answer, daemon=True).start()
            done = run(f"http://127.0.0.1:{port}/", "--run", "true", "--app", HERE / "server_app")
        self.assertEqual(done.returncode, 2)
        self.assertIn("already answers", done.stderr)


if __name__ == "__main__":
    unittest.main()
