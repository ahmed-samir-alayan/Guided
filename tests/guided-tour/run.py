#!/usr/bin/env python3
"""Run all Guided Tour tests in parallel. Exit code 1 when any module fails.

test_engine and test_elements run twice: once on the modules, once on the one-file build.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TWICE = ("test_engine", "test_elements")


def begin(name, **extra):
    return subprocess.Popen([sys.executable, "-m", "unittest", name], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, **extra})


names = [p.stem for p in sorted(HERE.glob("test_*.py"))]
jobs = {name: begin(name) for name in names}
jobs.update({f"{name} (one file)": begin(name, GUIDED_ONE_FILE="1") for name in names if name in TWICE})
has_failed = False
for name, job in jobs.items():
    output = job.communicate()[0].strip()
    has_failed |= job.returncode != 0
    print(f"{name}: " + (" ".join(output.splitlines()[-3:]) if job.returncode == 0 else output))
sys.exit(1 if has_failed else 0)
