"""Hint, nudge, checklist and what's new: helpful, reachable, and never pushy."""
import unittest

from browser import BrowserCase

BEACON, CARD, DONE = ".gt-beacon", ".gt-card", "[data-gt-action=next]"


class Extras(BrowserCase):
    path = "tests/guided-tour/extras.html"

    def ready(self, **options):
        page = self.open(**options)
        page.wait_for_function("isReady")
        return page

    def shown(self, selector):
        return self.page.locator(selector).count() > 0 and self.page.locator(selector).first.is_visible()

    # Hint

    def test_a_beacon_opens_the_hint_and_got_it_ends_it_for_good(self):
        page = self.ready()
        self.assertTrue(page.evaluate("(window.h = hint()).offer()"))
        self.assertEqual(page.get_attribute(BEACON, "aria-label"), "Tip: Take it with you")
        box = page.locator(BEACON).bounding_box()
        self.assertGreaterEqual(min(box["width"], box["height"]), 44)
        page.click(BEACON)
        page.wait_for_selector(CARD)
        self.assertFalse(self.shown(BEACON))
        self.assertEqual(page.inner_text(DONE), "Got it")
        self.assertFalse(self.shown(".gt-progress"))
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.gt-shade')).backgroundColor"), "rgba(0, 0, 0, 0)")  # a ring, and no dim
        page.click(DONE)
        self.assertEqual(page.evaluate("document.activeElement.id"), "help")
        page.evaluate("h.hide()")
        self.assertFalse(page.evaluate("hint().offer()"))
        self.assertEqual(page.evaluate("log"), ["offer:export", "open:export", "done:export"])

    def test_help_can_always_open_it_again(self):
        page = self.ready()
        page.evaluate("quiet.end('export'); hint().show()")
        self.assertTrue(self.shown(CARD))
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        self.assertFalse(self.shown(CARD))

    def test_using_the_control_ends_the_beacon(self):
        page = self.ready()
        page.evaluate("hint().offer()")
        page.click("#export", position={"x": 10, "y": 10})
        self.assertFalse(self.shown(BEACON))
        self.assertFalse(page.evaluate("hint().offer()"))

    def test_quiet_rules(self):
        page = self.ready()
        self.assertTrue(page.evaluate("(window.a = hint()).offer()"))
        self.assertFalse(page.evaluate("hint({ id: 'other', target: '#send' }).offer()"), "one at a time")
        page.evaluate("a.hide()")
        self.assertFalse(page.evaluate("hint({ id: 'other', target: '#send' }).offer()"), "one new thing a day")
        self.assertTrue(page.evaluate("clock += 864e5; (window.b = hint({ id: 'other', target: '#send' })).offer()"))
        page.evaluate("b.hide()")
        shows = page.evaluate("(() => { let n = 0; for (let i = 0; i < 9; i += 1) { clock += 864e5; const h = hint(); if (h.offer()) n += 1; h.hide(); } return n; })()")
        self.assertEqual(shows, 2, "three times in all")

    def test_silent_during_a_tour_a_dialog_and_typing(self):
        page = self.ready()
        page.evaluate("window.t = createTour({ id: 't', steps: [{ id: 'x', target: '#send', title: 'x', body: 'x' }] }); t.start()")
        self.assertFalse(page.evaluate("hint().offer()"))
        page.evaluate("t.exit()")
        page.focus("#code")
        self.assertFalse(page.evaluate("hint().offer()"))
        page.evaluate("document.activeElement.blur()")
        self.assertTrue(page.evaluate("hint().offer()"))

    def test_the_beacon_mirrors_and_follows(self):
        page = self.ready()
        page.evaluate("hint().offer()")
        page.wait_for_timeout(100)
        middle = lambda: (lambda b: b["x"] + 22)(page.locator(BEACON).bounding_box())
        edges = lambda: (lambda b: (b["x"], b["x"] + b["width"]))(page.locator("#export").bounding_box())
        self.assertAlmostEqual(middle(), edges()[1], delta=1)
        page.evaluate("document.documentElement.dir = 'rtl'; document.body.className = 'x'")
        page.wait_for_timeout(300)
        self.assertAlmostEqual(middle(), edges()[0], delta=1)

    def test_a_missing_target_offers_nothing(self):
        self.assertFalse(self.ready().evaluate("hint({ target: '#gone' }).offer()"))

    def test_storage_that_is_refused_does_not_break_the_page(self):
        page = self.ready()
        page.evaluate("Object.defineProperty(window, 'localStorage', { get() { throw new Error('refused'); } })")
        self.assertTrue(page.evaluate("Guided.createHint({ id: 'z', target: '#send', title: 'a', body: 'b' }).offer()"))

    # Nudge

    def test_two_rejected_tries_offer_the_dot_and_take_no_focus(self):
        page = self.ready()
        page.evaluate("Guided.createNudge({ scope: '#form', hint: hint({ id: 'code', target: '#code' }), idle: 0 })")
        page.fill("#code", "x")
        page.click("#send")
        page.wait_for_timeout(100)
        self.assertFalse(self.shown(BEACON))
        page.click("#send")
        page.wait_for_timeout(100)
        self.assertTrue(self.shown(BEACON))
        self.assertFalse(self.shown(CARD))
        self.assertEqual(page.evaluate("document.activeElement.id"), "code")

    def test_a_long_pause_offers_the_dot_but_work_resets_the_clock(self):
        page = self.ready()
        page.evaluate("Guided.createNudge({ scope: '#form', hint: hint({ id: 'code', target: '#code' }), idle: 500 })")
        page.focus("#code")
        for _ in range(4):
            page.wait_for_timeout(250)
            page.keyboard.type("A")
        self.assertFalse(self.shown(BEACON))
        page.wait_for_timeout(700)
        self.assertTrue(self.shown(BEACON))

    # Checklist

    def test_a_press_ticks_nothing_until_the_app_state_says_so(self):
        page = self.ready()
        page.evaluate("(window.l = list()).show()")
        self.assertEqual(page.inner_text(".gt-list-count"), "0 of 3 done")
        page.click("[data-gt-item=tool]")
        page.wait_for_timeout(400)
        self.assertEqual(page.evaluate("opened"), "tool")
        self.assertEqual(page.inner_text(".gt-list-count"), "0 of 3 done")
        page.evaluate("finish('tool'); l.refresh()")
        self.assertEqual(page.inner_text(".gt-list-count"), "1 of 3 done")
        self.assertIn("Add a first tool. Done. 1 of 3 done", page.text_content(".gt-list-live"))
        self.assertEqual(page.get_attribute("[data-gt-item=tool]", "data-done"), "true")

    def test_it_ticks_by_itself_after_work_in_the_app(self):
        page = self.ready()
        page.evaluate("list().show(); document.querySelector('#export').onclick = () => finish('invite')")
        page.click("#export")
        page.wait_for_timeout(400)
        self.assertEqual(page.inner_text(".gt-list-count"), "1 of 3 done")

    def test_hide_is_remembered_and_help_brings_it_back(self):
        page = self.ready()
        page.evaluate("(window.l = list()).show()")
        page.click(".gt-list-hide")
        self.assertFalse(page.evaluate("l.show({ isAsked: false })"))
        self.assertTrue(page.evaluate("l.show()"))

    def test_a_finished_list_says_so_and_does_not_return(self):
        page = self.ready()
        page.evaluate("(window.l = list()).show(); ['name', 'tool', 'invite'].forEach(finish); l.refresh()")
        self.assertIn("All set", page.inner_text(".gt-list-end"))
        self.assertIn("complete:setup", page.evaluate("log"))
        page.evaluate("l.hide()")
        self.assertFalse(page.evaluate("l.show({ isAsked: false })"))

    def test_focus_stays_in_the_list_when_an_item_is_done(self):
        page = self.ready()
        page.evaluate("(window.l = list()).show()")
        page.focus("[data-gt-item=name] button")
        page.evaluate("finish('name'); l.refresh()")
        self.assertEqual(page.evaluate("document.activeElement.closest('.gt-item').dataset.gtItem"), "tool")

    # What's new

    def test_news_waits_behind_a_dot_and_is_read_once(self):
        page = self.ready()
        page.evaluate("window.n = news(); document.querySelector('#news').onclick = () => n.open(); null")
        self.assertFalse(self.shown(CARD))
        self.assertIn("2 new", page.text_content("#news"))
        page.click("#news")
        page.wait_for_selector(".gt-news li")
        self.assertEqual(page.locator(".gt-news li").count(), 2)
        self.assertEqual(page.locator("#news .gt-badge").count(), 0)
        page.click("text=Show me")
        self.assertTrue(page.evaluate("shown"))
        self.assertEqual(page.evaluate("news().count"), 0)

    def test_someone_who_just_joined_sees_no_old_news(self):
        self.assertEqual(self.ready().evaluate("news({ since: '2026-11-20' }).count"), 1)


if __name__ == "__main__":
    unittest.main()
