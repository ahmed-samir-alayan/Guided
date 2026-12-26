"""The shipped demo must pass its own audit."""
import subprocess
import sys
import unittest

from browser import REPO, SKILL


class Demo(unittest.TestCase):
    def test_demo_passes_at_each_size_direction_and_theme(self):
        config = REPO / "docs" / "guided-tour" / "demo" / "tour-audit.json"
        done = subprocess.run([sys.executable, str(SKILL / "scripts" / "audit_tour.py"), str(config), "--serve", str(REPO)],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count("PASS"), 12)


if __name__ == "__main__":
    unittest.main()
