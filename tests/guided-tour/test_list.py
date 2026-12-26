"""The checklist against an app with accounts, roles and one rule on the server, and the audit that proves it."""
import json
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from browser import REPO, SKILL
from test_survey import HERE, free_port, run

AUDIT = SKILL / "scripts" / "audit_list.py"
FAULTS = {"click-ticks": "press-ticks-nothing", "icon-only": "state-in-words", "nowhere": "lands-there", "forget-hide": "other-device",
          "dead-button": "other-role", "silent-wait": "waiting-names-who", "copied-rule": "refusal-names"}


def audit(bug="", **change):
    port = free_port()
    config = json.loads(run("--example", script=AUDIT).stdout.replace("http://localhost:3000", f"http://127.0.0.1:{port}"))
    config.pop("rtl")
    config.update(change)
    with tempfile.TemporaryDirectory() as folder:
        extras = Path(folder) / "extras.js"
        assert run("--extras", "--out", extras, script=SKILL / "scripts" / "build_one_file.py").returncode == 0
        path = Path(folder) / "c.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        done = run(path, "--json", "-", "--run", f"{sys.executable} server.py {port} {extras} {bug}", "--app", HERE / "setup_app", script=AUDIT)
    assert done.stdout, done.stderr
    return json.loads(done.stdout)["runs"], done


class Checklist(unittest.TestCase):
    def test_a_sound_list_passes_every_part(self):
        runs, done = audit(rtl="force", dark=True)
        self.assertEqual([f for one in runs for f in one["findings"]], [])
        self.assertEqual(len(runs), 13)
        seen = " ".join(runs[0]["seen"])
        for words in ("a refused last action", "water ticked by itself", "bed unticked", "no list on the next visit", "second device", "way back", "another role"):
            self.assertIn(words, seen)

    def test_each_fault_is_named(self):
        with ThreadPoolExecutor(4) as pool:
            runs = dict(zip(FAULTS, pool.map(lambda bug: audit(bug, sizes=[[900, 700]]), FAULTS)))
        for bug, check in FAULTS.items():
            with self.subTest(bug=bug):
                found = [f for one in runs[bug][0] for f in one["findings"]]
                self.assertIn(check, {f["check"] for f in found}, found)

    def test_what_the_config_leaves_out_is_listed_as_not_run(self):
        runs, _ = audit(refusal=None, other_role=None, sizes=[[900, 700]])
        text = " ".join(runs[0]["not_run"])
        self.assertIn("a refused last action", text)
        self.assertIn("another role", text)

    def test_news_is_proven_too(self):
        config = {"kind": "whatsnew", "url": "docs/guided-tour/demo/", "launcher": "#news", "dot": "#news .gt-badge", "panel": ".gt-card"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            done = run(path, "--serve", REPO, script=AUDIT)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("read once", done.stdout)

    def test_bad_input_exits_2(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            for text, words in (("{", "not valid JSON"), ("[]", '"kind" must be'), ('{"kind": "checklist"}', "The config needs"), ('{"kind": "checklist", "url": "x", "list": "x", "items": [{"id": "a"}]}', '"row"')):
                path.write_text(text, encoding="utf-8")
                done = run(path, script=AUDIT)
                self.assertEqual(done.returncode, 2)
                self.assertIn(words, done.stderr)


if __name__ == "__main__":
    unittest.main()
