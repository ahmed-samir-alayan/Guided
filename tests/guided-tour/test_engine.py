"""Behavior of the bundled engine in a real browser."""
import unittest

from browser import BrowserCase

CARD, NEXT, BACK, EXIT, SKIP, RETRY = ".gt-card", *(f"[data-gt-action={n}]" for n in ("next", "back", "exit", "skip", "retry"))
RECT = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom }; }"


class Engine(BrowserCase):
    def tour(self, steps, options="{}", size=None, **page_options):
        page = self.open(size=size, **page_options)
        page.wait_for_function("window.isReady")
        page.evaluate(f"make({steps}, {options})")
        page.focus("#help")
        return page

    def start(self, steps, options="{}", **kwargs):
        page = self.tour(steps, options, **kwargs)
        page.evaluate("tour.start()")
        self.settle()
        return page

    def settle(self, ms=120):
        self.page.wait_for_timeout(ms)

    def step(self):
        return self.page.evaluate("tour.state.isActive ? tour.state.step + ':' + tour.state.status : 'closed'")

    def focused(self):
        return self.page.evaluate("document.activeElement.id || document.activeElement.dataset.gtAction || document.activeElement.className || 'body'")

    def rect(self, selector):
        return self.page.evaluate(RECT, selector)

    def overlap(self, a, b):
        a, b = self.rect(a), self.rect(b)
        return max(0, min(a["r"], b["r"]) - max(a["l"], b["l"])) * max(0, min(a["b"], b["b"]) - max(a["t"], b["t"]))

    # Opening, moving, closing

    def test_adds_nothing_until_started(self):
        page = self.tour("[{ id: 'a', target: '#one' }]")
        self.assertEqual(page.locator("[class^=gt-]").count(), 0)

    def test_moves_forward_back_and_finishes_with_focus_on_launcher(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#mixed' }]")
        self.assertTrue(page.locator(BACK).is_hidden())
        page.click(NEXT)
        self.assertEqual(self.step(), "b:active")
        self.assertEqual(page.inner_text(NEXT), "Done")
        page.click(BACK)
        self.assertEqual(self.step(), "a:active")
        page.click(NEXT)
        page.click(NEXT)
        self.assertEqual(self.step(), "closed")
        self.assertEqual(self.focused(), "help")
        self.assertEqual(page.evaluate("log.at(-1)"), "complete:b")

    def test_double_click_on_next_moves_one_step(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#mixed' }, { id: 'c', target: '#middle' }]")
        page.dblclick(NEXT)
        self.assertEqual(self.step(), "b:active")

    def test_second_start_keeps_one_card(self):
        page = self.start("[{ id: 'a', target: '#one' }]")
        page.evaluate("tour.start()")
        self.assertEqual(page.locator(CARD).count(), 1)

    def test_another_tour_replaces_the_open_one(self):
        page = self.start("[{ id: 'a', target: '#one' }]")
        page.evaluate("make([{ id: 'z', target: '#mixed' }], { id: 'other' }).start()")
        self.assertEqual(page.locator(CARD).count(), 1)
        self.assertEqual(self.step(), "z:active")

    def test_exit_is_complete_and_repeatable(self):
        page = self.start("[{ id: 'a', target: '#name', watch() {} }]")
        self.assertIn("gt-test-body", page.get_attribute("#name", "aria-describedby"))
        page.evaluate("for (let i = 0; i < 20; i += 1) { tour.exit(); tour.exit(); tour.start(); } tour.exit();")
        self.assertEqual(page.locator(".gt-layer:not([inert])").count(), 0)  # gone at once for people, a picture fades
        self.settle(200)
        self.assertEqual(page.locator("[class^=gt-]").count(), 0)
        self.assertEqual(page.get_attribute("#name", "aria-describedby"), "hint")

    def test_stops_working_after_exit(self):
        page = self.tour("[{ id: 'a', target: () => { window.reads = (window.reads || 0) + 1; return document.querySelector('#one'); } }]")
        page.evaluate("tour.start(); tour.exit(); window.reads = 0; document.body.className = 'x'; window.scrollTo(0, 50)")
        self.settle(300)
        self.assertEqual(page.evaluate("reads"), 0)

    def test_goes_idle_when_nothing_changes(self):
        page = self.start("[{ id: 'a', target: () => { window.reads = (window.reads || 0) + 1; return document.querySelector('#one'); } }]")
        self.settle(900)
        page.evaluate("window.reads = 0")
        self.settle(500)
        self.assertEqual(page.evaluate("reads"), 0)

    def test_closes_when_the_context_ends(self):
        page = self.start("[{ id: 'a', target: '#one' }]", "{ activeWhile: () => !window.left }")
        page.evaluate("window.left = true; document.body.className = 'other-route'")
        self.settle()
        self.assertEqual(self.step(), "closed")

    def test_an_event_handler_may_close_the_tour(self):
        for event in ("start", "step", "practice", "skip", "missing", "unavailable"):
            with self.subTest(event=event):
                page = self.tour("[]")
                page.evaluate("""(event) => {
                    make([
                      { id: 'a', target: '#one', watch: (c) => { window.c = c; } },
                      { id: 'b', target: '#never', timeout: 80, optional: event === 'unavailable' },
                      { id: 'c', target: '#mixed' },
                    ], { onEvent: (e) => { if (e.type === event) tour.exit(); } }).start();
                    if (tour.state.isActive) (event === 'practice' || event === 'missing' ? c.done : tour.skip)();
                }""", event)
                self.settle(250)
                self.assertEqual(self.step(), "closed")
                self.assertEqual(self.errors, [])

    # Practice and late results

    def test_the_real_control_gets_the_click(self):
        page = self.start("[{ id: 'a', target: '#one', watch: ({ done, signal }) => document.querySelector('#one').addEventListener('click', done, { signal }) }, { id: 'b', target: '#mixed' }]")
        self.assertTrue(page.locator(NEXT).is_hidden())
        page.click("#one")
        self.assertEqual(self.step(), "b:active")

    def test_result_counts_once(self):
        page = self.start("[{ id: 'a', target: '#save', watch: (c) => { window.c = c; } }, { id: 'b', target: '#one', watch() {} }, { id: 'c', target: '#mixed' }]")
        page.evaluate("c.done(); c.done()")
        self.assertEqual(self.step(), "b:active")

    def test_failure_keeps_the_step_and_a_retry_advances(self):
        page = self.start("[{ id: 'a', target: '#form', watch: watchSave }, { id: 'b', target: '#one' }]")
        page.fill("#name", "Draft")
        page.evaluate("fire('start', 1)")
        self.assertEqual(page.inner_text(".gt-status"), "Working…")
        page.evaluate("fire('bad', 1)")
        self.assertEqual(self.step(), "a:active")
        self.assertIn("did not work", page.inner_text(".gt-status"))
        self.assertEqual(page.input_value("#name"), "Draft")
        page.evaluate("fire('start', 2); fire('ok', 2)")
        self.assertEqual(self.step(), "b:active")

    def test_result_from_before_reopening_is_ignored(self):
        page = self.start("[{ id: 'a', target: '#form', watch: watchSave }, { id: 'b', target: '#one' }]")
        page.evaluate("fire('start', 1); tour.exit(); tour.start(); fire('ok', 1)")
        self.assertEqual(self.step(), "a:active")
        self.assertEqual(page.inner_text(".gt-status"), "")

    def test_a_save_event_without_an_id_is_an_error_and_never_counts(self):
        page = self.start("[{ id: 'a', target: '#form', watch: watchSave }, { id: 'b', target: '#one' }]")
        page.evaluate("fire('start'); fire('ok')")
        self.settle()
        self.assertEqual(self.step(), "a:active")
        self.assertEqual(len(self.errors), 1)
        self.assertIn('"start" event needs its own id', self.errors.pop())

    def test_result_after_exit_does_not_reopen(self):
        page = self.start("[{ id: 'a', target: '#form', watch: (c) => { window.c = c; } }, { id: 'b', target: '#one' }]")
        page.evaluate("tour.exit(); c.done(); c.fail('x'); c.busy()")
        self.settle()
        self.assertEqual(page.locator("[class^=gt-]").count(), 0)

    def test_skip_moves_on_without_claiming_practice(self):
        page = self.start("[{ id: 'a', target: '#save', watch() {} }, { id: 'b', target: '#one' }]")
        page.click(SKIP)
        self.assertEqual(self.step(), "b:active")
        self.assertNotIn("practice:a", page.evaluate("log"))

    def test_finished_practice_is_not_asked_twice(self):
        page = self.start("[{ id: 'a', target: '#save', watch: (c) => { window.c = c; } }, { id: 'b', target: '#one' }]")
        page.evaluate("c.done()")
        page.click(BACK)
        self.assertTrue(page.locator(NEXT).is_visible())
        self.assertTrue(page.locator(SKIP).is_hidden())

    def test_last_practice_confirms_even_when_the_form_closes(self):
        page = self.start("[{ id: 'a', target: '#form', watch: (c) => { window.c = c; }, success: 'Saved', timeout: 150 }]")
        page.focus("#save")
        page.evaluate("document.querySelector('#form').hidden = true; document.querySelector('#form').style.display = 'none'; c.done()")
        self.settle(400)
        self.assertEqual(self.step(), "a:active")
        self.assertEqual(page.inner_text(".gt-body"), "Saved")
        self.assertEqual(page.inner_text(NEXT), "Done")
        self.assertEqual(self.focused(), "gt-card")

    # The learner acts before the tour expects it

    FORM = """[
      { id: 'open', target: '#one', doneWhen: () => !document.querySelector('#panel').hidden },
      { id: 'fields', target: '#panel' },
      { id: 'save', target: '#panel', watch: watchSave },
      { id: 'row', target: '#mixed' },
    ]"""

    def form_tour(self, is_open=False):
        page = self.tour("[]")
        page.evaluate("""(isOpen) => {
            const panel = Object.assign(document.createElement('div'), { id: 'panel', hidden: !isOpen, innerHTML: '<input id=field><button id=cancel>Cancel</button><button id=keep>Keep</button>' });
            document.querySelector('#one').after(panel);
            document.querySelector('#one').onclick = () => { panel.hidden = false; };
            document.querySelector('#cancel').onclick = () => { panel.hidden = true; };
            document.querySelector('#keep').onclick = () => { fire('start', 7); setTimeout(() => { panel.hidden = true; fire('ok', 7); }, window.delay || 60); };
        }""", is_open)
        page.evaluate(f"make({self.FORM}).start()")
        self.settle()
        return page

    def test_saving_on_the_field_step_moves_past_the_save_step(self):
        page = self.form_tour()
        page.click("#one")
        self.settle()
        self.assertEqual(self.step(), "fields:active")
        page.click("#keep")
        self.settle(250)
        self.assertEqual(self.step(), "row:active")

    def test_a_save_started_on_the_step_before_still_counts(self):
        page = self.form_tour()
        page.click("#one")
        self.settle()
        page.evaluate("window.delay = 400")
        page.click("#keep")
        page.click(NEXT)
        self.assertEqual(self.step(), "save:active")
        self.settle(500)
        self.assertEqual(self.step(), "row:active")

    def test_cancel_returns_to_the_step_that_opens_the_form(self):
        page = self.form_tour()
        page.click("#one")
        self.settle()
        page.click("#cancel")
        self.settle(1000)
        self.assertEqual(self.step(), "open:active")
        self.assertEqual(page.inner_text(".gt-progress"), "1 of 4")
        page.click("#one")
        self.settle()
        self.assertEqual(self.step(), "fields:active")

    def test_an_old_save_that_closes_the_form_leads_back_to_opening_it(self):
        page = self.form_tour(is_open=True)
        self.assertEqual(self.step(), "fields:active")  # opening was already done
        self.assertEqual(page.inner_text(".gt-progress"), "1 of 3")
        page.evaluate("window.delay = 400")
        page.click("#keep")
        page.evaluate("tour.exit(); tour.start()")
        self.settle(1500)
        self.assertEqual(self.step(), "open:active")

    def test_pressing_a_ringed_button_moves_on_without_any_setup(self):
        page = self.tour("[{ id: 'a', target: '#menu-button' }, { id: 'b', target: '#item' }]")
        page.evaluate("tour.start()")
        page.click("#menu-button")
        self.settle()
        self.assertEqual(self.step(), "b:active")

    def test_the_tour_stays_put_when_the_page_changes_by_itself(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#item' }]")
        page.evaluate("document.querySelector('#menu').hidden = false")
        self.settle()
        self.assertEqual(self.step(), "a:active")

    def test_back_is_not_undone_by_a_state_that_already_holds(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#menu-button', doneWhen: () => !document.querySelector('#menu').hidden }, { id: 'c', target: '#mixed' }]")
        page.click(NEXT)
        page.click(SKIP)
        page.evaluate("document.querySelector('#menu').hidden = false")
        page.click(BACK)
        page.evaluate("tour.back()")
        self.settle()
        self.assertEqual(self.step(), "a:active")

    def test_a_result_far_ahead_waits_and_its_step_is_passed_over(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#mixed' }, { id: 'c', target: '#save', watch: (c) => { window.c = c; } }, { id: 'd', target: '#middle' }]")
        page.evaluate("c.done()")
        self.assertEqual(self.step(), "a:active")
        self.assertEqual(page.inner_text(".gt-progress"), "1 of 4")
        page.click(NEXT)
        self.assertEqual(page.inner_text(".gt-progress"), "2 of 3")
        page.click(NEXT)
        self.assertEqual(self.step(), "d:active")

    def test_a_watch_that_needs_its_own_control_starts_when_it_shows(self):
        page = self.start("[{ id: 'a', target: '#menu-button' }, { id: 'b', target: '#late', watch: ({ done, signal }) => document.querySelector('#late')?.addEventListener('click', done, { signal }) }, { id: 'c', target: '#mixed' }]")
        page.evaluate("document.querySelector('main').prepend(Object.assign(document.createElement('button'), { id: 'late', textContent: 'Late' }))")
        page.click(NEXT)
        page.click("#late")
        self.assertEqual(self.step(), "c:active")

    # Next waits, progress counts

    def test_next_waits_until_the_step_is_ready(self):
        page = self.start("[{ id: 'a', target: '#form', ready: () => document.querySelector('#name').value, readyText: 'Fill in the name.' }, { id: 'b', target: '#mixed' }]")
        self.assertEqual(page.get_attribute(NEXT, "aria-disabled"), "true")
        self.assertEqual(page.inner_text(".gt-status"), "Fill in the name.")
        page.click(NEXT, force=True)
        self.assertEqual(self.step(), "a:active")
        self.assertEqual(page.inner_text(".gt-live"), "Fill in the name.")
        page.fill("#name", "Q3")
        self.settle()
        self.assertEqual(page.get_attribute(NEXT, "aria-disabled"), "false")
        page.click(NEXT)
        self.assertEqual(self.step(), "b:active")

    def test_progress_never_shows_one_number_on_two_cards(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#save', watch: (c) => { window.c = c; }, success: 'Saved' }, { id: 'x', target: '#never', optional: true, timeout: 80 }, { id: 'c', target: '#mixed' }]")
        seen = [page.inner_text(".gt-progress")]
        page.click(NEXT)
        seen.append(page.inner_text(".gt-progress"))
        page.evaluate("c.done()")
        seen.append(page.inner_text(".gt-progress"))
        page.click(NEXT)
        self.assertEqual(page.inner_text(".gt-progress"), "")  # nothing to count while it looks
        self.settle(250)
        seen.append(page.inner_text(".gt-progress"))
        self.assertEqual(seen, ["1 of 5", "2 of 5", "3 of 5", "4 of 4"])

    # Missing, late, replaced, hidden targets

    def test_missing_target_offers_recovery_then_resumes(self):
        page = self.start("[{ id: 'a', target: '#late', timeout: 200 }, { id: 'b', target: '#one' }]")
        self.assertTrue(page.locator(CARD).is_hidden())  # nothing to show yet, and no guess in a corner
        self.settle(300)
        self.assertTrue(page.locator(EXIT).is_visible())
        self.assertEqual(self.step(), "a:missing")
        self.assertTrue(page.locator(RETRY).is_visible())
        page.evaluate("document.querySelector('main').prepend(Object.assign(document.createElement('button'), { id: 'late', textContent: 'Late' }))")
        self.settle()
        self.assertEqual(self.step(), "a:active")

    def test_next_is_not_available_while_waiting(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#late', timeout: 3000 }, { id: 'c', target: '#mixed' }]")
        page.click(NEXT)
        page.evaluate("document.querySelector('[data-gt-action=next]').click()")
        self.assertEqual(self.step(), "b:waiting")

    def test_optional_step_is_passed_and_progress_adjusts(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#never', optional: true, timeout: 100 }, { id: 'c', target: '#mixed' }]")
        page.click(NEXT)
        self.settle(250)
        self.assertEqual(self.step(), "c:active")
        self.assertEqual(page.inner_text(".gt-progress"), "2 of 2")
        page.click(BACK)
        self.assertEqual(self.step(), "a:active")

    def test_failed_preparation_offers_retry(self):
        page = self.start("[{ id: 'a', target: '#one', prepare: async () => { if (!window.fixed) throw new Error('no'); } }, { id: 'b', target: '#mixed' }]")
        self.assertEqual(self.step(), "a:missing")
        page.evaluate("window.fixed = true")
        page.click(RETRY)
        self.settle()
        self.assertEqual(self.step(), "a:active")

    def test_slow_preparation_from_an_old_visit_changes_nothing(self):
        page = self.start("[{ id: 'a', target: '#one', prepare: () => new Promise((ok) => { window.ready = ok; }) }, { id: 'b', target: '#mixed' }]")
        page.evaluate("window.old = ready; tour.exit(); tour.start()")
        self.settle(30)
        page.evaluate("old()")
        self.settle()
        self.assertEqual(self.step(), "a:waiting")

    def test_follows_a_replaced_target_without_watching_twice(self):
        page = self.start("[{ id: 'a', target: '#one', watch() { window.watches = (window.watches || 0) + 1; } }]")
        page.evaluate("const o = document.querySelector('#one'); const n = o.cloneNode(true); n.style.marginInlineStart = '200px'; o.replaceWith(n)")
        self.settle(200)
        self.assertAlmostEqual(self.rect(".gt-ring")["l"], self.rect("#one")["l"] - 4, delta=1)
        self.assertEqual(page.evaluate("watches"), 1)

    def test_picks_the_visible_twin(self):
        self.start("[{ id: 'a', target: '.twin' }]")
        self.assertAlmostEqual(self.rect(".gt-ring")["t"], self.rect("#one")["t"] - 4, delta=1)

    # Placement

    def test_reveals_a_target_inside_a_scroll_box_and_below_a_sticky_header(self):
        self.start("[{ id: 'a', target: '#row25' }]")
        row, box, header = self.rect("#row25"), self.rect("#box"), self.rect("header")
        self.assertGreaterEqual(row["t"], max(box["t"], header["b"]) - 1)
        self.assertLessEqual(row["b"], box["b"] + 1)

    def test_moves_a_target_out_from_under_the_sticky_header(self):
        page = self.tour("[{ id: 'a', target: '#far' }]")
        page.evaluate("const f = document.querySelector('#far'); window.scrollTo(0, f.offsetTop - 10); tour.start()")
        self.settle()
        self.assertGreaterEqual(self.rect("#far")["t"], self.rect("header")["b"])

    def test_ring_follows_scrolling_and_hides_when_clipped(self):
        page = self.start("[{ id: 'a', target: '#row25' }]")
        page.evaluate("document.querySelector('#box').scrollTop -= 60")
        self.settle()
        self.assertAlmostEqual(self.rect(".gt-ring")["b"], min(self.rect("#row25")["b"], self.rect("#box")["b"]) + 4, delta=1.5)
        page.evaluate("document.querySelector('#box').scrollTop = 0")
        self.settle()
        self.assertTrue(page.locator(".gt-ring").is_hidden())
        self.assertTrue(page.locator(NEXT).is_visible())

    def test_start_side_follows_direction(self):
        steps = "[{ id: 'a', target: '#middle', placement: 'end' }]"
        page = self.start(steps)
        self.assertGreater(self.rect(CARD)["l"], self.rect("#middle")["r"])
        page.evaluate("document.documentElement.dir = 'rtl'")
        self.settle(700)
        self.assertLess(self.rect(CARD)["r"], self.rect("#middle")["l"])

    def test_ring_keeps_mixed_corners(self):
        page = self.start("[{ id: 'a', target: '#mixed' }]")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.gt-ring')).borderRadius"), "24px 0px 12px")

    def test_card_stays_off_an_open_menu(self):
        page = self.start("[{ id: 'a', target: '#menu-button', watch() {} }]")
        page.click("#menu-button")
        self.settle(200)
        self.assertEqual(self.overlap(CARD, "#menu"), 0)
        page.click("#item")

    def test_small_popup_keeps_card_and_target_apart(self):
        page = self.start("[{ id: 'a', target: '#save', body: 'A longer explanation that wraps on several lines in a small popup window.' }]", size={"width": 336, "height": 420})
        self.assertEqual(self.overlap(CARD, "#save"), 0)
        card = self.rect(CARD)
        self.assertTrue(card["l"] >= 0 and card["t"] >= 0 and card["r"] <= 336 and card["b"] <= 420, card)
        self.assertTrue(page.locator(NEXT).is_visible())

    def test_long_text_scrolls_and_the_buttons_stay_reachable(self):
        page = self.start("[{ id: 'a', target: '#one', body: 'A long explanation. '.repeat(80) }, { id: 'b', target: '#mixed' }]", size={"width": 320, "height": 480})
        card = self.rect(CARD)
        self.assertLessEqual(card["b"] - card["t"], 480 * 0.6 + 1)
        self.assertGreater(page.evaluate("(e => e.scrollHeight - e.clientHeight)(document.querySelector('.gt-text'))"), 0)
        page.click(NEXT)
        self.assertEqual(self.step(), "b:active")

    def test_reduced_motion_only_fades(self):
        page = self.tour("[{ id: 'a', target: '#one' }, { id: 'b', target: '#mixed' }]", reduced_motion="reduce")
        moves = """() => document.querySelector('.gt-layer').getAnimations({ subtree: true }).flatMap((a) => a.effect.getKeyframes ? a.effect.getKeyframes() : [])
          .filter((k) => 'transform' in k || 'translate' in k || 'scale' in k).length + (document.querySelector('.gt-card').style.transform ? 1 : 0)"""
        page.evaluate("tour.start()")
        self.assertEqual(page.evaluate(moves), 0)
        page.evaluate("tour.next()")
        self.assertEqual(page.evaluate(moves), 0)

    # Focus, keyboard, announcements

    def test_escape_closes_the_host_menu_first(self):
        page = self.start("[{ id: 'a', target: '#menu-button', watch() {} }]")
        page.click("#menu-button")
        page.keyboard.press("Escape")
        self.assertTrue(page.locator("#menu").is_hidden())
        self.assertEqual(self.step(), "a:active")
        page.keyboard.press("Escape")
        self.assertEqual(self.step(), "closed")
        self.assertEqual(self.focused(), "menu-button")  # the learner was there

    def test_works_inside_a_modal_dialog(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#inside', timeout: 3000 }]")
        page.evaluate("document.querySelector('#dialog').showModal()")
        self.settle()
        page.click(NEXT)
        self.settle()
        self.assertEqual(self.step(), "b:active")
        self.assertTrue(page.evaluate("document.querySelector('#dialog').contains(document.querySelector('.gt-card'))"))
        page.keyboard.press("Escape")  # belongs to the dialog
        self.settle()
        self.assertFalse(page.evaluate("document.querySelector('#dialog').open"))
        self.assertNotEqual(self.step(), "closed")
        page.click(EXIT)
        self.assertEqual(self.step(), "closed")

    def test_a_dialog_can_be_the_target_itself(self):
        page = self.tour("[{ id: 'a', target: '#dialog', watch() {} }]")
        page.evaluate("document.querySelector('#dialog').showModal(); tour.start()")
        self.settle()
        self.assertIn("gt-test-body", page.get_attribute("#inside", "aria-describedby"))
        page.focus(SKIP)
        page.keyboard.press("Tab")
        self.assertEqual(self.focused(), "inside")

    def test_tab_reaches_the_target_before_the_card_has_faded_in(self):
        page = self.tour("[{ id: 'a', target: '#dialog', watch() {} }]")
        page.evaluate("document.querySelector('#dialog').showModal(); tour.start()")  # no wait: the card is still at opacity 0
        page.evaluate("document.getAnimations().forEach((a) => { a.pause(); a.currentTime = 0; })")
        page.focus(SKIP)
        page.keyboard.press("Tab")
        self.assertEqual(self.focused(), "inside")

    def test_clicking_the_card_does_not_close_a_host_menu(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#menu-button' }]")
        page.evaluate("document.querySelector('#menu-button').click()")
        page.click(NEXT)
        self.assertTrue(page.locator("#menu").is_visible())

    def test_tab_goes_from_card_to_target_and_back(self):
        page = self.start("[{ id: 'a', target: '#save', watch() {} }]")
        self.assertEqual(self.focused(), "gt-card")
        page.focus(SKIP)
        page.keyboard.press("Tab")
        self.assertEqual(self.focused(), "save")
        page.keyboard.press("Shift+Tab")
        self.assertEqual(self.focused(), "skip")

    def test_exit_leaves_focus_in_the_field_being_edited(self):
        page = self.start("[{ id: 'a', target: '#form', watch() {} }]")
        page.fill("#name", "Draft")
        page.keyboard.press("Escape")
        self.assertEqual(self.step(), "closed")
        self.assertEqual(self.focused(), "name")

    def test_focus_is_rescued_when_the_app_removes_the_control(self):
        page = self.start("[{ id: 'a', target: '#save', watch: (c) => { window.c = c; } }, { id: 'b', target: '#one' }]")
        page.focus("#save")
        page.evaluate("document.querySelector('#form').remove(); c.done()")
        self.settle()
        self.assertEqual(self.focused(), "gt-card")

    def test_announces_each_change_once(self):
        page = self.start("[{ id: 'a', target: '#one' }, { id: 'b', target: '#mixed' }]")
        page.evaluate("window.said = []; new MutationObserver(() => said.push(document.querySelector('.gt-live').textContent)).observe(document.querySelector('.gt-live'), { childList: true, characterData: true, subtree: true })")
        page.focus(NEXT)
        page.keyboard.press("Enter")
        page.evaluate("window.scrollTo(0, 40)")
        self.settle(300)
        self.assertEqual(page.evaluate("said"), ["2 of 2. Title b. Body b"])
        self.assertEqual(self.focused(), "next")

    def test_language_switch_updates_an_open_tour_in_place(self):
        page = self.start(
            "[{ id: 'a', target: '#one' }, { id: 'b', target: '#mixed', title: () => window.ar ? 'عنوان' : 'Title' }]",
            "{ labels: () => window.ar ? { back: 'السابق', done: 'تم', progress: (n, t) => `${n} من ${t}` } : {} }",
        )
        page.click(NEXT)
        page.focus(BACK)
        page.evaluate("window.ar = true; document.documentElement.lang = 'ar'; document.documentElement.dir = 'rtl'")
        self.settle()
        self.assertEqual(page.inner_text(".gt-title"), "عنوان")
        self.assertEqual(page.inner_text(".gt-progress"), "2 من 2")
        self.assertEqual(self.focused(), "back")
        self.assertEqual(self.step(), "b:active")

    def test_text_is_never_parsed_as_html(self):
        page = self.start("[{ id: 'a', target: '#one', title: '<img src=x onerror=alert(1)>' }]")
        self.assertEqual(page.locator(".gt-card img").count(), 0)


if __name__ == "__main__":
    unittest.main()
