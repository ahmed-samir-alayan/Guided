"""Tests for decide.py: the reading sheet, its questions, and the look over what was written.

Three made-up cases: a workshop with too many orders, a half-paid contract, and school repairs with coded items.
Run from the repository root: python3 -m unittest discover -s tests/guided-decisions
"""

from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "guided-decisions" / "scripts"
SCRIPT = SCRIPTS / "decide.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

from comparelib import facts  # noqa: E402
from comparelib.closing import parse_answers, unexplained  # noqa: E402
from comparelib.harvest import dates_in, gather, harvest  # noqa: E402

TODAY = date(2026, 12, 24)
WORKSHOP = {
    "capacity.md": """# Workshop hours, 4 to 29 January 2027
- CNC machine: 30 hours a week. It is closed for service on 12 January, so 6 hours are lost that week.
- Finishing room: 90 hours for the whole period.
- We work Sunday to Thursday. The workshop is closed on 7 January and 25 January.
""",
    "orders.csv": """Order,CNC hours,Finishing hours,Margin EGP,Note
School benches,34,22,41000,delivery 21 January
Clinic counters,28,26,39500,
Hotel headboards,46,30,52000,needs the veneer jig first
Veneer jig,9,2,0,we build it ourselves
Cafe tables,24,18,27000,
Museum cases,38,20,47000,client pays only after inspection
""",
    "mail.eml": """From: Karim Adel <karim@example.test>
To: Workshop <shop@example.test>
Subject: January plan

I propose we do Hotel headboards, Museum cases and School benches.
I already told the hotel that the headboards will be ready on 28 January.
""",
    "rules.md": """- School benches: the contract was signed in November. We must deliver them.
- Hossam may approve up to 20,000 EGP alone. Above that Nesma signs.
- The veneer supplier wants the order in writing by 8 January. Orders count when they are received, until 15:00.
- The January plan is decided at the meeting on Sunday 10 January 2027 at 11:00.
- Hotel headboards could take 55 CNC hours.
""",
}
SCHOOL = {
    "jobs.md": """# School repair jobs, summer 2027
| Code | Job | Carpenter days | Cost EGP | Saved a year EGP |
| --- | --- | --- | --- | --- |
| R1 | New stair rail, building B | 6 | 42000 | 0 |
| R2 | Replace classroom windows | 20 | 180000 | 96000 |
| R3 | Rebuild the library shelves | 14 | 65000 | 40000 |
| R4 | Insulate the roof, building A | 18 | 150000 | 110000 |
| R5 | Scaffolding for building A | 5 | 38000 | 0 |
| R6 | Repaint the sports hall | 9 | 70000 | 12000 |
| R7 | New kitchen doors | 7 | 30000 | 26000 |
""",
    "notes.md": """- The safety inspector requires R1 before the school opens. No rail, no opening.
- R4 needs R5 first. The same scaffolding can also be used for R2.
- Budget for the summer: 330,000 EGP.
- We have two carpenters for 24 days each, 48 carpenter days.
- Hoda, head of maintenance: R2 takes 20 days. The window firm wrote 26 days, because the frames are old.
- Tarek (parents' council): Everyone wants the sports hall. It is the cheapest and the fastest job.
- Tarek told the football club that the hall will be ready on 1 September 2027.
- Hoda may approve up to 60,000 EGP. Above that the school board approves.
- The board meets on Sunday 13 June 2027 at 17:00.
- The scaffolding firm holds its price until Friday 11 June 2027. The order counts when it is received, until 14:00.
- The school office is closed on Friday and Saturday.
""",
}
FARM = {
    "contract.md": """# Contract GH-31, irrigation system
Supplier: Nile Drip. Address for notices: legal@niledrip.example, in Arabic.
7.1 Total price 640,000 EGP without VAT. Paid so far: 384,000 EGP without VAT.
7.2 The balance is due in two instalments of 128,000 EGP without VAT, on delivery and on start-up.
7.3 Installation of the pump station is not included. Nile Drip charges 46,000 EGP without VAT for it.
9.1 The buyer may stop the contract with written notice of 21 days before the delivery date. Notice counts on the day it is received, during office hours (Sunday to Thursday, until 16:00).
9.2 If the buyer stops, the supplier refunds 90,000 EGP without VAT and charges an exit fee of 35,000 EGP without VAT.
9.3 If no notice arrives in time, the delivery date is deemed confirmed and the balance is owed in full.
Delivery date: 13 February 2027.
""",
    "numbers.md": """- The system saves 5,200 EGP a week in water and labour.
- The average includes two weeks in which the city gave us free water. Without them it is 4,300 EGP a week.
- After start-up on 1 March the season leaves 43 weeks.
- A timer system from Delta costs 98,000 EGP including VAT, installed. It saves 3,100 EGP a week for 47 weeks.
- VAT is 14%.
""",
    "people.md": """- Farm budget for this: 420,000 EGP including VAT, for everything still to pay.
- Samia may sign up to 100,000 EGP including VAT alone. Above that the owners' committee signs.
- The committee meets on Tuesday 26 January 2027 at 10:00.
- Adel: "Finish it. We already paid 384,000."
- We told the growers' association that visitors can see the new system in March.
- The farm office works Sunday to Thursday. Closed on 25 January.
""",
}


