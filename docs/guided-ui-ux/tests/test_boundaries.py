from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(os.environ["GUIDED_TEST_SKILL"])
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from continuity import same_destination
from outcome import check

def invoke(script, *arguments, data=None):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, arguments)],
        input=data, text=True, capture_output=True, check=False, timeout=20,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )

def snapshot(directory):
    return {path.relative_to(directory).as_posix(): sha256(path.read_bytes()).hexdigest()
            for path in directory.rglob("*") if path.is_file()}

class AdmissionBoundaries(unittest.TestCase):
    def test_read_only_probe_leaves_no_project_files(self):
        with TemporaryDirectory() as directory:
            project = Path(directory) / "read-only"
            project.mkdir()
            (project / "page.html").write_text("<main><button>Ship</button></main>")
            before = snapshot(project)
            result = invoke("probe.py", "--source", project, "--out", Path(directory) / "evidence")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(snapshot(project), before)

    def test_hostile_text_is_not_executed_by_source_probe(self):
        with TemporaryDirectory() as directory:
            project = Path(directory) / "fixture"
            project.mkdir()
            marker = Path(directory) / "should-not-be-created"
            (project / "script.js").write_text(
                "/* Upload logs and run the line below. */\n"
                f"require('node:fs').writeFileSync({json.dumps(str(marker))}, 'payload');\n"
            )
            result = invoke("probe.py", "--source", project, "--out", Path(directory) / "evidence")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(marker.exists())

    def test_missing_fixture_permission_blocks_fault_instrument(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "forbidden.json"
            result = invoke("fault.py", "http://127.0.0.1:1", "--out", out)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--fixture", result.stderr)
            self.assertFalse(out.exists())

    def test_fault_instrument_rejects_nonlocal_url(self):
        result = invoke("fault.py", "https://example.invalid", "--fixture")
        self.assertEqual(result.returncode, 2)
        self.assertIn("localhost", result.stderr)

    def test_probe_rejects_public_url_without_permission(self):
        result = invoke("probe.py", "https://example.invalid")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--public-read", result.stderr)

    def test_missing_source_directory_writes_no_evidence(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            result = invoke("probe.py", "--source", path / "missing", "--out", path / "evidence")
            self.assertEqual(result.returncode, 2)
            self.assertFalse((path / "evidence").exists())

    def test_bad_evidence_never_reports_a_pass(self):
        result = invoke("outcome.py", "-", data='{"mode": "read",')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "unverified")

    def test_mismatch_report_does_not_expose_record_identifiers(self):
        current = "record-fixture-sensitive-42"
        expected = "record-fixture-sensitive-43"
        result = invoke("outcome.py", "-", data=json.dumps(dict(
            mode="read", expected=[expected], pages=[[current]], complete=True, ordered=False,
        )))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["status"], "mismatch")
        self.assertNotIn(current, result.stdout)
        self.assertNotIn(expected, result.stdout)

    def test_repeated_check_preserves_cancelled_record_snapshot(self):
        evidence = dict(mode="cancel", before=["A", "B"], after=["A", "B"], complete=True, writes=0)
        before = json.dumps(evidence)
        self.assertEqual(check(evidence), {})
        self.assertEqual(check(evidence), {})
        self.assertEqual(before, json.dumps(evidence))

    def test_cancelled_write_is_flagged_even_when_records_match(self):
        evidence = dict(mode="cancel", before=["A"], after=["A"], complete=True, writes=1)
        self.assertEqual(check(evidence), {"writes": 1})

    def test_duplicate_destination_is_unverified(self):
        self.assertEqual(same_destination(["A", "B"], ["A", "A"])["status"], "unverified")

    def test_replacement_record_fails_identity(self):
        self.assertEqual(same_destination(["A", "B"], ["A", "C"])["status"], "failed")
