"""Behavior tests for scripts/impact.py."""

import json
from pathlib import Path
import shutil
import unittest

from helpers import TempRepo, run

MANY = Path(__file__).resolve().parent / "fixtures" / "many-languages"
OLD = "pending,approved,rejected"


class ImpactCase(TempRepo):
    def impact(self, *args, folder=None):
        done = run("impact.py", folder or self.root, *args, "--json")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        self.assertEqual(done.stderr, "")
        return json.loads(done.stdout), done.returncode

    def places(self, rows):
        return {row["at"].split("-")[0] if row["at"].count(":") == 1 else row["at"]: row for row in rows}


class ManyLanguages(ImpactCase):
    @classmethod
    def setUpClass(cls):
        done = run("impact.py", MANY, "--siblings", OLD, "--json")
        cls.data = json.loads(done.stdout)
        cls.decide = {row["at"].partition("-")[0]: row for row in cls.data["decide"]}

    def risk(self, at, words):
        self.assertIn(at, self.decide)
        self.assertIn(words, self.decide[at]["risk"])

    def test_field_and_date_written_with_it_are_found(self):
        self.assertEqual(self.data["fields"], ["status"])
        self.assertEqual(sorted(self.data["companions"]), ["decidedAt", "decided_at"])

    def test_subtraction(self):
        self.risk("web/src/summary.ts:5", "by subtraction")
        self.risk("go/claim.go:22", "by subtraction")

    def test_negative_tests_in_each_language(self):
        for at in ("api/views.py:5", "api/tasks.py:3", "cs/Claim.cs:9", "dart/claim.dart:9", "db/001.sql:6", "java/Claim.java:13",
                   "php/app/ClaimController.php:5", "rails/app/models/claim.rb:4", "swift/Claim.swift:14", "templates/claims.html:6"):
            with self.subTest(at=at):
                self.risk(at, "negative test")

    def test_last_branch_takes_the_rest(self):
        for at in ("api/views.py:19", "rails/app/views/claims/show.html.erb:1", "web/src/Badge.tsx:8"):
            with self.subTest(at=at):
                self.risk(at, "last branch")

    def test_closed_sets(self):
        for at in ("web/src/types.ts:1", "api/models.py:6", "db/001.sql:3", "rails/app/models/claim.rb:2", "php/app/Claim.php:3", "php/app/ClaimController.php:4",
                   "java/Claim.java:1", "kt/Claim.kt:1", "cs/Claim.cs:1", "swift/Claim.swift:2", "dart/claim.dart:1", "openapi.yaml:7", "proto/claim.proto:3",
                   "schema.graphql:2", "prisma/schema.prisma:2"):
            with self.subTest(at=at):
                self.risk(at, "closed set")

    def test_switches_maps_translations_and_styles(self):
        self.risk("java/Claim.java:6", "no branch")
        self.risk("go/claim.go:13", "default branch")
        self.risk("kt/Claim.kt:4", "default branch")
        self.risk("swift/Claim.swift:9", "default branch")
        self.risk("web/src/Badge.tsx:2", "lookup by value")
        self.risk("web/locales/ar.json:4", "text for these values")
        self.risk("web/src/badge.css:2", "style per value")
        self.assertEqual(self.decide["api/export.py:1"]["kind"], "export")
        self.assertEqual(self.decide["api/tasks.py:3"]["kind"], "schedule")

    def test_readers_that_never_name_the_value(self):
        self.assertEqual(sorted(self.data["reads_companion"]), ["api/views.py:9", "web/src/summary.ts:6"])
        self.assertIn("web/src/Badge.tsx:8", self.data["built_from"])
        self.assertEqual(self.data["through"]["decided"], ["rails/app/views/claims/show.html.erb:6"])

    def test_ordinary_words_are_left_out(self):
        shown = json.dumps(self.data)
        self.assertNotIn("useDialog", shown)
        self.assertNotIn("policy.md:3", shown)
        self.assertLessEqual(len(self.data["one_value"]), 6)


