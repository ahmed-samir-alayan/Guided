"""Behavior tests for scripts/finish.py."""

import subprocess
import unittest

from helpers import TempRepo, run

ARABIC_PAGE = ('<!doctype html>\n<html lang="ar" dir="rtl">\n<h1>طلبات الصيانة</h1>\n<button>إضافة طلب</button>\n'
               '<p>لا توجد طلبات</p>\n<table class="grid"><tr><th>الحالة</th></tr></table>\n</html>\n')


class FinishCase(TempRepo):
    def begin(self, files):
        self.write(files)
        self.copy = self.root.parent / "before"
        done = run("finish.py", "start", self.root, "--save", self.copy)
        self.assertEqual(done.returncode, 0, done.stderr)

    def check(self, *args):
        done = run("finish.py", "check", self.root, "--since", self.copy, *args)
        self.assertEqual(done.stderr, "")
        self.assertIn(done.returncode, (0, 1))
        return done

    def assertFails(self, *texts):
        done = self.check()
        fails = "\n".join(line for line in done.stdout.splitlines() if line.startswith("FAIL"))
        self.assertEqual(done.returncode, 1, done.stdout)
        for text in texts:
            self.assertIn(text, fails)
        return done.stdout

    def assertLooks(self, *texts):
        done = self.check()
        looks = "\n".join(line for line in done.stdout.splitlines() if line.startswith("LOOK"))
        for text in texts:
            self.assertIn(text, looks)
        return done

    def assertQuiet(self):
        done = self.check()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("0 to fix, 0 to look at", done.stdout)


class Leftovers(FinishCase):
    def test_no_change_is_quiet(self):
        self.begin({"a.js": "1\n"})
        self.assertQuiet()
        self.assertEqual(self.check("--read-only").returncode, 0)

    def test_files_left_by_the_work(self):
        self.begin({"a.js": "1\n"})
        self.write({"server.pid": "1", "run.log": "x", "src/__pycache__/a.pyc": b"\0", "shot.png": b"x", "test-results/x.json": "{}"})
        self.assertFails("server.pid", "run.log", "__pycache__", "shot.png", "test-results")

    def test_read_only_lists_every_difference(self):
        self.begin({"a.js": "1\n", "b.js": "2\n"})
        self.write({"a.js": "3\n", "notes.md": "x"})
        (self.root / "b.js").unlink()
        done = self.check("--read-only")
        self.assertEqual(done.returncode, 1)
        for text in ("added notes.md", "edited a.js", "removed b.js", "3 differences"):
            self.assertIn(text, done.stdout)

    def test_saved_data_and_removed_files(self):
        self.begin({"data/claims.json": "[]", "src/old.js": "1\n"})
        self.write({"data/claims.json": "[1]"})
        (self.root / "src/old.js").unlink()
        self.assertLooks("saved data changed: data/claims.json", "files removed: src/old.js")

    def test_code_that_must_not_stay(self):
        self.begin({"src/a.js": "x()\n", "test/a.test.js": "it('a', () => { expect(1).toBe(1) })\n"})
        self.write({"src/a.js": "x()\ndebugger\nconsole.log(1)\n// TODO finish\n", "test/a.test.js": "it.only('a', () => { expect(1).toBe(1) })\n"})
        out = self.assertFails("debugger", "it.only")
        self.assertIn("debug output at src/a.js:3", out)
        self.assertIn("unfinished note at src/a.js:4", out)

    def test_a_key_is_reported_without_its_value(self):
        self.begin({"src/a.js": "x()\n"})
        self.write({"src/a.js": "x()\nconst k = 'ghp_abcdefghijklmnopqrstuv'\n"})
        self.assertNotIn("abcdefghij", self.assertFails("a key or token is written at src/a.js:2"))