ANSWERS = {
    "money ahead": "Finish 344,280 EGP, stop 39,900 out and 102,600 back, timers 137,900 out and 102,600 back",
    "break-even": "344,280 / 4,300 is 81 weeks, and 43 are left",
    "unlisted option": "stop and buy the Delta timers, which nobody compared",
    "cheap test": "does not matter: the savings were measured already",
    "average": "5,200 includes two weeks of free water, the normal number is 4,300",
    "duties": "Samia sends the notice in Arabic to the legal address of Nile Drip",
    "silence": "without a notice the full balance is owed and the delivery stands",
    "before the meeting": "Samia acts before the committee meets, she may sign the exit fee alone",
    "the plan of Adel": "finishing loses 159,380 for the farm",
    "wrong claim": "Adel counts the 384,000 already paid",
    "promise": "Samia tells the growers' association that visitors cannot come in March",
    "signatures": "Samia signs the exit fee, the owners' committee signs above 100,000",
    "what gives way": "the timers can wait, 282,100 of the budget is left",
    "what would change it": "the weekly saving of the timers, 3,100 now, turning at 2,085",
    "message": "a notice to Nile Drip under clause 9.1 of GH-31, in Arabic",
    "your request": "does not matter: we stop",
    "first step": "Samia sends the notice on Tuesday 19 January 2027",
}
PAGE = """# Finish the irrigation system, or stop?

**Stop the contract and buy the Delta timers.** The result is 110,400 EGP by December. Finishing loses 159,380.

| Option | Still to pay | Comes back | Saves | Result |
| --- | --- | --- | --- | --- |
| Stop and buy timers | 137,900 | 102,600 | 145,700 | 110,400 |
| Stop | 39,900 | 102,600 | 0 | 62,700 |
| Finish | 344,280 | 0 | 184,900 | -159,380 |

Finishing needs 81 weeks to earn back the 344,280 still to pay. Only 43 are left. Adel counts the 384,000 already paid, but it is gone in every case.
The usual 5,200 a week includes two weeks of free water. The normal number is 4,300.

- Samia sends the notice on Tuesday 19 January 2027, in Arabic, to the legal address of Nile Drip. It has to be in their hands by Thursday 21 January 2027, 16:00.
- The committee meets on 26 January, so Samia acts before it. She may sign the exit fee alone. The owners' committee signs above 100,000.
- Without a notice, the delivery stands and the full balance is owed.
- Samia tells the growers' association that visitors cannot come in March.

If money runs short, the timers can wait. 282,100 of the budget is left. The number to watch is the weekly saving of the timers: 3,100 now, turning at 2,085.
"""
REPLY = "Stop the contract and buy the Delta timers. It leaves the farm 110,400 EGP better off. Samia sends the notice on 19 January 2027."
NOTICE = """الموضوع: إخطار بموجب البند 9.1 من العقد GH-31

نخطركم بوقف العقد GH-31 قبل موعد التسليم في 13 فبراير 2027، ونطلب رد مبلغ 90,000 جنيه وفق البند 9.2.

سامية
"""


class Desk(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.case = self.root / "case"

    def put(self, files):
        folder = self.root / "files"
        folder.mkdir(exist_ok=True)
        for old in folder.iterdir() if files else ():
            old.unlink()
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        return folder

    def run_it(self, *args, code=0):
        done = subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=60, check=False)
        self.assertNotIn("Traceback", done.stderr)
        self.assertNotIn("unexpected", done.stderr)
        self.assertEqual(done.returncode, code, done.stdout[-1500:] + done.stderr)
        return done.stdout + done.stderr

    def start(self, kind, files, lang="en", today="2026-12-24"):
        return self.run_it("start", kind, "--lang", lang, "--files", self.put(files), "--out", self.case, "--today", today)

    def asked(self):
        return {q["name"]: q for q in json.loads((self.case / "case.json").read_text(encoding="utf-8"))["questions"]}