class AfterTheEdit(ImpactCase):
    def test_lists_only_what_is_left(self):
        shutil.copytree(MANY, self.root, dirs_exist_ok=True)
        before, code = self.impact("--siblings", OLD, "--added", "cancelled")
        self.assertEqual((code, before["handled"]), (1, []))
        types = self.root / "web/src/types.ts"
        types.write_text(types.read_text().replace("| 'rejected'", "| 'rejected' | 'cancelled'"))
        after, code = self.impact("--siblings", OLD, "--added", "cancelled")
        self.assertEqual(code, 1)
        self.assertEqual(len(before["decide"]) - len(after["decide"]), 1)
        self.assertEqual([row["at"] for row in after["handled"]], ["web/src/types.ts:1"])

    def test_nothing_left_exits_0(self):
        self.write({"a.ts": "type S = 'pending' | 'approved' | 'cancelled'\nconst x = (s: S) => s === 'approved'\n"})
        data, code = self.impact("--siblings", "pending,approved", "--added", "cancelled")
        self.assertEqual((code, data["decide"]), (0, []))
        self.assertEqual(len(data["one_value"]), 1)

    def test_a_date_used_for_a_second_meaning_is_named(self):
        self.write({"claims.js": "const approve = (c) => ({ ...c, status: 'approved', decidedAt: now() })\n\n\n\n\n\n\n\n"
                                 "const cancel = (c) => ({ ...c, status: 'cancelled', decidedAt: now() })\n",
                    "stats.js": "export const waiting = (rows) => rows.filter((c) => !c.decidedAt && c.status !== 'rejected')\n"})
        done = run("impact.py", self.root, "--siblings", "approved,rejected", "--added", "cancelled")
        self.assertIn("decidedAt is written with cancelled at claims.js:9", done.stdout)
        self.assertEqual(done.returncode, 1)

    def test_a_date_of_its_own_is_not_questioned(self):
        self.write({"claims.js": "const approve = (c) => ({ ...c, status: 'approved', decidedAt: now() })\n\n\n\n\n\n\n\n"
                                 "const cancel = (c) => ({ ...c, status: 'cancelled', cancelledAt: now() })\n"})
        self.assertNotIn("SECOND MEANING", run("impact.py", self.root, "--siblings", "approved,rejected", "--added", "cancelled").stdout)

    def test_a_wrong_spelling_is_pointed_out(self):
        self.write({"a.ts": "type S = 'pending' | 'approved' | 'canceled'\n"})
        done = run("impact.py", self.root, "--siblings", "pending,approved", "--added", "cancelled")
        self.assertIn("cancelled is not in the code yet", done.stdout)


