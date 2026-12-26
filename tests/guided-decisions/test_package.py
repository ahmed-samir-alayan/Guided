"""Tests for the package itself: links, size, examples in the guides, coverage map, licence.

Run from the repository root: python3 -m unittest discover -s tests/guided-decisions
"""

import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "guided-decisions"
TEXTS = {path: path.read_text(encoding="utf-8") for path in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]}


def slug(title):
    return re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")


class Package(unittest.TestCase):
    def test_core_stays_lean(self):
        self.assertLessEqual(len(TEXTS[SKILL / "SKILL.md"].split()), 1600)

    def test_every_link_and_reference(self):
        for path, text in TEXTS.items():
            for target in re.findall(r"\]\((?!http)([^)#]+)", text):
                self.assertTrue((path.parent / target).exists(), f"{path.name}: {target}")
        core = TEXTS[SKILL / "SKILL.md"]
        for path in TEXTS:
            if path.parent.name == "references":
                self.assertIn(f"references/{path.name}", core)
                self.assertIn("Read this", text_start(path))

    def test_core_has_no_arabic(self):
        for path, text in TEXTS.items():
            self.assertIsNone(re.search(r"[\u0600-\u06ff]", text), path.name)

    def test_every_command_in_the_guides_exists(self):
        shown = "\n".join(TEXTS.values())
        for name in set(re.findall(r"scripts/(\w+\.py)", shown)):
            self.assertTrue((SKILL / "scripts" / name).is_file(), name)
        done = subprocess.run([sys.executable, str(SKILL / "scripts/check.py"), "--help"], capture_output=True, text=True, check=False)
        for command in set(re.findall(r"check\.py (\w+)", shown)):
            self.assertIn(command, done.stdout)
        done = subprocess.run([sys.executable, str(SKILL / "scripts/decide.py"), "--help"], capture_output=True, text=True, check=False)
        for command in set(re.findall(r"decide\.py (\w+)", shown)):
            self.assertIn(command, done.stdout)

    def test_every_script_answers_help(self):
        for path in (SKILL / "scripts").rglob("*.py"):
            done = subprocess.run([sys.executable, "-I", "-B", str(path), "--help"], capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, path.name)

    def test_licence(self):
        self.assertTrue((SKILL / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))
        for path in SKILL.rglob("*.py"):
            self.assertIn("SPDX-License-Identifier: MIT", path.read_text(encoding="utf-8"), path.name)

    def test_coverage_map_points_to_real_places(self):
        rows = json.loads((SKILL / "evals/coverage.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(rows), 40)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        for row in rows:
            self.assertEqual(set(row), {"id", "group", "situation", "handled_by", "proof"}, row)
            name, _, anchor = row["handled_by"].partition("#")
            path = SKILL / name
            self.assertTrue(path.exists(), row)
            if anchor:
                titles = {slug(t) for t in re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)}
                self.assertIn(anchor, titles, row["id"])
            kind, _, proof = row["proof"].partition(":")
            if kind == "test":
                file, _, test = proof.partition("::")
                source = (ROOT / file).read_text(encoding="utf-8")
                self.assertIn(f"def {test.split('.')[-1]}(", source, row["id"])
            elif kind == "eval":
                self.assertTrue((SKILL / "evals" / proof).is_dir(), row["id"])
            else:
                self.assertIn(kind, {"run", "none"}, row["id"])


def text_start(path):
    return TEXTS[path][:600]


if __name__ == "__main__":
    unittest.main()
