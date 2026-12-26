"""The one-file build: current, small, and working from a page opened by double-click."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from browser import SKILL, BrowserCase

BUILDER = SKILL / "scripts" / "build_one_file.py"
READY = SKILL / "assets" / "guided-tour.one.js"
PAGE = """<!doctype html><meta charset=utf-8><button id=help>Help</button> <button id=a>Add</button>
<script src="guided.js"></script><script>
const tour = GuidedTour.createTour({ id: 't', launcher: () => help, steps: [{ id: 'a', target: '#a', title: 'Add', body: 'Press Add.' }, { id: 'b', target: '#help', title: 'Help', body: 'x' }] });
help.onclick = () => tour.start();
</script>"""


def run(*args):
    return subprocess.run([sys.executable, str(BUILDER), *map(str, args)], capture_output=True, text=True, timeout=60)


class OneFile(BrowserCase):
    def test_the_shipped_file_matches_its_parts(self):
        sys.path.insert(0, str(BUILDER.parent))
        self.addCleanup(sys.path.remove, str(BUILDER.parent))
        import build_one_file
        self.assertIn(build_one_file.mark(), READY.read_text(encoding="utf-8")[:300], "rebuild assets/guided-tour.one.js")

    def test_it_stays_under_its_size(self):
        self.assertLess(READY.stat().st_size, 52 * 1024)

    def test_runs_from_a_file_address_shipped_and_freshly_built(self):
        with tempfile.TemporaryDirectory() as folder:
            fresh = Path(folder) / "fresh.js"
            self.assertEqual(run("--extras", "--out", fresh).returncode, 0)
            for source in (READY, fresh):
                with self.subTest(source=source.name):
                    shutil.copy(source, Path(folder) / "guided.js")
                    (Path(folder) / "index.html").write_text(PAGE, encoding="utf-8")
                    page = self.browser.new_page()
                    self.addCleanup(page.close)
                    page.goto((Path(folder) / "index.html").as_uri())
                    page.click("#help")
                    page.wait_for_selector(".gt-layer[data-gt-status=active]")
                    self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.gt-card')).position"), "fixed")
                    page.keyboard.press("Escape")
                    page.wait_for_selector(".gt-layer", state="detached")
            self.assertEqual(page.evaluate("Object.keys(GuidedTour).length"), 9)

    def test_bad_input_says_what_to_do(self):
        self.assertEqual(run("--out", "/nowhere/x.js").returncode, 2)
        done = run("--minify=/nowhere/terser", "--out", "-")
        self.assertEqual(done.returncode, 2)
        self.assertIn("leave --minify out", done.stderr)


if __name__ == "__main__":
    unittest.main()