class Languages(FinishCase):
    def test_key_missing_in_one_language_file(self):
        self.begin({"locales/en.json": '{"claim": {"save": "Save"}}', "locales/ar.json": '{"claim": {"save": "حفظ"}}'})
        self.write({"locales/en.json": '{"claim": {"save": "Save", "cancel": "Cancel"}}'})
        self.assertFails("text added without its ar version in locales/ar.json: claim.cancel")

    def test_both_languages_added_is_quiet(self):
        self.begin({"locales/en.json": '{"save": "Save"}', "locales/ar.json": '{"save": "حفظ"}'})
        self.write({"locales/en.json": '{"save": "Save", "cancel": "Cancel"}', "locales/ar.json": '{"save": "حفظ", "cancel": "إلغاء"}'})
        self.assertQuiet()

    def test_languages_inside_one_script_file(self):
        self.begin({"i18n.js": "export const TEXT = {\n  en: { save: 'Save', // main\n    list: { empty: 'None' } },\n  ar: { save: 'حفظ', list: { empty: 'لا شيء' } },\n}\n"})
        self.write({"i18n.js": "export const TEXT = {\n  en: { save: 'Save', // main\n    list: { empty: 'None', cancelled: 'Cancelled' } },\n  ar: { save: 'حفظ', list: { empty: 'لا شيء' } },\n}\n"})
        self.assertFails("without its ar version in i18n.js: list.cancelled")

    def test_yaml_files_with_the_language_on_top(self):
        self.begin({"config/locales/en.yml": "en:\n  claim:\n    save: Save\n", "config/locales/ar.yml": "ar:\n  claim:\n    save: حفظ\n"})
        self.write({"config/locales/en.yml": "en:\n  claim:\n    save: Save\n    cancel: Cancel\n"})
        self.assertFails("claim.cancel")

    def test_older_gaps_are_not_blamed_on_this_change(self):
        self.begin({"locales/en.json": '{"a": "A", "b": "B"}', "locales/ar.json": '{"a": "ا"}', "x.js": "1\n"})
        self.write({"x.js": "2\n"})
        done = self.assertLooks("1 older translation gaps")
        self.assertEqual(done.returncode, 0)

    def test_placeholders_untranslated_values_and_unknown_keys(self):
        self.begin({"locales/en.json": '{"claim": {"n": "{count} items"}}', "locales/ar.json": '{"claim": {"n": "{count} عنصر"}}', "src/a.js": "x()\n"})
        self.write({"locales/en.json": '{"claim": {"n": "{count} items", "by": "By {name}", "x": "Close"}}',
                    "locales/ar.json": '{"claim": {"n": "{count} عنصر", "by": "بواسطة {user}", "x": "Close"}}', "src/a.js": "x()\nshow(t('claim.nothing'))\n"})
        out = self.assertFails("placeholders differ for claim.by", "text key used but not defined: claim.nothing at src/a.js:2")
        self.assertIn("ar text is still in Latin letters: claim.x", out)

    def test_arabic_plural_forms(self):
        self.begin({"locales/en.json": '{"a": "A"}', "locales/ar.json": '{"a": "ا"}'})
        self.write({"locales/en.json": '{"a": "A", "n_one": "{{count}} day", "n_other": "{{count}} days"}',
                    "locales/ar.json": '{"a": "ا", "n_one": "يوم", "n_other": "{{count}} يوم"}'})
        self.assertLooks("Arabic plural forms missing for n: zero, two, few, many")

    def test_english_text_on_an_arabic_page(self):
        self.begin({"index.html": ARABIC_PAGE, "app.js": "const T = { a: 'مفتوح', b: 'منتهي' }\nsay('جاري التحميل')\n"})
        self.write({"index.html": ARABIC_PAGE.replace("</table>", "</table>\n<button>Cancel request</button>"),
                    "app.js": "const T = { a: 'مفتوح', b: 'منتهي' }\nsay('جاري التحميل')\nsay('This request was cancelled')\nel.className = 'Cancel button'\n"})
        out = self.assertFails('"Cancel request" at index.html:7', '"This request was cancelled" at app.js:3')
        self.assertNotIn("Cancel button", out)

    def test_older_latin_text_on_a_changed_line_is_not_blamed(self):
        page = ARABIC_PAGE.replace("<p>لا توجد طلبات</p>", "<p>لا توجد طلبات</p><b>Guided Desk</b>")
        self.begin({"index.html": page})
        self.write({"index.html": page.replace("<b>Guided Desk</b>", "<b>Guided Desk</b><i>جديد</i>")})
        self.assertQuiet()

    def test_an_english_page_may_stay_english(self):
        self.begin({"index.html": "<html lang=en><h1>Claims</h1><button>Add</button></html>\n"})
        self.write({"index.html": "<html lang=en><h1>Claims</h1><button>Add</button>\n<button>Cancel claim</button></html>\n"})
        self.assertQuiet()


