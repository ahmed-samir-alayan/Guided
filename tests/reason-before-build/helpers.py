"""Shared helpers for the Guided Build script tests."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "reason-before-build" / "scripts"


def run(script, *args, stdin=None, timeout=60):
    """Run a script the way an agent does and return the finished process."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], input=stdin,
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=timeout)


class TempRepo(unittest.TestCase):
    """Test case with a disposable folder."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name).resolve() / "app"
        self.root.mkdir()

    def write(self, files):
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(text, bytes):
                path.write_bytes(text)
            else:
                path.write_text(text, encoding="utf-8")

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
