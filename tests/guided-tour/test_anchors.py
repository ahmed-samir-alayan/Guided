"""The static check must find removed anchors and keys, and admit what it cannot know."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "guided-tour" / "scripts" / "check_anchors.py"
APP = """<button id="save" className="btn primary">Save</button>
<div data-tour="filters"/> <Row data-tour={'export'} /> <p data-tour={name}>{"built"}</p>
<script>el.dataset.tour = 'late'</script>"""


class Anchors(unittest.TestCase):
    def check(self, tour, app=APP, locale=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src" / "node_modules").mkdir(parents=True)
            (root / "src" / "app.jsx").write_text(app, encoding="utf-8")
            (root / "src" / "node_modules" / "x.js").write_text('<i id="gone">', encoding="utf-8")
            (root / "src" / "tour.js").write_text(tour, encoding="utf-8")
            args = [sys.executable, str(SCRIPT), "--tour", str(root / "src/tour.js"), "--src", str(root / "src")]
            if locale is not None:
                (root / "ar.json").write_text(locale, encoding="utf-8")
                args += ["--locales", str(root / "ar.json")]
            return subprocess.run(args, capture_output=True, text=True, timeout=20)

    def test_finds_ids_attributes_classes_and_dataset(self):
        done = self.check("""[{ target: '#save' }, { target: '[data-tour="filters"]' }, { element: "[data-tour=export]" }, { target: '.primary' }, { target: '[data-tour=late]' }]""")
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "5 found, 0 missing, 0 unsure, 0 not checked"))

    def test_reports_a_removed_anchor_with_its_line(self):
        done = self.check("[\n{ target: '#save' },\n{ target: '#gone' }]")
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stdout, r"missing  .*tour\.js:3  #gone")

    def test_does_not_accept_a_longer_name(self):
        self.assertEqual(self.check("{ target: '#sav' }").returncode, 1)
        self.assertEqual(self.check("{ target: '#save-all' }").returncode, 1)

    def test_admits_dynamic_anchors(self):
        done = self.check("[{ target: '[data-tour=built]' }, { target: () => ref.current }, { target: `#row-${id}` }]")
        self.assertEqual(done.returncode, 0)
        self.assertIn("0 found, 0 missing, 1 unsure, 2 not checked", done.stdout)

    def test_checks_locale_keys(self):
        tour = "[{ target: '#save', title: t('tour.save.title'), body: t('tour.save.body') }]"
        done = self.check(tour, locale='{"tour": {"save": {"title": "حفظ"}}}')
        self.assertEqual(done.returncode, 1)
        self.assertIn("tour.save.body in", done.stdout)
        self.assertNotIn("tour.save.title", done.stdout)

    def test_bad_input_exits_2(self):
        self.assertEqual(self.check("nothing here").returncode, 2)
        self.assertEqual(self.check("{ target: '#save' }", locale="{").returncode, 2)


if __name__ == "__main__":
    unittest.main()
