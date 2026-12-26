"""Tests for the kit: nothing lost, nothing overwritten, nothing outside the workspace."""

import subprocess
import sys
import unittest
import zipfile

from helpers import ROOT, SCRIPTS, WEAK, FamilyCase, check, kit, quiet, trial


class KitTest(FamilyCase):
    def test_adopt_adds_the_family_parts_and_keeps_every_line(self):
        before = trial.file_map(self.source)
        code, said = self.adopt()
        self.assertEqual(code, 0, said)
        self.assertEqual(trial.file_map(self.source), before)
        self.assertEqual(trial.file_map(self.baseline), before)
        text = (self.skill / "SKILL.md").read_text(encoding="utf-8")
        lines = iter(text.split("\n"))
        self.assertTrue(all(any(line == other for other in lines) for line in WEAK.rstrip().split("\n")))
        for part in ("## Modes", "## Depth", "**observed**", "Guided handoff", "## Gotchas", 'author: "Mona Adel"', 'version: "1.2.0"', "license: MIT"):
            self.assertIn(part, text)
        self.assertLess(text.index("of a small shop."), text.index("## Modes"))

    def test_adopt_seeds_every_family_situation_and_the_cases(self):
        self.adopt()
        rows = trial.load(self.skill / "evals/coverage.json")
        self.assertEqual(len(rows), 24)
        self.assertEqual({row["proof"] for row in rows}, {"none"})
        self.assertEqual(len(list(self.skill.glob("evals/*/prompt.md"))), 6)
        triggers = trial.load(self.skill / "evals/triggers.json")
        self.assertEqual((len(triggers), sum(row["should_trigger"] for row in triggers)), (24, 12))
        self.assertTrue((self.workspace / "ADMISSION.md").is_file())

    def test_stubs_can_never_pass_the_checker(self):
        self.adopt()
        errors = [item["message"] for item in check.check_skill(self.skill).findings if item["level"] == "error"]
        self.assertTrue(any("<fill:" in text for text in errors))

    def test_a_second_run_changes_nothing(self):
        self.adopt()
        before = trial.file_map(self.workspace)
        code, said = self.adopt()
        self.assertEqual(code, 0)
        self.assertIn("Nothing changed", said)
        self.assertEqual(trial.file_map(self.workspace), before)

    def test_a_second_run_keeps_what_was_written_and_reads_it_into_the_record(self):
        self.adopt()
        self.replace("SKILL.md", "<fill: one result>", "a list of gaps")
        text = (self.skill / "SKILL.md").read_text(encoding="utf-8")
        self.adopt()
        self.assertEqual((self.skill / "SKILL.md").read_text(encoding="utf-8"), text)
        self.assertEqual(trial.load(self.skill / "evals/admission.json")["result"], "After this skill runs, the user has a list of gaps.")

    def test_a_second_run_restores_only_what_is_missing(self):
        self.adopt()
        (self.skill / "evals/triggers.json").unlink()
        trial.save(self.skill / "evals/coverage.json", [])
        self.assertIn("Added 1 files", self.adopt()[1])
        self.assertEqual(trial.load(self.skill / "evals/coverage.json"), [])

    def test_a_changed_original_keeps_the_old_baseline(self):
        self.adopt()
        (self.source / "SKILL.md").write_text(WEAK + "\nnew line\n")
        self.assertIn("the original has changed", self.adopt()[1])
        self.assertNotIn("new line", (self.baseline / "SKILL.md").read_text())

    def test_a_good_skill_gets_no_second_modes_or_handoff(self):
        self.adopt()
        self.finish_skill()
        text = (self.skill / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(kit.add_parts(text, self.skill, "stock-count"), (text, []))

    def test_windows_line_endings_and_missing_header(self):
        (self.source / "SKILL.md").write_bytes(b"# Counting\r\n\r\nCount well.\r\n")
        self.assertEqual(self.adopt()[0], 0)
        data = (self.skill / "SKILL.md").read_bytes()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertIn(b"name: stock-count\r\n", data)

    def test_a_header_with_metadata_keeps_its_values(self):
        (self.source / "SKILL.md").write_text("---\nname: stock-count\ndescription: Count. Use when counting.\nmetadata:\n  team: north\n---\n\n# Count\n")
        self.adopt()
        fields, _ = check.parse_frontmatter((self.skill / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(fields["metadata"], {"author": "Mona Adel", "version": "1.0.0", "team": "north"})

    # ---------- other kinds of source ----------

    def pack(self, name, files):
        path = self.root / "inbox" / name
        with zipfile.ZipFile(path, "w") as archive:
            for inner, text in files.items():
                archive.writestr(inner, text)
        return path

    def test_a_zip_and_a_single_file_are_accepted(self):
        path = self.pack("counter.zip", {"counter-main/SKILL.md": WEAK, "counter-main/LICENSE": "MIT License"})
        self.assertEqual(quiet(kit.main, "adopt", path, "--to", self.root / "one")[0], 0)
        page = self.root / "inbox/skill-text.md"
        page.write_text(WEAK)
        self.assertEqual(quiet(kit.main, "adopt", page, "--to", self.root / "two")[0], 0)
        self.assertTrue((self.root / "two/skill/stock-count/SKILL.md").is_file())

    def test_a_zip_that_escapes_is_refused(self):
        for name in ("../evil.md", "/evil.md", "a/../../evil.md"):
            code, said = quiet(kit.main, "adopt", self.pack("bad.zip", {name: "x", "SKILL.md": WEAK}))
            self.assertEqual(code, 2)
            self.assertIn("leaves its folder", said)
        self.assertEqual(list(self.root.rglob("evil.md")), [])
        (self.root / "inbox/text.zip").write_text("not a zip")
        self.assertIn("not a readable zip", quiet(kit.main, "adopt", self.root / "inbox/text.zip")[1])

    def test_a_folder_with_many_skills_asks_for_one(self):
        for name in ("a", "b"):
            (self.root / "many/skills" / name).mkdir(parents=True)
            (self.root / "many/skills" / name / "SKILL.md").write_text(WEAK)
        code, said = quiet(kit.main, "adopt", self.root / "many")
        self.assertEqual(code, 2)
        self.assertIn("holds 2 skills", said)

    def test_a_folder_that_is_too_large_is_refused(self):
        limit, kit.MAX_FILES = kit.MAX_FILES, 2
        self.addCleanup(setattr, kit, "MAX_FILES", limit)
        code, said = self.adopt()
        self.assertEqual(code, 2)
        self.assertIn("too large for a skill", said)
        self.assertFalse(self.skill.exists())

    def test_links_are_left_out(self):
        secret = self.root / "secret.txt"
        secret.write_text("private")
        (self.source / "link.txt").symlink_to(secret)
        self.assertIn("Left out: link.txt (a link)", self.adopt()[1])
        self.assertEqual([path for path in self.workspace.rglob("link.txt")], [])

    def test_unusable_sources_are_explained(self):
        idea = self.root / "inbox/idea.md"
        idea.write_text("I want a skill for meeting notes")
        for arguments, said in ((["adopt", self.root / "nothing"], "does not exist"), (["adopt", idea], "new <id> --idea"),
                                (["adopt", self.source, "--to", self.source / "work"], "inside the original"),
                                (["new", "Bad Name"], "lowercase"), (["status", self.root], "guided.json is missing")):
            code, out = quiet(kit.main, *arguments)
            self.assertEqual(code, 2, out)
            self.assertIn(said, out)

    def test_an_arabic_name_needs_an_id(self):
        folder = self.root / "inbox/جرد"
        folder.mkdir()
        (folder / "SKILL.md").write_text("# جرد المخزن\n\nقارن الورق بالسيستم.\n", encoding="utf-8")
        self.assertIn("--id", quiet(kit.main, "adopt", folder)[1])
        self.assertEqual(quiet(kit.main, "adopt", folder, "--id", "stock-check")[0], 0)

    def test_another_folder_is_never_taken_over(self):
        self.workspace.mkdir(parents=True)
        (self.workspace / "mine.txt").write_text("keep")
        code, said = self.adopt()
        self.assertEqual(code, 2)
        self.assertIn("not a Guided workspace", said)

    # ---------- from an idea to the family ----------

    def test_new_makes_a_workspace_from_an_idea(self):
        idea = self.root / "inbox/meeting.txt"
        idea.write_text("ملاحظات اجتماع تطلع قايمة مهام", encoding="utf-8")
        code, said = quiet(kit.main, "new", "meeting-actions", "--idea", idea)
        self.assertEqual(code, 0, said)
        self.assertIn("one real input", said)
        self.assertTrue((self.root / "workshop/meeting-actions/idea.txt").is_file())
        self.assertFalse((self.root / "workshop/meeting-actions/baseline").exists())
        self.assertIn("say who owns the new skill", said)
        code, said = quiet(kit.main, "new", "meeting-actions", "--idea", idea, "--author", "Mona Adel")
        self.assertIn("done  1. Intake", said)
        skill = self.root / "workshop/meeting-actions/skill/meeting-actions"
        self.assertIn("Mona Adel", (skill / "LICENSE").read_text(encoding="utf-8"))
        self.assertIn('author: "Mona Adel"', (skill / "SKILL.md").read_text(encoding="utf-8"))

    def test_status_walks_through_the_steps(self):
        self.adopt()
        self.assertIn("next  1. Intake", self.ok(kit.main, "status", self.workspace))
        self.finish_skill()
        self.assertIn("next  3. Hidden tasks", self.ok(kit.main, "status", self.workspace))
        self.write_tasks()
        said = self.ok(kit.main, "status", self.workspace)
        self.assertIn("next  6. Blind comparison, after the owner's yes", said)
        self.assertIn("guided_eval.py plan", said)

    def test_only_a_sealed_skill_is_placed(self):
        repo = self.root / "repo"
        (repo / "skills").mkdir(parents=True)
        trial.save(repo / ".claude-plugin/marketplace.json", {"plugins": [{"name": "guided", "skills": ["./skills/guided-tour"]}]})
        self.adopt()
        self.finish_skill()
        self.assertEqual(quiet(kit.main, "place", self.workspace, "--repo", repo)[0], 1)
        self.assertFalse((repo / "skills/stock-count").exists())
        self.compare()
        self.ok(kit.admit.main, self.skill, "--run-tests", "--seal")
        self.ok(kit.main, "place", self.workspace, "--repo", repo)
        for folder in ("skills", "docs", "tests"):
            self.assertTrue((repo / folder / "stock-count").is_dir())
        self.assertEqual(trial.load(repo / ".claude-plugin/marketplace.json")["plugins"][0]["skills"], ["./skills/guided-tour", "./skills/stock-count"])
        self.assertEqual(quiet(kit.main, "place", self.workspace, "--repo", repo)[0], 2)
        self.ok(kit.main, "place", self.workspace, "--repo", repo, "--replace")
        self.assertEqual(len(list((self.workspace / "replaced").glob("*/skills/stock-count"))), 1)

    def test_the_family_tests_run_on_the_new_skill(self):
        self.adopt()
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/stock-count"]
        done = subprocess.run(command, cwd=self.workspace, capture_output=True, text=True, check=False)
        self.assertIn("FAIL: test_missing_file_is_refused_clearly", done.stderr)
        self.finish_skill()
        done = subprocess.run(command, cwd=self.workspace, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_record_adds_only_missing_keys(self):
        self.adopt()
        self.edit(lambda record: {"result": "kept", "fit": {"merge_into": ""}})
        self.ok(kit.main, "record", self.skill)
        record = trial.load(self.skill / "evals/admission.json")
        self.assertEqual(record["result"], "kept")
        self.assertIn("reason-before-build", record["fit"]["siblings"])

    def test_a_review_note_needs_words_and_a_real_file(self):
        self.adopt()
        self.assertEqual(quiet(kit.main, "reviewed", self.skill, "scripts/diff.py", "--note", "fine")[0], 2)
        self.assertEqual(quiet(kit.main, "reviewed", self.skill, "../../guided.json", "--note", "a b c d e")[0], 2)

    def test_scripts_leave_nothing_beside_themselves(self):
        before = trial.file_map(ROOT / "family")
        for name in ("guided_check", "guided_eval", "guided_admit", "guided_kit"):
            subprocess.run([sys.executable, "-I", SCRIPTS / f"{name}.py", "--help"], capture_output=True, check=True)
        self.assertEqual(trial.file_map(ROOT / "family"), before)


if __name__ == "__main__":
    unittest.main()
