"""Run the Guided UI/UX regression and browser checks for a skill folder."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", type=Path, help="folder containing the skill's SKILL.md")
    args = parser.parse_args()
    skill = args.skill.resolve()
    if not (skill / "SKILL.md").is_file():
        parser.error(f"missing SKILL.md in {skill}")
    environment = {
        **os.environ,
        "GUIDED_TEST_SKILL": str(skill),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    commands = (
        [str(HERE / "run.py"), str(skill)],
        ["-m", "unittest", "discover", "-s", str(HERE), "-p", "test_boundaries.py"],
        [str(HERE / "test-release-journey.py"), str(skill)],
    )
    for command in commands:
        subprocess.run([sys.executable, *command], env=environment, check=True)


if __name__ == "__main__":
    main()
