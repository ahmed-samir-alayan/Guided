"""Build and test the native templates. Slow, so it runs only with GUIDED_NATIVE=1, and only where the tools exist."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from browser import SKILL

HERE = Path(__file__).resolve().parent / "native"
TEMPLATES = SKILL / "assets" / "native"
IS_ON = os.environ.get("GUIDED_NATIVE") == "1"


def run(args, folder, seconds):
    return subprocess.run([str(a) for a in args], cwd=folder, capture_output=True, text=True, timeout=seconds)


class Native(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.room = Path(folder.name)

    @unittest.skipUnless(IS_ON and shutil.which("flutter"), "set GUIDED_NATIVE=1 and install Flutter")
    def test_flutter_template(self):
        made = run(["flutter", "create", "--empty", "--offline", "--platforms=web", "--project-name", "guided_try", "app"], self.room, 120)
        self.assertEqual(made.returncode, 0, made.stderr[-600:])
        app = self.room / "app"
        (app / "test").mkdir(exist_ok=True)
        shutil.copy(TEMPLATES / "guided_tour.dart", app / "lib")
        shutil.copy(HERE / "guided_tour_test.dart", app / "test")
        (app / "dart_test.yaml").write_text("tags:\n  pictures:\n", encoding="utf-8")
        checked = run(["flutter", "analyze", "lib"], app, 180)
        self.assertEqual(checked.returncode, 0, checked.stdout[-900:])
        done = run(["flutter", "test", "--update-goldens"], app, 300)
        self.assertEqual(done.returncode, 0, done.stdout[-1500:])

    @unittest.skipUnless(IS_ON and shutil.which("xcodebuild"), "set GUIDED_NATIVE=1 and install Xcode")
    def test_swiftui_template(self):
        shutil.copytree(HERE / "ios", self.room / "ios")
        shutil.copy(TEMPLATES / "GuidedTour.swift", self.room / "ios" / "App")
        phones = run(["xcrun", "simctl", "list", "devices", "available"], self.room, 60).stdout
        phone = re.search(r"iPhone[^\n(]*\(([0-9A-F-]{36})\)", phones)
        if not phone:
            self.skipTest("no iPhone simulator is installed")
        done = run(["xcodebuild", "test", "-project", "TourTry.xcodeproj", "-scheme", "TourTry", "-destination", f"id={phone.group(1)}", "-derivedDataPath", self.room / "dd"], self.room / "ios", 900)
        self.assertEqual(done.returncode, 0, "\n".join(line for line in done.stdout.splitlines() if "error:" in line)[-1500:])


if __name__ == "__main__":
    unittest.main()