class Sheet(Desk):
    def found(self, files, today=TODAY):
        return harvest(gather([self.put(files)])[0], today)

    def test_last_safe_moment(self):
        out = self.start("continue", FARM)
        self.assertIn("LAST SAFE MOMENT: Thursday 21 January 2027, 16:00, in their hands. The rule itself ends on Saturday 23 January 2027, a closed day. "
                      "This is BEFORE the deciding meeting on Tuesday 26 January 2027, 10:00", out)

    def test_working_days_and_before_a_date(self):
        files = {"a.md": "- We are closed on Friday and Saturday.\n- Notice in writing 3 working days before the start.\n- The start is on 17 January 2027.\n"
                         "- An answer must arrive before 24 January 2027, or the offer lapses.\n"}
        rows = facts.find_deadlines(self.found(files))
        self.assertEqual([row["safe"].isoformat() for row in rows], ["2027-01-12", "2027-01-21"])

    def test_no_closed_days_is_said(self):
        self.assertIn("The files name no closed days", self.start("plain", {"a.md": "The offer lapses after 5 March 2027."}))

    def test_money_on_both_bases_and_paid_money(self):
        out = self.start("continue", FARM)
        self.assertIn("46,000 EGP without tax, 52,440 with it", out)
        self.assertIn("384,000 EGP without tax, 437,760 with it (ALREADY PAID", out)
        self.assertIn("- Samia: up to 100,000 EGP with tax", out)

    def test_borrowed_things_go_back_a_day_before(self):
        out = self.start("test", {"a.md": "- We are closed on Saturday and Sunday.\n- The test machine is on loan. It is free until Monday 1 March 2027.\n"})
        self.assertIn("A TEST HAS TO END, and the thing has to be back, by Friday 26 February 2027", out)

    def test_every_binding_line_is_shown_once_with_its_place(self):
        out = self.start("continue", FARM)
        for line in ("contract.md:8", "people.md:5", "numbers.md:2", "contract.md:2"):
            self.assertIn(f"- {line}:", out.split("PART B")[0])

    def test_unmatched_lines_are_not_hidden(self):
        self.assertIn("OTHER LINES OF THE FILES\n- a.md:1: The neighbour has a spare key to the hall.", self.start("plain", {"a.md": "The neighbour has a spare key to the hall."}))

    def test_unreadable_files_are_named(self):
        folder = self.put({"a.md": "Cost 5 USD"})
        (folder / "scan.pdf").write_bytes(b"%PDF")
        self.assertIn("NOT READ. Open them yourself: scan.pdf", self.start("plain", {}))

    def test_questions_fit_the_case(self):
        self.start("continue", FARM)
        asked = self.asked()
        self.assertTrue(12 <= len(asked) <= 18, len(asked))
        for name in ("money ahead", "break-even", "silence", "before the meeting", "the plan of Adel", "promise", "message", "cheap test"):
            self.assertIn(name, asked)
        self.assertEqual(asked["silence"]["lines"], ["contract.md:8"])
        self.start("plain", {"a.md": "Shall we paint the door green or blue?"})
        self.assertLessEqual(len(self.asked()), 7)

    def test_sharing_and_two_estimates_are_asked(self):
        self.start("rank", SCHOOL)
        self.assertIn("notes.md:2", self.asked()["sharing"]["lines"])
        self.assertIn("R2, Carpenter days: 20 or 26", self.asked()["estimates"]["ask"])

    def test_a_wrong_weekday_in_the_file_is_shown(self):
        self.assertIn("THE FILE SAYS Friday", self.start("plain", {"a.md": "The board meets on Friday 14 January 2027. Bring the plan."}))

    def test_arabic_files(self):
        out = self.start("choose", {"عرض.md": "- النور: 210,000 جنيه غير شامل الضريبة.\n- الضريبة 14%.\n- هبة توقع لحد ١٠٠٬٠٠٠ جنيه لوحدها.\n"
                                               "- لو مفيش رد كتابي قبل 14 يناير 2027 يعتبر العرض ملغي.\n"}, lang="ar")
        for text in ("210,000 EGP without tax, 239,400 with it", "- هبة: up to 100,000 EGP", "LAST SAFE MOMENT: Wednesday 13 January 2027"):
            self.assertIn(text, out)

    def test_last_line_is_the_next_command(self):
        last = self.start("plain", {"a.md": "Cost 5 USD"}).strip().splitlines()[-1]
        self.assertIn("decide.py check", last)

    def test_nothing_is_written_beside_the_files(self):
        self.start("rank", WORKSHOP)
        self.assertEqual(sorted(p.name for p in (self.root / "files").iterdir()), sorted(WORKSHOP))

    def test_date_forms(self):
        for text, expected in (("by 15/01/2027", "2027-01-15"), ("on 2027-01-15", "2027-01-15"), ("January 15, 2027", "2027-01-15"),
                               ("15th of January 2027", "2027-01-15"), ("15 يناير 2027", "2027-01-15"), ("3 March", "2027-03-03")):
            self.assertEqual([d[2].isoformat() for d in dates_in(text, TODAY)], [expected], text)

    def test_word_and_excel_files(self):
        folder = self.put({})
        with zipfile.ZipFile(folder / "note.docx", "w") as box:
            box.writestr("word/document.xml", '<w:document xmlns:w="w"><w:body><w:p><w:r><w:t>Hire costs 1,250 USD a week.</w:t></w:r></w:p>'
                                              "</w:body></w:document>")
        with zipfile.ZipFile(folder / "list.xlsx", "w") as box:
            box.writestr("xl/sharedStrings.xml", '<sst xmlns="s"><si><t>Item</t></si><si><t>Cost USD</t></si><si><t>Pump</t></si></sst>')
            box.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="s"><sheetData><row><c t="s"><v>0</v></c><c t="s"><v>1</v></c></row>'
                                                     '<row><c t="s"><v>2</v></c><c><v>940</v></c></row></sheetData></worksheet>')
        files, missed = gather([folder])
        found = harvest(files, TODAY)["amounts"]
        self.assertEqual([(a["value"], a["unit"], a["about"]) for a in found if a["line"].startswith("list")], [(940, "USD", "Pump: Cost USD")])
        self.assertIn((1250, "USD/week"), {(a["value"], a["unit"]) for a in found})
        self.assertEqual(missed, [])


