"""The engine on the controls that usually break a tour, and the forms, motion and words added in 3.0.0."""
import unittest

from browser import BrowserCase

CARD, NEXT, BACK, SKIP = ".gt-card", *(f"[data-gt-action={n}]" for n in ("next", "back", "skip"))
RECT = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom }; }"
PHONE = {"width": 360, "height": 640}


class Elements(BrowserCase):
    path = "tests/guided-tour/elements.html"

    def start(self, steps, options="{}", ms=450, **kwargs):
        page = self.open(**kwargs)
        page.wait_for_function("isReady")
        page.focus("#help")
        page.evaluate(f"make({steps}, {options}).start()")
        self.settle(ms)
        return page

    def settle(self, ms=450):
        self.page.wait_for_timeout(ms)

    def step(self):
        return self.page.evaluate("tour.state.isActive ? tour.state.step + ':' + tour.state.status : 'closed'")

    def rect(self, selector):
        return self.page.evaluate(RECT, selector)

    def overlap(self, a, b):
        a, b = self.rect(a), self.rect(b)
        return max(0, min(a["r"], b["r"]) - max(a["l"], b["l"])) * max(0, min(a["b"], b["b"]) - max(a["t"], b["t"]))

    def around(self, selector, gap=4):
        ring, own = self.rect(".gt-ring"), self.rect(selector)
        for side, sign in (("t", -1), ("b", 1)):
            self.assertAlmostEqual(ring[side], own[side] + sign * gap, delta=1.5, msg=f"{side} {ring} {own}")

    # Forms: one step, and the ring follows the field in use

    def test_a_form_step_follows_the_field_in_use(self):
        page = self.start("[loanStep(), { id: 'end', target: '#sort' }]", size=PHONE)
        body = lambda: page.inner_text(".gt-body")
        self.assertEqual(body(), "Use the name on the tag.")
        page.fill("#tool", "Drill")
        page.focus("#who")
        self.settle()
        self.assertEqual(body(), "Who is taking it?")
        self.assertEqual(self.overlap(CARD, "#who"), 0)
        self.assertIn("gt-el-body", page.get_attribute("#who", "aria-describedby"))
        self.assertIsNone(page.get_attribute("#tool", "aria-describedby"))
        page.focus("#tool")  # going back is fine
        self.settle()
        self.assertEqual(body(), "Use the name on the tag.")

    def test_a_full_form_points_at_its_button_after_a_pause(self):
        page = self.start("[loanStep(), { id: 'end', target: '#sort' }]", size=PHONE)
        for box, value in (("#tool", "Drill"), ("#who", "Mona")):
            page.fill(box, value)
        page.click("#due")
        page.click("#calendar button:nth-child(3)")
        self.settle(1300)
        self.assertEqual(page.inner_text(".gt-body"), "All set. Press Save loan.")
        self.around("#save")
        self.assertEqual(self.overlap(CARD, "#save"), 0)
        page.click("#save")
        self.settle(300)
        self.assertEqual(self.step(), "end:active")

    def test_a_failed_save_keeps_the_form_step_and_its_words(self):
        page = self.start("[loanStep(), { id: 'end', target: '#sort' }]")
        page.evaluate("failSave = true")
        for box in ("#tool", "#who"):
            page.fill(box, "x")
        page.evaluate("document.querySelector('#due').value = '1 March'")
        page.click("#save")
        self.settle(300)
        self.assertEqual(self.step(), "loan:active")
        self.assertEqual(page.inner_text(".gt-status"), "Not saved. Press Save loan again.")

    # Popups that nothing links to their field

    def test_an_unlinked_calendar_is_lit_with_its_field_and_never_covered(self):
        for size in (PHONE, None):
            with self.subTest(size=size):
                page = self.start("[loanStep()]", size=size)
                page.fill("#tool", "a")
                page.fill("#who", "b")
                page.click("#due")
                self.settle()
                self.assertEqual(self.overlap(CARD, "#calendar"), 0)
                self.assertEqual(self.overlap(CARD, "#due"), 0)
                self.assertGreaterEqual(self.rect(".gt-ring")["b"], min(self.rect("#calendar")["b"], (size or self.size)["height"] - 4))
                page.click("#calendar button:nth-child(5)")  # a real click: nothing lies over it
                self.assertEqual(page.input_value("#due"), "5 March")

    def test_a_combobox_list_in_a_portal_stays_free(self):
        page = self.start("[{ id: 'city', target: '#city', doneWhen: () => document.querySelector('#city').dataset.chosen }, { id: 'end', target: '#sort' }]", size=PHONE)
        page.click("#city")
        page.keyboard.type("an")
        self.settle()
        self.assertEqual(self.overlap(CARD, "#cities"), 0)
        page.click("[role=option]")
        self.settle(300)
        self.assertEqual(self.step(), "end:active")

    # Virtual list, drag and drop, canvas, iframe, drawer, dialog

    def test_a_virtual_row_is_scrolled_to_and_followed_by_its_id(self):
        page = self.start("[{ id: 'row', target: () => document.querySelector('[data-id=\"900\"]'), prepare: () => scrollToRow(900) }]")
        self.around('[data-id="900"]')
        self.assertEqual(page.inner_text('[data-id="900"]'), "Member 900")
        page.evaluate("document.querySelector('#virtual').scrollTop += 60")
        self.settle(200)
        self.around('[data-id="900"]')

    def test_sorting_counts_when_the_order_changes_by_drag_or_by_button(self):
        for how in ("drag", "button"):
            with self.subTest(how=how):
                page = self.start("[{ id: 'sort', target: '#sort', doneWhen: () => document.querySelector('#sort').dataset.order }, { id: 'end', target: '#help' }]", size=PHONE)
                self.assertEqual(self.overlap(CARD, "#sort"), 0)
                if how == "drag":
                    first, last = page.locator("#sort b").first.bounding_box(), page.locator("#sort b").last.bounding_box()
                    page.mouse.move(first["x"] + 20, first["y"] + 8)
                    page.mouse.down()
                    page.mouse.move(last["x"] + 20, last["y"] + 12, steps=8)
                    page.mouse.up()
                else:
                    page.click(".down >> nth=0")
                self.settle(200)
                self.assertNotEqual(page.evaluate("order()"), "abc")
                self.assertEqual(self.step(), "end:active")

    def test_a_region_marks_part_of_a_canvas_and_lets_clicks_through(self):
        page = self.start("[{ id: 'bed', target: '#map', region: (el) => { const k = el.getBoundingClientRect().width / 420; return { x: bed.x * k, y: bed.y * k, width: bed.width * k, height: bed.height * k }; }, doneWhen: () => window.picked }, { id: 'end', target: '#help' }]")
        ring, canvas = self.rect(".gt-ring"), self.rect("#map")
        self.assertAlmostEqual(ring["l"], canvas["l"] + 1 + 250 - 4, delta=2)
        self.assertAlmostEqual(ring["b"] - ring["t"], 78, delta=2)
        page.mouse.click((ring["l"] + ring["r"]) / 2, (ring["t"] + ring["b"]) / 2)
        self.settle(200)
        self.assertEqual(self.step(), "end:active")

    def test_a_region_reaches_into_a_same_origin_iframe(self):
        page = self.start("[{ id: 'in', target: '#frame', region: (el) => el.contentDocument.querySelector('#in').getBoundingClientRect() }]")
        inner = page.frame_locator("#frame").locator("#in").bounding_box()
        self.assertAlmostEqual(self.rect(".gt-ring")["l"], inner["x"] - 4, delta=1.5)
        self.assertAlmostEqual(self.rect(".gt-ring")["t"], inner["y"] - 4, delta=1.5)

    def test_the_ring_waits_for_a_drawer_to_slide_in(self):
        page = self.start("[{ id: 'open', target: '#open-drawer', doneWhen: () => document.querySelector('#drawer').classList.contains('open') }, { id: 'apply', target: '#apply' }]")
        page.click("#open-drawer")
        self.settle(900)
        self.assertEqual(self.step(), "apply:active")
        self.around("#apply")

    def test_a_dialog_opened_by_a_step_takes_the_card_in(self):
        page = self.start("[{ id: 'open', target: '#open-dialog', doneWhen: () => document.querySelector('#dialog').open }, { id: 'inside', target: '#inside' }]", size=PHONE)
        page.click("#open-dialog")
        self.settle()
        self.assertEqual(self.step(), "inside:active")
        self.assertTrue(page.evaluate("document.querySelector('#dialog').contains(document.querySelector('.gt-card'))"))
        self.around("#inside")
        self.assertEqual(self.overlap(CARD, "#inside"), 0)

    # The card stays off what it talks about

    def test_the_card_does_not_cover_a_control_that_its_text_names(self):
        page = self.start("[{ id: 'a', target: '#open-drawer', body: 'Open it, or go to Settings. Move Drill down.' }]")
        self.assertEqual(self.overlap(CARD, "#open-dialog"), 0)

    def test_a_short_screen_gets_a_short_card(self):
        page = self.start("[loanStep()]", size={"width": 360, "height": 640})
        page.click("#who")
        self.settle()
        tall = self.rect(CARD)
        page.set_viewport_size({"width": 360, "height": 330})  # what an open phone keyboard leaves
        self.settle()
        short = self.rect(CARD)
        self.assertLess(short["b"] - short["t"], (tall["b"] - tall["t"]) * 0.85)
        self.assertEqual(self.overlap(CARD, "#who"), 0)
        self.assertGreaterEqual(self.rect("#who")["t"], 0)
        self.assertLessEqual(self.rect("#who")["b"], 330)
        page.set_viewport_size({"width": 360, "height": 640})
        self.settle()
        self.assertEqual(page.evaluate("document.querySelector('.gt-layer').dataset.gtCompact"), "false")

    # Skip never leads to a false "saved"

    AFTER = "[loanStep(), { id: 'row', target: '#sort', body: 'Your loan is saved.', after: 'loan'%s }, { id: 'end', target: '#help' }]"

    def test_a_step_tied_to_a_practice_is_left_out_after_skip(self):
        page = self.start(self.AFTER % "")
        self.assertEqual(page.inner_text(".gt-progress"), "1 of 3")
        page.click(SKIP)
        self.settle()
        self.assertEqual(self.step(), "end:active")
        self.assertEqual(page.inner_text(".gt-progress"), "2 of 2")
        page.click(BACK)
        self.assertEqual(self.step(), "loan:active")

    def test_or_it_says_something_true_instead(self):
        page = self.start(self.AFTER % ", otherwise: { body: 'Loans show up here once you save one.' }")
        page.click(SKIP)
        self.settle()
        self.assertEqual(page.inner_text(".gt-body"), "Loans show up here once you save one.")

    def test_skip_never_ends_in_a_dead_end(self):
        page = self.start("[{ id: 'open', target: '#open-dialog', doneWhen: () => document.querySelector('#dialog').open }, { id: 'inside', target: '#inside' }, { id: 'end', target: '#help' }]")
        page.click(SKIP)
        self.settle(1400)
        self.assertEqual(self.step(), "end:active")
        self.assertEqual(page.inner_text(".gt-progress"), "2 of 2")

    def test_and_it_shows_after_a_real_save(self):
        page = self.start(self.AFTER % "")
        page.evaluate("bus.dispatchEvent(new CustomEvent('start', { detail: { id: 9 } })); bus.dispatchEvent(new CustomEvent('ok', { detail: { id: 9 } }))")
        self.settle()
        self.assertEqual(self.step(), "row:active")

    # Waiting

    def test_a_form_that_closes_while_saving_is_not_taken_for_a_cancel(self):
        steps = "[{ id: 'open', target: '#help', doneWhen: () => !document.querySelector('#loan').hidden }, { id: 'loan', target: '#loan', watch: watchSave, timeout: 500 }, { id: 'end', target: '#sort' }]"
        page = self.start(steps)
        page.evaluate("hideOnSave = true; delay = 1500; ['tool', 'who', 'due'].forEach((id) => { document.getElementById(id).value = 'x'; })")
        page.click("#save")
        self.settle(1000)
        self.assertEqual(self.step(), "loan:waiting")
        self.assertEqual(page.inner_text(".gt-status"), "Saving…")
        self.settle(900)
        self.assertEqual(self.step(), "end:active")

    def test_a_missing_part_can_say_why(self):
        page = self.start("[{ id: 'a', target: '#gone', timeout: 100, missing: 'The list is empty. Add a tool first.' }]")
        self.assertEqual(page.inner_text(".gt-status"), "The list is empty. Add a tool first.")

    # Looks

    def test_a_blocked_next_looks_blocked_with_a_host_class(self):
        page = self.start("[{ id: 'a', target: '#tool', ready: () => document.querySelector('#tool').value }, { id: 'b', target: '#who' }]", "{ classes: { primary: 'brand' } }", ms=50)
        page.add_style_tag(content=".brand { background: rgb(200, 30, 60); color: #fff; }")
        look = "() => { const s = getComputedStyle(document.querySelector('[data-gt-action=next]')); return [s.backgroundColor, s.cursor]; }"
        blocked = page.evaluate(look)
        page.fill("#tool", "x")
        self.settle(300)
        self.assertEqual(page.evaluate(look)[0], "rgb(200, 30, 60)")
        self.assertNotEqual(blocked[0], "rgb(200, 30, 60)")
        self.assertEqual(blocked[1], "not-allowed")

    def test_the_card_goes_dark_on_a_dark_page_that_never_said_so(self):
        page = self.open()
        page.wait_for_function("isReady")
        page.evaluate("document.body.style.background = '#101418'; make([{ id: 'a', target: '#tool' }]).start()")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.gt-card')).backgroundColor"), "rgb(28, 31, 36)")

    def test_styles_for_plain_tags_in_the_app_do_not_move_the_card(self):
        page = self.open()
        page.wait_for_function("isReady")
        page.add_style_tag(content="div, section, p, i, span { margin: 30px; }")
        page.evaluate("make([{ id: 'a', target: '#tool' }]).start()")
        self.settle()
        self.assertAlmostEqual(self.rect(CARD)["t"], float(page.evaluate("document.querySelector('.gt-card').style.top")[:-2]), delta=0.5)

    # Motion and touch

    def test_the_ring_glides_and_a_quick_second_press_is_never_blocked(self):
        page = self.start("[{ id: 'a', target: '#tool' }, { id: 'b', target: '#open-dialog' }, { id: 'c', target: '#who' }]", size={"width": 1000, "height": 1500})
        seen = page.evaluate("""async () => {
          const line = document.querySelector('.gt-line');
          const at = () => Math.round(line.getBoundingClientRect().top);
          const list = [at()];
          document.querySelector('[data-gt-action=next]').click();
          for (let i = 0; i < 4; i += 1) { await new Promise(requestAnimationFrame); list.push(at()); }
          document.querySelector('[data-gt-action=next]').click();
          const state = tour.state.step;
          for (let i = 0; i < 60; i += 1) { await new Promise(requestAnimationFrame); list.push(at()); }
          return { list, state };
        }""")
        self.assertEqual(seen["state"], "c")
        steps = [abs(b - a) for a, b in zip(seen["list"], seen["list"][1:])]
        self.assertGreater(len(set(seen["list"])), 12)  # many places on the way
        self.assertLess(max(steps), 420)  # and no jump from one end to the other
        self.assertAlmostEqual(seen["list"][-1], self.rect(".gt-ring")["t"], delta=1)

    def test_scrolling_keeps_the_ring_glued(self):
        page = self.start("[{ id: 'a', target: '#who' }]", size={"width": 800, "height": 500})
        off = page.evaluate("""async () => {
          let worst = 0;
          for (let i = 0; i < 12; i += 1) {
            window.scrollBy(0, 9);
            await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame);
            const gap = document.querySelector('#who').getBoundingClientRect().top - document.querySelector('.gt-line').getBoundingClientRect().top;
            worst = Math.max(worst, Math.abs(gap - 4));
          }
          return worst;
        }""")
        self.assertLess(off, 1.5)

    def test_haptics_are_off_by_default_and_follow_the_switch(self):
        for option, expected in (("{}", []), ("{ haptics: true }", [8, [12, 70, 18]]), ("{ haptics: () => false }", [])):
            with self.subTest(option=option):
                page = self.open()
                page.wait_for_function("isReady")
                page.evaluate("window.felt = []; Object.defineProperty(navigator, 'vibrate', { value: (p) => { felt.push(p); return true; } })")
                page.click("#help")
                page.evaluate(f"make([{{ id: 'a', target: '#tool' }}, {{ id: 'b', target: '#who', watch: (c) => {{ window.c = c; }} }}, {{ id: 'c', target: '#note' }}], {option}).start()")
                page.click(NEXT)
                page.evaluate("c.done()")
                self.assertEqual(page.evaluate("felt")[:2], expected)

    def test_events_carry_time_and_no_text(self):
        page = self.start("[{ id: 'a', target: '#tool' }, { id: 'b', target: '#who' }]")
        page.fill("#tool", "private words")
        page.click(NEXT)
        page.click(NEXT)
        log = page.evaluate("JSON.parse(JSON.stringify(log))")
        self.assertEqual([e["type"] for e in log], ["start", "step", "step", "complete"])
        self.assertGreater(log[-1]["ms"], 0)
        self.assertNotIn("private", str(log))


if __name__ == "__main__":
    unittest.main()
