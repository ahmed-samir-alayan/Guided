"""Family tests that every Guided skill gets on its first day. Add the skill's own tests beside this file.

Run from the workspace or the repository: python3 -m unittest discover -s tests/<skill id>
"""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SKILL = next(parent / kind / HERE.name for parent in HERE.parents for kind in ("skill", "skills") if (parent / kind / HERE.name / "SKILL.md").is_file())
CHECKERS = [parent / place / "guided-upgrade/scripts/guided_check.py" for parent in HERE.parents for place in ("family", "repo/family")]
RUNNERS = {".py": [sys.executable, "-I", "-B"], ".sh": ["bash"], ".mjs": ["node"], ".js": ["node"]}


def commands():
    """Scripts meant to be started: Python, shell, and JavaScript files that begin with #!"""
    for path in sorted((SKILL / "scripts").glob("*")) if (SKILL / "scripts").is_dir() else []:
        is_started = path.suffix in {".py", ".sh"} or path.suffix in RUNNERS and path.read_text(encoding="utf-8").startswith("#!")
        if is_started and shutil.which(RUNNERS[path.suffix][0]):
            yield path


class FamilyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "work folder ملفات"
        self.folder.mkdir()

    def start(self, path, *arguments):
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run([*RUNNERS[path.suffix], str(path), *arguments], cwd=self.folder, env=environment,
                              capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, check=False)

    def assert_clear_failure(self, path, done):
        said = done.stdout + done.stderr
        self.assertNotIn("Traceback (most recent call last)", said, f"{path.name} crashed instead of explaining")
        self.assertNotEqual(done.returncode, 0, f"{path.name} reported success on bad input")
        self.assertTrue(said.strip(), f"{path.name} failed without a word")

    def test_checker_reports_no_errors(self):
        checker = next((path for path in CHECKERS if path.is_file()), None)
        if checker is None:
            self.skipTest("guided-upgrade is not next to this skill")
        spec = importlib.util.spec_from_file_location("guided_check", checker)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        report = module.check_skill(SKILL)
        self.assertEqual([item["message"] for item in report.findings if item["level"] == "error"], [])

    def test_help_explains_each_script(self):
        for path in commands():
            with self.subTest(path.name):
                done = self.start(path, "--help")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertTrue((done.stdout + done.stderr).strip())

    def test_missing_file_is_refused_clearly(self):
        for path in commands():
            with self.subTest(path.name):
                self.assert_clear_failure(path, self.start(path, "no such file.txt"))

    def test_broken_file_is_refused_clearly(self):
        (self.folder / "broken file.json").write_bytes(b"\x00\xff\xfe{[ not a format")
        for path in commands():
            with self.subTest(path.name):
                self.assert_clear_failure(path, self.start(path, "broken file.json"))

    def test_scripts_leave_nothing_behind(self):
        before = sorted(SKILL.rglob("*"))
        for path in commands():
            self.start(path, "--help")
            self.start(path, "no such file.txt")
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertEqual(sorted(SKILL.rglob("*")), before)


if __name__ == "__main__":
    unittest.main()