class Shapes(ImpactCase):
    def test_every_naming_style(self):
        self.write({"a.ts": "const L = {\n  inProgress: 'Working',\n  onHold: 'Waiting',\n}\n",
                    "b.py": "class S(Enum):\n    IN_PROGRESS = 1\n    ON_HOLD = 2\n", "c.css": ".tag--in-progress { color: red }\n.tag--on-hold { color: blue }\n",
                    "d.json": '{"rows": [{"state": "in_progress"}, {"state": "on_hold"}]}\n'})
        data, _ = self.impact("--siblings", "in_progress,on_hold")
        found = {row["at"].split(":")[0] for row in data["decide"]}
        self.assertEqual(found, {"a.ts", "b.py", "c.css", "d.json"})

    def test_roles_and_languages_work_too(self):
        self.write({"access.js": "export const canEdit = (user) => user.role !== 'guest'\nconst ROLES = ['admin', 'editor', 'guest']\n",
                    "i18n.js": "const TEXT = {\n  en: { save: 'Save' },\n  ar: { save: 'حفظ' },\n}\n"})
        roles, _ = self.impact("--siblings", "admin,editor,guest")
        self.assertIn("negative test", " ".join(r["risk"] for r in roles["decide"]))
        languages, _ = self.impact("--siblings", "en,ar")
        self.assertEqual([r["at"] for r in languages["decide"]], ["i18n.js:2-3"])

    def test_a_check_that_refuses_other_values(self):
        self.write({"r.js": "if (!['approved', 'declined'].includes(decision)) throw refuse(400, 'Choose')\n"})
        data, _ = self.impact("--siblings", "approved,declined")
        self.assertIn("closed set", data["decide"][0]["risk"])

    def test_common_words_need_better_evidence(self):
        self.write({"menu.js": "const isOpen = true\nmenu.open()\nwindow.open('/x')\nel.classList.add('open')\n",
                    "ticket.js": "if (ticket.status === 'open') count++\nif (ticket.status === 'closed') done++\n"})
        data, _ = self.impact("--siblings", "open,closed")
        self.assertNotIn("menu.js", json.dumps(data))
        self.assertIn("ticket.js", json.dumps(data))

    def test_comments_are_not_places(self):
        self.write({"a.js": "// status === 'approved' or 'rejected'\n# 'approved' 'rejected'\nif (c.status !== 'approved') x()\n"})
        data, _ = self.impact("--siblings", "approved,rejected")
        self.assertEqual([row["at"] for row in data["decide"]], ["a.js:3"])
        self.assertEqual(data["one_value"], [])

    def test_a_longer_value_is_not_the_shorter_one(self):
        self.write({"a.py": "KINDS = ['paid', 'partially_paid', 'refunded']\nif s == 'partially_paid': x()\n"})
        data, _ = self.impact("--siblings", "paid,refunded", "--added", "partially_paid")
        self.assertEqual(data["decide"], [])
        self.assertEqual(data["one_value"], [])

    def test_minus_signs_that_are_not_subtraction(self):
        self.write({"a.css": ".x-approved { color: red }\n", "b.html": "<b class=\"chip chip-approved\">x</b><b class=\"chip chip-rejected\">y</b>\n"})
        data, _ = self.impact("--siblings", "approved,rejected")
        self.assertNotIn("subtraction", json.dumps(data))


class Safety(ImpactCase):
    def test_it_writes_nothing_and_leaves_no_cache(self):
        self.write({"a.ts": "type S = 'pending' | 'approved'\n"})
        before = self.snapshot()
        self.impact("--siblings", "pending,approved")
        self.assertEqual(before, self.snapshot())

    def test_secrets_are_hidden_and_binary_is_skipped(self):
        self.write({"a.js": "const T = { approved: 'x', rejected: 'y' }; const password = 'hunter2hunter2'\n", "b.js": b"\0approved rejected"})
        done = run("impact.py", self.root, "--siblings", "approved,rejected")
        self.assertNotIn("hunter2", done.stdout)
        self.assertIn("Not read", done.stdout)

    def test_hostile_text_does_not_stall_it(self):
        for name, unit in {"a.ts": "!status ", "b.py": "approved ", "c.css": ".approved{", "d.js": "'approved' ? ", "e.sql": "- " * 40 + "approved\n"}.items():
            self.write({name: "\n".join([(unit * (1800 // len(unit)))] * 150)})
        done = run("impact.py", self.root, "--siblings", "approved,rejected", timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_bad_input_exits_2(self):
        for args, says in ((["--siblings", ","], "needs 1 to 15"), (["--siblings", "a"], "at least 2 letters"),
                           (["--siblings", "aa,bb", "--added", "AA"], "must be a new value"), (["--siblings", "aa", "--max", "0"], "--max")):
            done = run("impact.py", self.root, *args)
            self.assertEqual(done.returncode, 2)
            self.assertIn(says, done.stderr)
            self.assertNotIn("Traceback", done.stderr)
        self.assertEqual(run("impact.py", self.root / "none", "--siblings", "aa").returncode, 2)

    def test_empty_folder_and_help(self):
        self.assertEqual(run("impact.py", self.root, "--siblings", "aa,bb").returncode, 0)
        self.assertIn("--added", run("impact.py", "--help").stdout)


if __name__ == "__main__":
    unittest.main()
