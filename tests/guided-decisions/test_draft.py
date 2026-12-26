"""Tests for check.py draft and check.py outcomes.

Run from the repository root: python3 -m unittest discover -s tests/guided-decisions
"""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "guided-decisions"
SCRIPT = SKILL / "scripts" / "check.py"
DATA = SKILL / "assets" / "examples" / "compare.json"


def draft(text, *flags):
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), "draft", "-", *flags], input=text, capture_output=True,
                          text=True, timeout=30, check=False)
    return done.returncode, done.stdout + done.stderr


class Messages(unittest.TestCase):
    def finds(self, text, *words, flags=()):
        code, out = draft(text, "--as", "message", *flags)
        self.assertEqual(code, 1, (text, out))
        for word in words:
            self.assertIn(word, out)

    def clean(self, text, *flags):
        code, out = draft(text, "--as", "message", *flags)
        self.assertEqual(code, 0, (text, out))

    def test_promises(self):
        for text in ("If you cap the price, we will sign on Monday.", "We accept your offer.", "Please proceed.",
                     "We would like to go ahead.", "We're happy to sign.", "We have decided to take it.",
                     "You are our preferred supplier.", "We’ll go with you.", "لو العرض ثابت هنمضي العقد.", "إحنا موافقين على العرض.",
                     "وسنوقع الأسبوع القادم."):
            with self.subTest(text=text):
                self.finds(text, "PROMISE")

    def test_questions_are_not_promises(self):
        for text in ("What would we pay if we order 100 units?", "What is the price if we sign for 24 months?",
                     "We have not decided yet.", "This is a request, and not an order.", "قبل ما نوافق، محتاجين نعرف مدة التسليم."):
            with self.subTest(text=text):
                self.clean(text)

    def test_leaks_by_word(self):
        for text in ("Our budget is tight.", "Another vendor is cheaper.", "We are in a hurry.", "ميزانيتنا محدودة.", "إحنا مستعجلين."):
            with self.subTest(text=text):
                self.finds(text, "LEAK")

    def test_leaks_from_the_file(self):
        flags = ("--to", "Vendor B", "--data", str(DATA))
        self.finds("Hello, could you match Keep current tool?", "is another option", flags=flags)
        self.finds("We can go up to 8,500 USD.", "8,500 is the approved limit", flags=flags)
        self.finds("نقدر ندفع ٨٬٥٠٠ دولار.", "8,500 is the approved limit", flags=flags)
        self.finds("We must be live in 45 days.", "45 is your max for ready_in", flags=flags)
        self.clean("Can you confirm 0.18 USD for each ticket, and 1,500 USD for the set-up, Vendor B?", *flags)

    def test_the_user_can_allow_a_word(self):
        self.finds("Our budget is 500 USD.", "budget")
        self.clean("Our budget is 500 USD.", "--allow", "budget")

    def test_the_message_templates_are_clean(self):
        english = re.search(r"```text\n(.*?)```", (SKILL / "references/messages.md").read_text(encoding="utf-8"), re.S).group(1)
        self.clean(english)
        arabic = (SKILL / "assets/arabic-wording.md").read_text(encoding="utf-8").split("promises nothing")[1].replace(">", "")
        self.clean(arabic)


class Replies(unittest.TestCase):
    def test_numbers_are_traced(self):
        code, out = draft("Vendor B costs 7,116 USD, 1,116 less. It turns at 3,117 tickets, 19.9% away, or about 7,100 USD.",
                          "--data", str(DATA))
        self.assertEqual(code, 0, out)
        code, out = draft("Vendor B saves 1,216 USD.", "--data", str(DATA))
        self.assertIn("NUMBER: 1,216 is not in the sums", out)

    def test_arabic_digits_are_traced(self):
        self.assertEqual(draft("التكلفة ٧٬١١٦ دولار.", "--data", str(DATA))[0], 0)
        self.assertIn("7,216", draft("التكلفة ٧٬٢١٦ دولار.", "--data", str(DATA))[1])

    def test_tool_talk(self):
        for text in ("I ran compare.py on it.", "The JSON shows it.", "The calculator says B.", "Saved in /tmp/x.json."):
            self.assertIn("TOOL TALK", draft(text)[1], text)

    def test_quick_shape_and_length(self):
        self.assertIn("SHAPE", draft("## Answer\nNo.", "--as", "quick")[1])
        self.assertIn("SHAPE", draft("No.\n- one\n- two", "--as", "quick")[1])
        self.assertIn("LONG: 130 words", draft("word " * 130, "--as", "quick")[1])
        self.assertEqual(draft("**No.** It costs 435 USD, 35 over the limit. Ask Omar.", "--as", "quick")[0], 0)

    def test_arabic_address(self):
        self.assertIn("ADDRESS", draft("لو عايزة توفري، اختاري العقد.")[1])
        self.assertIn("ADDRESS", draft("لو محتاج السرعة، الأول أنسب.")[1])
        self.assertEqual(draft("لو عايزة توفري، اختاري العقد.", "--address", "f")[0], 0)
        self.assertEqual(draft("الرقم ده محتاج تأكيد، والأنسب العقد السنوي.")[0], 0)

    def test_bad_input(self):
        self.assertEqual(draft("   ")[0], 2)
        with tempfile.TemporaryDirectory() as folder:
            broken = Path(folder) / "x.json"
            broken.write_text("{", encoding="utf-8")
            code, out = draft("hello", "--data", str(broken))
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", out)
        self.assertEqual(draft("hello", "--data", "/no/such/file")[0], 2)
        self.assertEqual(draft("hello", "--data", "-")[0], 2)


class Outcomes(unittest.TestCase):
    def run_on(self, records, *flags):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in records.items():
                (Path(folder) / name).write_text(text, encoding="utf-8")
            done = subprocess.run([sys.executable, "-I", str(SCRIPT), "outcomes", folder, "--today", "2027-01-10", *flags],
                                  capture_output=True, text=True, check=False)
        return done.returncode, done.stdout + done.stderr

    def test_gap_and_confidence(self):
        code, out = self.run_on({"a.md": "- Outcome: 2027-01-02 | 7,116 USD | 7,900 USD | partly | medium\n",
                                 "b.md": "## Result\n- Outcome: 2027-01-03 | 40 days | 40 days | held | medium\n"})
        self.assertEqual(code, 0, out)
        self.assertIn("(+11%)", out)
        self.assertIn("medium confidence: 1 of 2 held. Too few to judge", out)

    def test_different_units_get_no_percent(self):
        out = json.loads(self.run_on({"a.md": "Outcome: 2027-01-02 | 5 days | 2 weeks | broke | high"}, "--json")[1])
        self.assertIsNone(out["outcomes"][0]["off_by_percent"])

    def test_late_and_broken_records(self):
        code, out = self.run_on({"late.md": "- Review by: 2026-12-01\n", "later.md": "- Review by: 2027-12-01\n",
                                 "bad.md": "- Outcome: soon | good | good | won | sure\n",
                                 "fenced.md": "```\n- Outcome: 2027-01-02 | a | b | held | high\n```\n"})
        self.assertEqual(code, 1)
        self.assertIn("no outcome written: late.md", out)
        self.assertIn("FIX bad.md:1", out)
        self.assertIn("0 outcome(s)", out)


if __name__ == "__main__":
    unittest.main()