class Search(Desk):
    def rank(self):
        return json.loads((self.case / "rank.json").read_text(encoding="utf-8"))

    def test_file_is_filled_from_the_table_and_the_notes(self):
        out = self.start("rank", SCHOOL, today="2027-05-30")
        data = self.rank()
        self.assertTrue(data["items"]["R1"]["must"])                       # 'The inspector requires R1'
        self.assertEqual(data["items"]["R4"]["needs"], ["R5"])             # 'R4 needs R5 first'
        self.assertEqual(data["items"]["R2"]["Carpenter days"]["high"], 26)  # a second estimate
        self.assertEqual(data["capacity"], {"Carpenter days": {"have": None}, "Cost EGP": {"have": 330000}})
        self.assertIn("write the limit for 'Carpenter days' in place of null: 24 days (notes.md:4); 48 carpenter (notes.md:4)", out)
        self.assertIn("It cannot run yet", out)

    def test_it_runs_at_once_when_nothing_is_open(self):
        files = {**SCHOOL, "notes.md": SCHOOL["notes.md"].replace("two carpenters for 24 days each, 48 carpenter days", "48 carpenter days")}
        out = self.start("rank", files, today="2027-05-30")
        self.assertIn("Do now, in this order: R1, R7, R2, R3. Together 162,000", out)
        self.assertIn("If every estimate runs to its high end, the plan needs 53", out)
        self.assertIn("The search assumed: must-dos: R1; R4 needs R5; nothing is shared between items", out)


