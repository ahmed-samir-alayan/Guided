"""Behavior tests for scripts/work.py: one command to open, one to close."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest

from helpers import SCRIPTS, TempRepo, run

DESK = Path(__file__).resolve().parent / "fixtures" / "course-desk"
LOANS = SCRIPTS.parent / "evals" / "overdue-count-differs" / "files"
MAINTENANCE = SCRIPTS.parent / "evals" / "cancel-request-arabic" / "files"
WAITING = "Add a waiting list to full courses. When a seat gets free, offer it to the first person for 24 hours, then to the next."
OVERDUE = "The overview says 5 overdue but the overdue list shows 3. Which is right? Please fix it."
GOOD_REPLY = "People can now join a waiting list. Observed: the first person gets the offer. Not run: real mail."


class WorkCase(TempRepo):
    def open(self, request, mode="build", source=None, *args):
        if source:
            shutil.copytree(source, self.root, dirs_exist_ok=True)
        self.folder = self.root.parent / "work"
        done = run("work.py", "open", self.root, "--mode", mode, "--request", request, "--out", self.folder, *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def sheet(self):
        return (self.folder / "worksheet.md").read_text("utf-8")

    def titles(self):
        return re.findall(r"^\d+\. \[([\w-]+)\] (.*)$", self.sheet(), re.M)

    def answer(self, start, text):
        """Answer the rows whose key starts with this."""
        out = re.sub(rf"(?ms)(^\d+\. \[{re.escape(start)}[\w-]*\].*?^   answer:)[^\n]*", lambda m: m.group(1) + " " + text, self.sheet())
        (self.folder / "worksheet.md").write_text(out, "utf-8")

    def answer_all(self, text):
        for number, (key, _) in enumerate(self.titles()):
            self.answer(key, text.replace("#", str(number)))

    def reply(self, text=GOOD_REPLY):
        (self.folder / "reply.md").write_text(text, "utf-8")

    def close(self):
        done = run("work.py", "close", self.folder)
        self.assertEqual(done.stderr, "")
        return done

    def problem(self, key, out):
        number = next(i for i, (k, _) in enumerate(self.titles(), 1) if k.startswith(key))
        found = re.search(rf"^ROW {number}  (.*)$", out, re.M)
        return found.group(1) if found else ""


class Opening(WorkCase):
    def test_every_action_on_the_same_records_is_raised(self):
        out = self.open(WAITING, source=DESK)
        for name, words in {"merge_people": "two records become one", "delete_person": "goes away", "call_off_course": "ends early", "leave_course": "goes away", "set_seats": "the limit goes up or down"}.items():
            self.assertRegex(out, rf"`{name}` acts on the same records: .*{words}")

    def test_limits_times_jobs_and_written_rules_are_raised(self):
        out = self.open(WAITING, source=DESK)
        for text in ("does only one get the last one, also if the old code already had the hole", "desk/courses.py:18", "LEAVE_CUTOFF_HOURS = 48", "QUIET_FROM, QUIET_TO = 21, 8",
                     "A job may run late", "desk/sweep.py:1", "Who waits for something here", "desk/messages.py:6", "No messages between 21:00 and 08:00", "people 3, courses 1", "One test for each new rule"):
            self.assertIn(text, out)
        self.assertLessEqual(len(self.titles()), 24)

    def test_a_new_thing_can_be_seen_changed_and_taken_back(self):
        for request in (WAITING, "عايز الموظف يحجز قاعة"):
            with self.subTest(request=request):
                self.assertRegex(self.open(request, "build", DESK), r"SEE where it stands, CHANGE it, and TAKE IT BACK.*Can staff do each")
                shutil.rmtree(self.folder)
        self.assertNotIn("TAKE IT BACK", self.open("Merge both reports into one page", "build", DESK))

    def test_a_merge_asks_for_what_the_dropped_record_holds(self):
        self.assertRegex(self.open(WAITING, source=DESK), r"`merge_people`.*what it HOLDS, such as an open offer")

    def test_a_status_list_and_screens_are_raised(self):
        out = self.open("Let the owner cancel a request until a technician starts", source=MAINTENANCE)
        for text in ("`status` has done, new, in_progress", "jobs/reminder.js:6  negative test", "src/summary.js:4 reads", "This list shows only some rows", "another script than Latin", "at 360 pixels", "someone else's record"):
            self.assertIn(text, out)

    def test_an_arabic_request_finds_its_kinds(self):
        out = self.open("عايز صاحب الطلب يقدر يلغي طلبه", source=MAINTENANCE)
        self.assertIn("[case-status", out)

    def test_fix_mode_asks_for_causes_harm_and_repair(self):
        out = self.open(OVERDUE, "fix", LOANS)
        for text in ("a calendar day read as a moment", "src/loans.js:8", "jobs/notices.js:11", "cause: <one sentence> | test:", "What was already saved, sent, closed, or paid", "data/notices.json  8 records",
                     "the new code goes live first, then this exact command", "safe to run twice", "still OPEN and uses the same old rule"):
            self.assertIn(text, out)
        self.assertNotIn("One test for each new rule", out)

    def test_the_project_is_not_touched(self):
        shutil.copytree(DESK, self.root, dirs_exist_ok=True)
        before = self.snapshot()
        self.open(WAITING)
        self.close()
        self.assertEqual(before, self.snapshot())
        self.assertTrue((self.folder / "before" / "marks.json").exists())

    def test_an_empty_folder_and_a_temporary_work_folder(self):
        done = run("work.py", "open", self.root, "--request", "a small app to track lent tools")
        self.assertEqual(done.returncode, 0, done.stderr)
        folder = Path(re.search(r"CLOSE WITH: .* close (\S+)", done.stdout).group(1).strip("'"))
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertTrue((folder / "worksheet.md").exists())

    def test_secrets_are_hidden(self):
        self.write({"src/a.js": "export const cancelClaim = (id, password = 'hunter2hunter2') => id\n"})
        self.assertNotIn("hunter2", self.open("cancel a claim") + self.sheet())


class Closing(WorkCase):
    def test_empty_rows_and_a_missing_reply_block(self):
        self.open(WAITING, source=DESK)
        done = self.close()
        self.assertEqual(done.returncode, 1)
        self.assertEqual(len(re.findall(r"^ROW \d+  no answer", done.stdout, re.M)), len(self.titles()))
        for text in ("write the reply to the user", "NOT CLOSED", "PROOF COMMANDS", "python3 -m unittest discover -s tests", "REPLY SHAPE"):
            self.assertIn(text, done.stdout)

    def test_weak_answers_are_refused(self):
        self.open(WAITING, source=DESK)
        self.reply()
        cases = [("limit", "done: desk/courses.py:18 looks safe", "reading the code is not enough"), ("limit", "done: works", "in words that fit"), ("limit", "it is fine", "start with done:"),
                 ("saved", "done: desk/courses.py:999 handled there", "not a line with code"), ("saved", "done: old records keep working well", "add the proof"), ("saved", "n/a: no", "in words that fit"),
                 ("tests", "done: test_never_written", "there is no test named test_never_written"), ("tests", "done: the suite covers every refusal", "none of these words"), ("tests", "n/a: this change is too small for tests", "needs its tests"),
                 ("action", "done: desk/people.py:5 follows the kept person", "this work changed nothing there"), ("saved", "planned: later in the second step", "only for a plan")]
        for key, text, says in cases:
            with self.subTest(text=text):
                self.answer(key, text)
                self.assertIn(says.lower(), self.problem(key, self.close().stdout).lower())

    def test_a_deadline_needs_its_latest_moment(self):
        self.open(WAITING, source=DESK)
        self.write({"tests/test_late.py": "def test_an_offer_after_its_end_is_refused():\n    assert True\n"})
        self.answer("time", "done: test_an_offer_after_its_end_is_refused")
        self.assertIn("latest moment", self.problem("time", self.close().stdout))
        self.answer("time", "done: test_an_offer_after_its_end_is_refused, latest accept is 8 June 09:59, cut-off 8 June 10:00, start 10 June 10:00")
        self.assertEqual(self.problem("time", self.close().stdout), "")
        self.answer("time", "done: desk/courses.py:6 the latest is 09:59")
        self.assertIn("reading the code is not enough", self.problem("time", self.close().stdout))

    def test_good_proofs_are_accepted(self):
        self.open(WAITING, source=DESK)
        self.write({"tests/test_waiting.py": "import unittest\n\nclass W(unittest.TestCase):\n    def test_one_seat_goes_to_one_of_eight(self):\n        self.assertTrue(True)\n",
                    "desk/people.py": (self.root / "desk/people.py").read_text().replace("    save(data)\n", "    follow_waiting(data)\n    save(data)\n", 1)})
        for key, text in (("limit", "done: test_one_seat_goes_to_one_of_eight"), ("job", "done: `python3 -m desk.sweep` -> the late offer was refused"), ("tests", "done: test_one_seat_goes_to_one_of_eight"),
                          ("action", "done: desk/people.py:8 the list follows the kept person"), ("saved", "n/a: an old course simply has no list yet")):
            self.answer(key, text)
            self.assertEqual(self.problem(key, self.close().stdout), "", key)

    def test_the_same_words_cannot_answer_everything(self):
        self.open(WAITING, source=DESK)
        self.answer_all("n/a: this can not happen in this app")
        self.assertIn("the same words answer more than three rows", self.close().stdout)

    def test_too_many_rows_not_run(self):
        self.open(WAITING, source=DESK)
        self.answer_all("not run: there was no time for number #")
        self.assertRegex(self.close().stdout, r"ROW -  \d+ rows are not run")

    def test_a_new_status_raises_what_still_misses_it(self):
        self.open("Let the owner cancel a request", source=MAINTENANCE)
        path = self.root / "src/requests.js"
        path.write_text(path.read_text("utf-8") + "\nexport const cancel = (user, id, now) => save({ ...find(id), status: 'cancelled', closedAt: now })\n", "utf-8")
        out = self.close().stdout
        self.assertRegex(out, r"`cancelled` is new in `status`")
        for text in ("jobs/reminder.js:6", "closedAt is written with cancelled", "Each one twice at the same moment", "probe.json", "PORT=4999 node src/server.js", "never pkill or killall"):
            self.assertIn(text, out)
        spec = json.loads((self.folder / "probe.json").read_text("utf-8"))
        self.assertEqual(spec["race"][0]["path"][:14], "/api/requests/")
        self.assertTrue(spec["race"][0]["path"].endswith("/cancel"))
        self.assertIn("hassan", spec["roles"])
        self.assertIn("jobs/reminder.js:6", self.close().stdout, "the places are shown again")
        self.assertEqual(self.sheet().count("[left-cancelled]"), 1)

    def test_a_question_goes_away_with_its_cause(self):
        self.open("Let the owner cancel a request", source=MAINTENANCE)
        path = self.root / "src/requests.js"
        old = path.read_text("utf-8")
        path.write_text(old + "\nexport const cancel = (id) => save({ ...find(id), status: 'cancelled' })\n", "utf-8")
        self.assertIn("is new in `status`", self.close().stdout)
        path.write_text(old, "utf-8")
        self.assertNotIn("is new in `status`", self.close().stdout)

    def test_each_cause_needs_its_own_new_test(self):
        self.open(OVERDUE, "fix", LOANS)
        self.answer("causes", "cause: the due day is read as midnight in UTC | test: lists the oldest overdue loan first")
        self.assertIn("has no new test", self.problem("causes", self.close().stdout))
        path = self.root / "test/loans.test.js"
        path.write_text(path.read_text("utf-8") + "\ntest('is late from the next office day', () => { assert.ok(true) })\n", "utf-8")
        self.answer("causes", "cause: the due day is read as midnight in UTC | test: is late from the next office day")
        self.assertEqual(self.problem("causes", self.close().stdout), "")

    def test_guesses_need_a_reason(self):
        self.open(OVERDUE, "fix", LOANS)
        self.answer("guess", "no")
        self.assertIn("how you know", self.problem("guess", self.close().stdout))
        self.answer("guess", "yes: at 06:30 UTC a loan due today counts as late")
        self.assertEqual(self.problem("guess", self.close().stdout), "")

    def test_the_reply_is_read(self):
        self.open(WAITING, source=DESK)
        for text, says in (("word " * 260 + "not run", "Say it in 200"), ("I ran impact.py. Not run: mail.", "words of this skill"), ("تم تنفيذ قائمة الانتظار بالكامل ولم أجرب البريد", "did not write in Arabic"),
                           ("Changed a.py, b.py, c.py, d.py and e.py. Not run: mail.", "lists files")):
            self.reply(text)
            self.assertIn(says, self.close().stdout)
        self.reply("All done.")
        self.assertIn("LOOK   the reply does not say what was not run", self.close().stdout)

    def test_an_arabic_request_needs_an_arabic_reply(self):
        self.open("عايز صاحب الطلب يقدر يلغي طلبه", source=MAINTENANCE)
        self.reply("The owner can cancel now. Not run: mail.")
        self.assertIn("the user wrote in Arabic", self.close().stdout)

    def test_a_read_only_request_with_a_change_does_not_close(self):
        self.open("Is the waiting list really finished?", "prove", DESK)
        self.write({"notes.txt": "x"})
        self.assertIn("FIX    this request allows no change: added notes.txt", self.close().stdout)

    def test_everything_answered_closes(self):
        self.open("Is enrolment really finished?", "prove", DESK)
        self.answer_all("done: `python3 -m unittest discover -s tests` -> 1 test passed, checked for row #")
        for key, _ in self.titles():
            if "case-" in key:
                self.answer(key, f"n/a: this app has nothing like that, {key}")
        self.reply("Not finished. Eight people at once can all get the last seat. Not run: real mail.")
        done = self.close()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("CLOSED:", done.stdout)


class Generated(WorkCase):
    def test_the_race_script_runs_and_shows_the_hole(self):
        self.open(WAITING, source=DESK)
        out = self.close().stdout
        self.assertIn("race-enrol.py", out)
        shutil.copytree(self.root, self.folder / "try")
        script = self.folder / "race-enrol.py"
        text = script.read_text("utf-8").replace("(course_id, person_id,)", "('c1', f'n{i}')")
        script.write_text(text + "\nfrom desk.store import load\nprint('SEATS', len(load()['courses']['c1']['people']))\n", "utf-8")
        data = json.loads((self.folder / "try/data/desk.json").read_text("utf-8"))
        data["courses"]["c1"]["people"] = ["p1"]
        (self.folder / "try/data/desk.json").write_text(json.dumps(data), "utf-8")
        done = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        self.assertRegex(done.stdout, r"\d of 8 succeeded", done.stderr)
        self.assertIn("SEATS", done.stdout)


class BadInput(WorkCase):
    def test_bad_input_exits_2(self):
        (self.root.parent / "full").mkdir()
        (self.root.parent / "full" / "x").write_text("x")
        for args, says in ((["open", self.root], "needs the user's own words"), (["open", self.root / "no", "--request", "add a thing"], "not a folder"),
                           (["open", self.root, "--request", "add a thing", "--out", self.root / "in"], "outside the project"), (["open", self.root, "--request", "add a thing", "--out", self.root.parent / "full"], "is not empty"),
                           (["open", self.root, "--request", "add a thing", "--kinds", "nonsense"], "no kind"), (["close", self.root], "is not a work folder")):
            done = run("work.py", *args)
            self.assertEqual(done.returncode, 2, says)
            self.assertIn(says, done.stderr)
            self.assertNotIn("Traceback", done.stderr)
        self.assertIn("close", run("work.py", "--help").stdout)


if __name__ == "__main__":
    unittest.main()