class Quality(FinishCase):
    def test_shared_style_changed_for_one_page(self):
        self.begin({"app.css": ".card { padding: 8px }\n.own { color: red }\n", "a.html": '<div class="card">x</div>', "b.html": '<div class="card own">y</div>'})
        self.write({"app.css": ".card { padding: 20px }\n.own { color: red }\ntable { width: 100% }\n.new { color: blue }\n"})
        done = self.assertLooks("shared style changed: .card in app.css is also used by a.html, b.html", "new style for every table")
        self.assertNotIn(".new", done.stdout)

    def test_weaker_tests(self):
        self.begin({"test/a.test.js": "test('a', () => {\n  expect(1).toBe(1)\n  expect(2).toBe(2)\n})\n", "test/b.test.js": "x\n"})
        self.write({"test/a.test.js": "test.skip('a', () => {\n  expect(1).toBe(1)\n})\n"})
        (self.root / "test/b.test.js").unlink()
        self.assertLooks("1 fewer checks", "a test is skipped at test/a.test.js:1", "test file removed: test/b.test.js")

    def test_assumption_under_confirmed_rules(self):
        page = "# Product\n\n## Confirmed rules\n- Managers review.\n\n## Open questions\n- None.\n"
        self.begin({"docs/product.md": page})
        self.write({"docs/product.md": page.replace("- Managers review.\n", "- Managers review.\n- Staff may cancel within 24 hours.\n").replace("- None.\n", "- Who approves during leave?\n")})
        done = self.assertLooks('written as settled under "Confirmed rules"', "24 hours")
        self.assertNotIn("during leave", done.stdout)

    def test_a_plain_note_is_not_questioned(self):
        self.begin({"docs/product.md": "# Product\n\n## How to run\n- npm start.\n"})
        self.write({"docs/product.md": "# Product\n\n## How to run\n- npm start.\n- Open the page on port 3000.\n"})
        self.assertQuiet()

    def test_additions_are_listed(self):
        self.begin({"package.json": '{"dependencies": {"a": "1"}}', "server.js": "app.get('/api/claims', h)\n"})
        self.write({"package.json": '{"dependencies": {"a": "1", "left-pad": "1"}}', "src/extra.js": "app.post('/api/tags', h)\nconst f = process.env.NEW_FLAG\n"})
        done = self.assertLooks("new dependency in package.json: left-pad")
        for text in ("ADDED files: src/extra.js", "POST /api/tags", "settings: NEW_FLAG"):
            self.assertIn(text, done.stdout)

    def test_removed_route_and_reformatting(self):
        body = "".join(f'  call("{i}", {{ a: {i} }});\n' for i in range(60))
        self.begin({"server.js": "app.get('/api/claims', h)\napp.get('/api/old', h)\n", "src/big.js": body})
        self.write({"server.js": "app.get('/api/claims', h)\n", "src/big.js": body.replace('"', "'").replace(";", "")})
        self.assertLooks("no longer found in server.js: GET /api/old", "src/big.js was mostly reformatted")


class Starting(FinishCase):
    def test_git_is_used_without_a_copy(self):
        self.write({"a.js": "1\n", "sub/b.js": "1\n", ".gitignore": "*.log\n"})
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)
        self.write({"a.js": "1\ndebugger\n", "x.log": "ignored", "sub/y.pid": "1"})
        done = run("finish.py", "check", self.root)
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("compared with the last commit", done.stdout)
        self.assertIn("a.js:2", done.stdout)
        self.assertNotIn("x.log", done.stdout)
        inner = run("finish.py", "check", self.root / "sub")
        self.assertIn("y.pid", inner.stdout)
        self.assertNotIn("a.js", inner.stdout)

    def test_start_never_writes_in_the_project_and_skips_env_files(self):
        self.begin({"a.js": "1\n", ".env": "KEY=abc\n"})
        self.assertFalse((self.copy / "files" / ".env").exists())
        self.assertEqual(sorted(self.snapshot()), [".env", "a.js"])
        self.write({".env": "KEY=other\n"})
        done = self.check("--read-only")
        self.assertIn("edited .env", done.stdout)
        self.assertNotIn("KEY", done.stdout)

    def test_bad_input_exits_2(self):
        self.begin({"a.js": "1\n"})
        for args, says in ((["start", self.root], "needs --save"), (["start", self.root, "--save", self.root / "in"], "outside the project"),
                           (["start", self.root, "--save", self.copy], "is not empty"), (["check", self.root], "no starting point"),
                           (["check", self.root, "--since", self.root.parent / "no"], "no copy made by start"), (["check", self.root / "no"], "not a folder")):
            done = run("finish.py", *args)
            self.assertEqual(done.returncode, 2, args)
            self.assertIn(says, done.stderr)
        self.assertIn("--since", run("finish.py", "--help").stdout)

    def test_broken_files_do_not_stop_it(self):
        self.begin({"locales/en.json": "{", "locales/ar.json": '{"a": ', "a.css": "}}}{{{", "package.json": "{"})
        self.write({"locales/en.json": '{"a": "A"', "a.css": "{{{{" * 500, "package.json": "[]", "b.js": "{" * 5000})
        self.check()


if __name__ == "__main__":
    unittest.main()
