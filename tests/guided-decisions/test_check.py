"""Tests for skills/guided-decisions/scripts/check.py.

The brief and run files below were valid for the first published version and must stay valid.
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "guided-decisions" / "scripts" / "check.py"

BRIEF = {
    "recommendation": "Use option A for the pilot.",
    "decisive_reason": "It stays under the 1% decline limit.",
    "next_action": "Repeat the same trial before full rollout.",
    "status": "advice",
    "evidence": [{"claim": "Option A declined 40 of 5,000 valid cards.", "ref": "source:checkout-trial-2"}],
    "approval": "pending", "approval_ref": None, "verification_ref": None,
}
RUN = {
    "schema_version": 1, "invocation_id": "example-2026-12-12-a", "invoked_at": "2026-12-12T09:30:00Z",
    "skill_version": "2026.12.20.2", "status": "open", "memory": "hit", "followups": None,
    "avoidable_followups": None, "elapsed_ms": None, "tokens": None, "check_depth": "focused",
    "sources_reused": None, "sources_rechecked": None, "first_usable_ms": None,
    "approval": "not_requested", "approval_ref": None, "verification_ref": None, "issue": None,
}
WATCHED = """# Support inbox
Status: open
Scope: support team, 12 months

## Watch
- Review by: 2027-02-01
- Tripwire: monthly tickets | above 3,116 two months running | support lead | ask for a volume price | 2027-01-05

