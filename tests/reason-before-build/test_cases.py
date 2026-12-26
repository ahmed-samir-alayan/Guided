"""Tests for scripts/cases.py and the case tables it reads."""

import re
import unittest

from helpers import SCRIPTS, run

REFERENCES = SCRIPTS.parent / "references"


class Cases(unittest.TestCase):
    def test_without_a_kind_it_lists_all(self):
        done = run("cases.py")
        self.assertEqual((done.returncode, len(done.stdout.splitlines())), (0, 24))
        self.assertIn("status", done.stdout)

    def test_prints_only_the_kinds_asked_for(self):
        done = run("cases.py", "status", "list")
        self.assertEqual(re.findall(r"^## (\w+)", done.stdout, re.M), ["status", "list"])
        self.assertLess(len(done.stdout), 7000)

    def test_other_names_lead_to_the_kind(self):
        for word, kind in {"permissions": "role", "cron": "schedule", "csv": "export", "cancel": "status", "Arabic": "language", "pagination": "list", "email": "notify", "undo": "delete"}.items():
            self.assertIn(f"## {kind}:", run("cases.py", word).stdout, word)

    def test_unknown_or_too_many_kinds(self):
        done = run("cases.py", "aproval")
        self.assertEqual(done.returncode, 2)
        self.assertIn("Close: approval", done.stderr)
        self.assertEqual(run("cases.py", *"status money list form role export".split()).returncode, 2)

    def test_tables_are_whole_and_name_real_tools(self):
        for path in REFERENCES.glob("cases-*.md"):
            text = path.read_text("utf-8")
            for line in text.split("\n"):
                if line.startswith("|"):
                    self.assertEqual(len(re.sub(r"`[^`]*`", "", line).strip("|").split("|")), 3, line)
            for slug in re.findall(r"\]\(#([\w-]+)\)", text):
                heads = [re.sub(r"[^\w\s-]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^## (.+)$", text, re.M)]
                self.assertIn(slug, heads)

    def test_every_script_named_in_the_skill_exists(self):
        for path in [SCRIPTS.parent / "SKILL.md", *REFERENCES.glob("*.md")]:
            for name in re.findall(r"\b(\w+\.py)\b", path.read_text("utf-8")):
                self.assertTrue((SCRIPTS / name).exists(), f"{path.name}: {name}")


if __name__ == "__main__":
    unittest.main()