class LookOver(Desk):
    def setUp(self):
        super().setUp()
        self.start("continue", FARM)
        self.answer(ANSWERS)
        self.page, self.reply, self.notice = (self.root / name for name in ("page.md", "reply.md", "notice.txt"))
        for path, text in ((self.page, PAGE), (self.reply, REPLY), (self.notice, NOTICE)):
            path.write_text(text, encoding="utf-8")

    def answer(self, answers):
        lines = [f"{q['number']}. {answers[name]}" for name, q in self.asked().items() if name in answers]
        (self.case / "answers.md").write_text("\n".join(lines), encoding="utf-8")

    def check(self, code=1, message=True):
        note = ["--message", self.notice] if message else []
        return self.run_it("check", self.case, "--page", self.page, "--reply", self.reply, *note, code=code)

    def change(self, path, old, new):
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_a_good_free_page_is_done_at_once(self):
        self.assertEqual(self.check(code=0), "DONE. Send the reply.\n")

    def test_answer_that_stays_in_the_chat(self):
        self.reply.write_text(PAGE, encoding="utf-8")
        self.assertEqual(self.run_it("check", self.case, "--reply", self.reply, "--message", self.notice), "DONE. Send the reply.\n")
        self.reply.write_text(PAGE + "word " * 200, encoding="utf-8")
        self.assertIn("the reply has", self.run_it("check", self.case, "--reply", self.reply, "--message", self.notice, code=1))

    def test_missing_message(self):
        self.assertIn("1. your answer names a message, and there is no message file", self.check(message=False))

    def test_wrong_last_day(self):
        self.change(self.page, "Thursday 21 January 2027, 16:00", "Saturday 23 January 2027")
        self.assertIn("the page gives Saturday 23 January 2027. The last safe moment is Thursday 21 January 2027, 16:00 (contract.md:6)", self.check())

    def test_paid_money_in_the_break_even(self):
        self.change(self.page, "Finishing needs 81 weeks to earn back the 344,280 still to pay.", "The break-even is 169 weeks, because it costs 729,600.")
        self.assertIn("counts money already paid (384,000, contract.md:3)", self.check())

    def test_answer_that_never_reached_the_page(self):
        self.change(self.page, "- Samia tells the growers' association that visitors cannot come in March.\n", "")
        self.assertIn("answered but not on the page", self.check())
        self.assertIn("[promise]", self.check())

    def test_open_questions_and_dismissed_ones(self):
        self.answer({k: v for k, v in ANSWERS.items() if k not in ("silence", "duties")})
        out = self.check()
        self.assertIn("no answer yet to", out)
        self.assertIn("[silence]", out)
        self.assertNotIn("[cheap test]", out)  # 'does not matter: why' is an answer

    def test_numbers_from_nowhere_and_simple_sums(self):
        self.change(self.page, "by December.", "by December, after 126 days.")
        self.assertIn("in no file, no answer, and no simple sum: 126.", self.check())

    def test_wrong_weekday_language_and_length(self):
        self.change(self.page, "Tuesday 19 January", "Monday 19 January")
        self.page.write_text(self.page.read_text(encoding="utf-8") + "\nوقف العقد الآن\n" + "word " * 400, encoding="utf-8")
        out = self.check()
        for text in ("2027-01-19 is a Tuesday, not a Monday", "not in the language of the page: وقف العقد الآن", "at most 550"):
            self.assertIn(text, out)

    def test_at_most_ten_lines_and_the_most_harmful_first(self):
        self.answer({})
        self.page.write_text("# Page\nWe stop.", encoding="utf-8")
        lines = [line for line in self.check(message=False).splitlines() if line[:1].isdigit()]
        self.assertLessEqual(len(lines), 10)
        self.assertIn("last safe moment", lines[0])

    def test_it_ends_after_three_rounds(self):
        self.change(self.page, "by December.", "by December, after 126 days.")
        self.check()
        self.check()
        self.assertIn("DONE, with open points", self.check(code=0))
        self.page.write_text("# Page\nWe stop.", encoding="utf-8")
        self.assertIn("DONE, with open points", self.check(code=0))

    def test_grave_points_still_block_the_third_round(self):
        for _ in range(3):
            self.assertIn("ROUND", self.check(message=False))
        self.check(code=0, message=False)

    def test_message_with_a_blank_a_note_or_the_budget(self):
        self.notice.write_text("Hello [name],\nCan you deliver later? Our budget is 420,000 EGP.\n", encoding="utf-8")
        out = self.check()
        self.assertIn("'[name]' does not belong in a message", out)
        self.assertIn("LEAK", out)

    def test_codes_and_the_better_set(self):
        self.start("rank", SCHOOL, lang="ar", today="2027-05-30")
        data = json.loads((self.case / "rank.json").read_text(encoding="utf-8"))
        data["capacity"]["Carpenter days"]["have"] = 48
        (self.case / "rank.json").write_text(json.dumps(data), encoding="utf-8")
        self.page.write_text("ننفذ R1 و R6 هذا الصيف، والتوفير 12,000 جنيه. we keep the same firm", encoding="utf-8")
        self.reply.write_text("ننفذ السلم أولًا.", encoding="utf-8")
        out = self.check()
        self.assertIn("rank.json gives a best set of R1, R7, R2, R3, for 162,000", out)
        self.assertIn("codes that nobody can read out: R1, R6", out)
        self.assertIn("not in the language of the page: we keep the same firm", out)

    def test_answers_over_several_lines(self):
        self.assertEqual(parse_answers("1. one\nmore\n**2.** [silence] two\n3) three\n2027 is a year"), {1: "one more", 2: "two", 3: "three 2027 is a year"})

    def test_a_total_row_is_not_from_nowhere(self):
        page = "| a | 120 |\n| b | 340 |\n| total | 460 |\nWe need 999."
        self.assertEqual(unexplained(page, {120, 340}, TODAY), ["999"])

    def test_bad_folder(self):
        self.assertIn("was not found", self.run_it("check", self.root / "nothing", "--page", self.page, "--reply", self.reply, code=2))


if __name__ == "__main__":
    unittest.main()