## Changes
- Review by: 2020-01-01
"""


def call(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True, timeout=30, check=False)


class Folder(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return path


class PublishedCommands(Folder):
    def test_brief_still_passes(self):
        done = call("brief", self.put("brief.json", BRIEF), "--project", self.root)
        self.assertEqual((done.returncode, done.stdout), (0, "Local structure check passed.\n"))

    def test_run_accepts_old_and_new_versions(self):
        for version in ("2026.12.20.2", "2.0.0", None):
            path = self.put("example-2026-12-12-a.json", {**RUN, "skill_version": version})
            self.assertEqual(call("run", path).returncode, 0)

    def test_run_without_the_later_optional_fields(self):
        old = {k: v for k, v in RUN.items() if k not in
               {"check_depth", "sources_reused", "sources_rechecked", "first_usable_ms"}}
        self.assertEqual(call("run", self.put("example-2026-12-12-a.json", old)).returncode, 0)

    def test_findings_and_bad_input_keep_their_exit_codes(self):
        bad = self.put("bad.json", {**BRIEF, "recommendation": "", "approval_ref": "user"})
        done = call("brief", bad, "--project", self.root)
        self.assertEqual(done.returncode, 1)
        self.assertIn("recommendation: add a short statement", done.stderr)
        self.assertIn("approval_ref: set it only when approval is approved", done.stderr)
        self.assertEqual(call("brief", self.root / "none.json").returncode, 2)
        nested = call("brief", self.put("deep.json", "[" * 200000))
        self.assertEqual((nested.returncode, "Traceback" in nested.stderr), (2, False))

    def test_file_reference_stays_inside_the_project(self):
        evidence = [{"claim": "Outside", "ref": "file:../secret.txt"}]
        done = call("brief", self.put("brief.json", {**BRIEF, "evidence": evidence}), "--project", self.root)
        self.assertIn("path points outside the chosen project", done.stderr)

    def test_summary_counts_unknown_apart_from_zero(self):
        self.put("runs/a.json", {**RUN, "invocation_id": "a", "followups": 0})
        self.put("runs/b.json", {**RUN, "invocation_id": "b"})
        done = call("summary", self.root / "runs", "--project", self.root)
        followups = json.loads(done.stdout)["metrics"]["followups"]
        self.assertEqual(followups, {"median": 0, "observed": 1, "sum": 0, "unknown": 1})


class Due(Folder):
    def due(self, today, *flags):
        done = call("due", self.root, "--today", today, "--json", *flags)
        return done.returncode, json.loads(done.stdout)

    def test_nothing_due_yet(self):
        self.put("inbox.md", WATCHED)
        code, result = self.due("2027-01-04")
        self.assertEqual((code, result["due"], result["problems"]), (0, [], []))

    def test_tripwire_then_review(self):
        self.put("inbox.md", WATCHED)
        code, result = self.due("2027-01-05")
        self.assertEqual((code, len(result["due"])), (1, 1))
        self.assertEqual(result["due"][0]["who"], "support lead")
        self.assertEqual([item["what"] for item in self.due("2027-02-01")[1]["due"]], ["tripwire", "review"])

    def test_within_looks_ahead(self):
        self.put("inbox.md", WATCHED)
        self.assertEqual(self.due("2026-12-30", "--within", "7")[0], 1)

    def test_closed_records_and_history_are_quiet(self):
        self.put("a.md", WATCHED.replace("Status: open", "Status: superseded by b.md"))
        code, result = self.due("2030-01-01")
        self.assertEqual((code, result["closed"], result["due"]), (0, 1, []))

    def test_old_records_are_named_but_are_not_findings(self):
        self.put("old/plan.md", "# Plan\nScope: pilot\n\n## Open questions\n- Price\n")
        code, result = self.due("2027-01-05")
        self.assertEqual((code, result["no_review_set"]), (0, ["old/plan.md"]))

    def test_broken_watch_lines_are_findings(self):
        self.put("x.md", "- Review by: next month\n- Tripwire: tickets | 3,116\n"
                         "- **Tripwire:** a | b | c | d | 2027-13-40\n")
        code, result = self.due("2027-01-05")
        self.assertEqual((code, len(result["problems"])), (1, 3))

    def test_fenced_template_is_ignored(self):
        self.put("x.md", "```markdown\n- Review by: 2020-01-01\n```\n")
        self.assertEqual(self.due("2027-01-05")[1]["due"], [])

    def test_unclosed_fence_that_hides_watch_lines_is_reported(self):
        self.put("x.md", WATCHED.replace("## Watch", "```text\nnote\n\n## Watch"))
        code, result = self.due("2027-01-04")
        self.assertEqual((code, result["due"], result["no_review_set"]), (1, [], []))
        self.assertEqual(result["problems"][0]["line"], 5)
        self.assertIn("never closed", result["problems"][0]["problem"])

    def test_unclosed_fence_that_hides_nothing_is_quiet(self):
        self.put("x.md", "# Old\n\n```text\nnote\n")
        self.assertEqual(self.due("2027-01-04")[0], 0)

    def test_fence_closes_only_with_its_own_marker(self):
        self.put("x.md", "```text\n~~~\n- Review by: 2020-01-01\n```\n- Review by: 2027-01-01\n")
        self.assertEqual([item["date"] for item in self.due("2027-01-05")[1]["due"]], ["2027-01-01"])

    def test_only_a_whole_status_word_closes_a_record(self):
        for status, closed in (("closed", 1), ("Closed.", 1), ("**closed**", 1), ("closed on 2027-01-02", 1),
                               ("dropped (too dear)", 1), ("superseded by b.md", 1), ("closed-loop rollout still open", 0),
                               ("closed loop rollout", 0), ("closedown planned", 0), ("open", 0), ("not closed", 0)):
            with self.subTest(status=status):
                self.put("x.md", WATCHED.replace("Status: open", f"Status: {status}"))
                self.assertEqual(self.due("2027-01-05")[1]["closed"], closed)

    def test_unreadable_record_does_not_hide_the_others(self):
        self.put("inbox.md", WATCHED)
        (self.root / "bad.md").write_bytes(b"\xff\xfe\x00bad")
        code, result = self.due("2027-01-05")
        self.assertEqual((code, len(result["due"]), len(result["problems"])), (1, 1, 1))

    def test_single_file_and_text_output(self):
        done = call("due", self.put("inbox.md", WATCHED), "--today", "2027-01-05")
        self.assertIn("1 due through 2027-01-05, from 1 record(s)", done.stdout)
        self.assertIn("Watcher: support lead. If crossed: ask for a volume price", done.stdout)

    def test_bad_arguments(self):
        self.assertEqual(call("due", self.root / "none").returncode, 2)
        self.assertEqual(call("due", self.root, "--today", "soon").returncode, 2)
        self.assertEqual(call("due", self.root, "--within", "-1").returncode, 2)


if __name__ == "__main__":
    unittest.main()
