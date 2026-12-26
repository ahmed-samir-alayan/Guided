"""Tests for brief.py. The page itself was also looked at in a browser, in both languages.

Run from the repository root: python3 -m unittest discover -s tests/guided-decisions
"""

from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "guided-decisions"
SCRIPT, EXAMPLES = SKILL / "scripts" / "brief.py", SKILL / "assets" / "examples"
VOID = {"meta", "br", "line", "rect", "circle", "polyline"}


class Tree(HTMLParser):
    """Collect tags and text, and fail on tags that are not closed in order."""

    def __init__(self):
        super().__init__()
        self.open, self.tags, self.words, self.attributes = [], [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes += attrs
        if tag not in VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes += attrs

    def handle_endtag(self, tag):
        assert self.open and self.open.pop() == tag, f"</{tag}> does not match"

    def handle_data(self, data):
        self.words.append(data)


def example(name="brief"):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def make(data, folder, name="page.html"):
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), "-", "--out", str(Path(folder) / name)],
                          input=json.dumps(data, ensure_ascii=False), capture_output=True, text=True, timeout=60, check=False)
    page = Path(folder) / name
    return done, page.read_text(encoding="utf-8") if page.exists() else None


class Brief(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def page(self, data, code=0):
        done, html = make(data, self.folder.name)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        if html is None:
            return done, None
        tree = Tree()
        tree.feed(html)
        self.assertEqual(tree.open, [])
        return done, tree

    def test_english_and_arabic_examples(self):
        for name, lang, way, words in (("brief", "en", "ltr", ("Where the answer changes", "Changes at 3,117", "Finance director")),
                                       ("brief-ar", "ar", "rtl", ("متى تتغير الإجابة", "تتغير عند 3,117", "مدير المالية"))):
            _, tree = self.page(example(name))
            text = " ".join(tree.words)
            self.assertIn(("lang", lang), tree.attributes)
            self.assertIn(("dir", way), tree.attributes)
            for word in (*words, "7,116", "8,232"):
                self.assertIn(word, text)
            self.assertNotIn("year_cost", text)

    def test_page_is_self_contained(self):
        make(example(), self.folder.name)
        html = (Path(self.folder.name) / "page.html").read_text(encoding="utf-8")
        for part in ("http://", "https://", "<script", "url(", "@import", "<link", "src="):
            self.assertNotIn(part, html)

    def test_text_cannot_become_markup(self):
        data = example()
        bad = "<script>alert(1)</script>\"'><img src=x onerror=1>"
        data["brief"].update(call=bad, title=bad, why=[bad])
        data["options"] = {(bad if name == "Vendor B" else name): fields for name, fields in data["options"].items()}
        data["labels"] = {"tickets": bad, "USD": bad}
        data["approval"]["needed"][-1]["who"] = bad
        _, tree = self.page(data)
        self.assertNotIn("script", tree.tags)
        self.assertNotIn("img", tree.tags)

    def test_wrong_number_is_reported(self):
        data = example()
        data["brief"]["why"] = ["It saves 1,216 USD."]
        done, _ = self.page(data, 1)
        self.assertIn("1,216 is not in the sums", done.stdout)

    def test_open_approval_is_filled_from_the_file(self):
        data = example()
        self.assertIn("Open", " ".join(self.page(data)[1].words))
        data["approval"] = {"on_file": {"by": "Dina", "option": "Vendor B", "limit": 9000}}
        self.assertIn("Given", " ".join(self.page(data)[1].words))
        del data["approval"]
        self.assertIn("nobody is named", self.page(data, 1)[0].stdout)

    def test_every_kind_makes_a_page(self):
        words = {"call": "Do it.", "why": ["Because."], "first": "Start.", "changes": ["Something."]}
        for kind in ("mix", "sum", "rank", "stages", "test", "forecast", "rate"):
            with self.subTest(kind=kind):
                done, tree = self.page({**example(kind), "brief": words}, 1 if kind == "mix" else 0)
                self.assertEqual("svg" in tree.tags, kind not in ("sum", "forecast", "rate"), done.stdout)

    def test_no_flip_gives_bars(self):
        data = example()
        for option in data["options"].values():
            option["per_ticket"] = 0
        data["brief"].update(why=["It is the cheapest."], cost="", changes=["A new price."])
        self.assertIn("svg", self.page(data)[1].tags)

    def test_refusals_write_nothing(self):
        for change, text in (({"call": ""}, "missing"), ({"call": "x" * 141}, "at most 140"), ({"why": ["a"] * 4}, "1 to 3"),
                             ({"lang": "fr"}, "en or ar"), ({"approvals": [{"who": "x", "status": "maybe"}]}, "open or given"),
                             ({"extra": 1}, "unknown field"), ({"why": "text"}, "1 to 3 sentences")):
            data = example()
            data["brief"].update(change)
            done, tree = self.page(data, 2)
            self.assertIn(text, done.stderr)
            self.assertIsNone(tree)
        self.assertIn('Add a "brief" object', self.page(example("compare"), 2)[0].stderr)

    def test_other_files_are_never_overwritten(self):
        target = Path(self.folder.name) / "page.html"
        target.write_text("<p>mine</p>", encoding="utf-8")
        done, _ = make(example(), self.folder.name)
        self.assertEqual(done.returncode, 2)
        self.assertEqual(target.read_text(encoding="utf-8"), "<p>mine</p>")
        target.unlink()
        self.assertEqual(make(example(), self.folder.name)[0].returncode, 0)
        self.assertEqual(make(example(), self.folder.name)[0].returncode, 0)  # its own page is replaced


if __name__ == "__main__":
    unittest.main()
