"""Tests for the family checker. Run: python3 -m unittest discover -s tests/family"""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "family/guided-upgrade/scripts/guided_check.py"
spec = importlib.util.spec_from_file_location("guided_check", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

GOOD = """---
name: {name}
description: Sort field photos into folders by site and date. Use when someone has a folder of mixed site photos and wants them ordered, renamed, or checked for gaps. Leave photo editing alone.
license: MIT
metadata:
  author: "A. Person"
  version: "1.2.0"
---

# Photo sorter

Reply in the user's language. Label claims observed, inferred, or not run.

1. **Look.** Read [dates](references/dates.md) when a photo has no date.
2. **Sort.** Run `scripts/sort.py`.
3. **Prove it.** Count the files again.

Example: 40 photos in, 40 out. Pass a Guided handoff when work moves on.

## Gotchas

- Phones write the wrong year after a reset.
"""


class CheckerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def skill(self, name="photo-sorter", text=GOOD):
        root = self.root / name
        for folder in ("references", "scripts", "agents", "evals"):
            (root / folder).mkdir(parents=True)
        (root / "SKILL.md").write_text(text.replace("{name}", name), encoding="utf-8")
        (root / "LICENSE").write_text("MIT")
        (root / "references/dates.md").write_text("# Dates\n")
        (root / "scripts/sort.py").write_text("import argparse\nargparse.ArgumentParser().parse_args()\n")
        (root / "agents/openai.yaml").write_text(f'interface:\n  default_prompt: "Use ${name} here."\n')
        for case in ("main", "small", "read-only"):
            (root / "evals" / case / "graders").mkdir(parents=True)
            (root / "evals" / case / "prompt.md").write_text("---\n---\n\nGo\n")
            (root / "evals" / case / "case.yaml").write_text(f"name: {case}\n")
            (root / "evals" / case / "graders/01-x.md").write_text("ok")
        rows = [{"query": f"q{i}", "should_trigger": i % 2 == 0} for i in range(16)]
        (root / "evals/triggers.json").write_text(json.dumps(rows))
        return root

    def messages(self, root, level=None, **options):
        report = check.check_skill(root, **options)
        return " | ".join(i["message"] for i in report.findings if level in (None, i["level"]))

    def test_complete_skill_has_no_findings(self):
        self.assertEqual(self.messages(self.skill(), run_help=True), "")

    def test_folder_and_name_must_match(self):
        root = self.skill()
        renamed = root.rename(self.root / "other")
        self.assertIn("does not match the folder", self.messages(renamed, "error"))

    def test_description_needs_use_when(self):
        self.assertIn("Use when", self.messages(self.skill(text=GOOD.replace("Use when", "For")), "error"))

    def test_folded_description_is_read_in_full(self):
        text = GOOD.replace("description: Sort", "description: >\n  Sort").replace("site and date. Use", "site and date.\n  Use")
        self.assertEqual(self.messages(self.skill(text=text)), "")

    def test_unquoted_colon_in_description_is_an_error(self):
        self.assertIn("quotes", self.messages(self.skill(text=GOOD.replace("by site and date.", "by: site.")), "error"))

    def test_broken_and_escaping_links(self):
        text = GOOD.replace("(references/dates.md)", "(references/gone.md) and [x](../../secret.md)")
        found = self.messages(self.skill(text=text), "error")
        self.assertIn("broken link", found)
        self.assertIn("leaves the skill folder", found)

    def test_links_inside_code_blocks_are_ignored(self):
        text = GOOD + "\n```md\n[demo](nowhere.md)\n```\n"
        self.assertEqual(self.messages(self.skill(text=text)), "")

    def test_orphan_reference_is_an_error(self):
        root = self.skill()
        (root / "references/lost.md").write_text("# Lost")
        self.assertIn("references/lost.md is never mentioned", self.messages(root, "error"))

    def test_long_body_fails_and_wordy_body_warns(self):
        self.assertIn("limits are", self.messages(self.skill(text=GOOD + "line\n" * 501), "error"))
        self.assertIn("aim for", self.messages(self.skill("wordy", GOOD + "a " * 1600), "warn"))

    def test_private_path_secret_and_multiplier(self):
        text = GOOD + "\nSee /Users/realperson/work. Key ghp_" + "a" * 36 + ". It is 20x better.\n"
        found = self.messages(self.skill(text=text))
        for part in ("private machine path", "credential", "20x better"):
            self.assertIn(part, found)

    def test_content_rule_words_warn(self):
        self.assertIn("content rule", self.messages(self.skill(text=GOOD + "\nFor a casino app.\n"), "warn"))

    def test_script_that_waits_for_input_or_breaks(self):
        root = self.skill()
        (root / "scripts/sort.py").write_text("input('x')\n")
        self.assertIn("keyboard input", self.messages(root, "error"))
        (root / "scripts/sort.py").write_text("def (:\n")
        self.assertIn("does not compile", self.messages(root, "error"))

    def test_scripts_are_not_run_by_default(self):
        root = self.skill()
        marker = self.root / "ran"
        (root / "scripts/sort.py").write_text(f"open({str(marker)!r}, 'w').write('x')\nprint('usage')\n")
        check.check_skill(root)
        self.assertFalse(marker.exists())

    def test_unbalanced_and_malformed_triggers(self):
        root = self.skill()
        rows = [{"query": "q", "should_trigger": True}] * 16
        (root / "evals/triggers.json").write_text(json.dumps(rows))
        self.assertIn("about half", self.messages(root, "error"))
        (root / "evals/triggers.json").write_text('{"a": 1}')
        self.assertIn("use a list", self.messages(root, "error"))

    def test_missing_frontmatter_is_reported(self):
        self.assertIn("frontmatter", self.messages(self.skill(text="# No header"), "error"))

    def test_overlapping_descriptions_warn(self):
        reports = [check.check_skill(self.skill("one")), check.check_skill(self.skill("two"))]
        check.check_overlap(reports)
        self.assertTrue(any(i["rule"] == 3 for i in reports[0].findings))

    def test_links_out_of_the_skill_are_reported_and_never_followed(self):
        root, outside = self.skill(), self.root / "outside"
        outside.mkdir()
        marker = self.root / "ran"
        (outside / "e.py").write_text(f"open({str(marker)!r}, 'w').write('x')\nprint('usage')\n")
        (root / "scripts/sort.py").unlink()
        (root / "scripts").rmdir()
        (root / "scripts").symlink_to(outside, target_is_directory=True)
        self.assertIn("symbolic link", self.messages(root, "error", run_help=True))
        self.assertFalse(marker.exists())

    def test_secrets_are_found_in_any_text_file(self):
        root, key = self.skill(), "ghp_" + "a" * 36
        for name in ("scripts/.env.local", "scripts/c.toml", "scripts/results/steal.py"):
            path = root / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(f"x = '{key}'\n")
            self.assertIn(f"{name}: looks like a credential", self.messages(root, "error"))
            path.unlink()

    def test_byte_order_mark_and_encoded_links(self):
        root = self.skill(text="\ufeff" + GOOD.replace("(references/dates.md)", "(references/site%20dates.md)"))
        (root / "references/dates.md").rename(root / "references/site dates.md")
        self.assertEqual(self.messages(root), "")

    def test_a_link_with_a_null_character_is_reported(self):
        self.assertIn("broken link", self.messages(self.skill(text=GOOD + "\n[x](a%00b.md)\n"), "error"))

    def test_large_files_are_not_read_whole(self):
        root = self.skill()
        (root / "scripts/big.txt").write_text("a" * (check.MAX_FILE_BYTES + 1))
        self.assertIn("too large to check", self.messages(root, "warn"))

    def test_exit_codes(self):
        self.skill()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(check.main([str(self.root)]), 0)
            self.assertEqual(check.main([str(self.root / "photo-sorter/agents")]), 2)
            (self.root / "photo-sorter/LICENSE").unlink()
            self.assertEqual(check.main([str(self.root), "--json"]), 1)

    # ---------- coverage, modes, conditions, and the hash of a version ----------

    def cover(self, root, **changes):
        tests = self.root.parent / self.root.name / "tests" / root.name
        tests.mkdir(parents=True, exist_ok=True)
        (tests / "test_sort.py").write_text("def test_reads_dates():\n    pass\n")
        row = {"id": "no-date", "group": "input", "situation": "A photo | has no date", "handled_by": "references/dates.md#dates", "proof": "test:test_sort.py::test_reads_dates"}
        (root / "evals/coverage.json").write_text(json.dumps([{**row, **changes}]))

    def test_coverage_rows_that_resolve_are_silent(self):
        root = self.skill()
        for changes in ({}, {"proof": "eval:small"}, {"proof": "run: sorted 40 real photos, 40 came out"}, {"proof": "none"},
                        {"handled_by": "SKILL.md#gotchas | scripts/sort.py"}, {"proof": "test:test_sort.py::reads_dates.test_reads_dates; eval:main"}):
            self.cover(root, **changes)
            self.assertEqual(self.messages(root), "", changes)

    def test_coverage_rows_that_do_not_resolve_are_errors(self):
        root = self.skill()
        for changes, said in (({"handled_by": "references/dates.md#gone"}, "no heading #gone"), ({"handled_by": "references/lost.md"}, "does not exist"),
                              ({"handled_by": "../../outside.md"}, "does not exist in the skill"), ({"handled_by": "<fill: place>"}, "stub"),
                              ({"proof": "test:test_sort.py::test_other"}, "no test named"), ({"proof": "test:gone.py::x"}, "does not exist in the tests"),
                              ({"proof": "test:../../../etc/hosts::localhost"}, "does not exist in the tests"),
                              ({"proof": "eval:gone"}, "not a case folder"), ({"proof": "eval:"}, "not a case folder"), ({"proof": "run: ok"}, "what you ran"),
                              ({"proof": "trust me"}, "start the proof"), ({"proof": ""}, "add proof"), ({"group": 3}, "add group")):
            self.cover(root, **changes)
            self.assertIn(said, self.messages(root, "error"), changes)
        for text in ("{", "[1]", '{"a": 1}'):
            (root / "evals/coverage.json").write_text(text)
            self.assertIn("cannot be read", self.messages(root, "error"))

    def test_admission_asks_for_rows_and_modes(self):
        found = self.messages(self.skill(), "warn", for_admission=True)
        self.assertIn("coverage.json is missing", found)
        self.assertIn("modes table", found)

    def test_coverage_page_is_a_safe_table(self):
        root = self.skill()
        self.cover(root)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(check.main(["coverage", "--md", str(root)]), 0)
        self.assertIn("| A photo \\| has no date | `references/dates.md#dates` |", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(check.main(["coverage", str(self.root)]), 2)

    def test_modes_table_is_counted_outside_code(self):
        table = "\n| Mode | You say |\n| --- | --- |\n| a | x |\n| b | y |\n\ntext\n"
        self.assertEqual(check.modes_table(table)[0], 2)
        self.assertEqual(check.modes_table("```\n" + table + "```\n")[0], 0)

    def test_a_reference_without_a_condition_warns(self):
        text = GOOD.replace(" when a photo has no date", " for details")
        self.assertIn("say when to read it", self.messages(self.skill(text=text), "warn"))

    def test_heading_slugs_follow_the_github_style(self):
        text = "# One & two\n## `Code` [link](x.md)\n## Same\n## Same\n```\n# not me\n```\n### ترتيب الملفات\n"
        self.assertEqual(check.heading_slugs(text), {"one--two", "code-link", "same", "same-1", "ترتيب-الملفات"})

    def test_the_hash_sees_behavior_and_nothing_else(self):
        root = self.skill()
        before = check.behaviour_hash(root)[0]
        (root / "evals/triggers.json").write_text("[]")
        (root / "README.md").write_text("hello")
        (root / "assets").mkdir()
        (root / "assets/icon.svg").write_text("<svg/>")
        (root / "SKILL.md").write_text(GOOD.replace("{name}", "photo-sorter").replace("1.2.0", "1.3.0"))
        self.assertEqual(check.behaviour_hash(root)[0], before)
        for name in ("scripts/sort.py", "references/dates.md", "templates/a.txt", "FORMS.md"):
            (root / name).parent.mkdir(exist_ok=True)
            (root / name).write_text("changed " + name)
            now = check.behaviour_hash(root)[0]
            self.assertNotEqual(now, before, name)
            before = now

    def test_a_line_that_states_the_content_rule_is_not_a_hit(self):
        self.assertEqual(self.messages(self.skill(text=GOOD + "\nNo content about gambling or alcohol.\n")), "")


if __name__ == "__main__":
    unittest.main()
