"""Help in the page, following the item in hand, more than one way, a board that redraws itself, a drawer with a calendar."""
import unittest

from browser import BrowserCase

NEXT, EXIT, SKIP, RETRY = (f"[data-gt-action={n}]" for n in ("next", "exit", "skip", "retry"))
WATCH = """() => { window.frames_ = []; const tick = () => { const at = (s) => { const el = document.querySelector(s); if (!el || !el.getClientRects().length) return null; const r = el.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.width)]; };
  frames_.push({ card: at('.gt-card'), ring: at('.gt-line'), node: document.querySelector('.gt-card') === window.card_ }); window.frame_ = requestAnimationFrame(tick); }; window.card_ = document.querySelector('.gt-card'); tick(); }"""


class Board(BrowserCase):
    path = "tests/guided-tour/board.html"
    wide = {"width": 1100, "height": 760}

    def begin(self, size=None, query="", **options):
        page = self.open(self.path + query, size=size or self.wide, reduced_motion="reduce", **options)
        page.wait_for_function("isReady")
        page.click("#help")
        self.settle()
        return page

    def settle(self, ms=350):
        self.page.wait_for_timeout(ms)

    def step(self):
        return self.page.evaluate("tour.state.isActive ? tour.state.step + ':' + tour.state.status : 'closed'")

    def words(self, name="body"):
        return self.page.inner_text(f".gt-{name}")

    def ringed(self):
        """Which crate the ring is around."""
        return self.page.evaluate("""() => { const r = document.querySelector('.gt-ring').getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2;
          return document.elementsFromPoint(x, y).map((el) => el.closest('.crate')?.dataset.crate).find(Boolean) ?? null; }""")

    def drag(self, crate, lane):
        self.page.drag_and_drop(f"[data-crate={crate}]", f"[data-lane={lane}] h2", source_position={"x": 4, "y": 4})
        self.settle()

    # In the page

    def test_the_strip_covers_nothing_and_dims_nothing(self):
        for size in (self.wide, {"width": 360, "height": 640}):
            with self.subTest(size=size):
                page = self.begin(size=size)
                covered = page.evaluate("""() => { const c = document.querySelector('.gt-card').getBoundingClientRect(); return [...document.querySelectorAll('button, h1, h2, input')].filter((el) => !el.closest('.gt-strip') && el.getClientRects().length && el.checkVisibility({ visibilityProperty: true }))
                  .filter((el) => { const r = el.getBoundingClientRect(); return !el.closest('header') && r.left < c.right - 1 && r.right > c.left + 1 && r.top < c.bottom - 1 && r.bottom > c.top + 1; }).map((el) => el.textContent); }""")
                self.assertEqual(covered, [])
                self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.gt-shade')).backgroundColor"), "rgba(0, 0, 0, 0)")
                strip, target = page.locator(".gt-strip").bounding_box(), page.locator("[data-crate=c1]").bounding_box()
                self.assertGreaterEqual(strip["y"], 56)  # below the sticky bar
                self.assertLess(target["y"] + target["height"], size["height"])  # both in sight

    def test_the_strip_moves_into_the_drawer_and_back(self):
        page = self.begin()
        self.drag("c1", "drying")
        page.click("[data-crate=c1] .open")
        self.settle(700)
        self.assertEqual(self.step(), "day:active")
        self.assertTrue(page.evaluate("document.querySelector('#drawer').contains(document.querySelector('.gt-card'))"))
        page.click("#close")
        self.settle(1100)
        self.assertEqual(self.step(), "open:active")  # back to the step that opens it, not "Choose the day" at nothing
        self.assertFalse(page.evaluate("document.querySelector('#drawer').contains(document.querySelector('.gt-card'))"))
        self.assertEqual(self.ringed(), "c1")

    def test_closing_leaves_the_page_as_it_was(self):
        page = self.begin()
        page.click(EXIT)
        before = page.evaluate("draw(), document.querySelector('main').innerHTML")
        page.click("#help")
        self.settle()
        page.click(EXIT)
        self.settle()
        self.assertEqual(page.evaluate("document.querySelector('main').innerHTML"), before)
        self.assertEqual(page.locator("[class^=gt-]").count(), 0)

    # The thing, not the place

    def test_it_follows_the_crate_that_was_moved(self):
        page = self.begin()
        self.assertEqual(self.ringed(), "c1")  # only a suggestion
        self.drag("c3", "packed")
        self.assertEqual(self.step(), "open:active")
        self.assertEqual(self.words("title"), "Now set a day for Beans")
        self.assertEqual(self.ringed(), "c3")

    def test_any_way_counts_and_the_other_way_is_named(self):
        page = self.begin()
        self.assertEqual(self.words(), "Drag it to the next column.")
        self.assertEqual(self.words("also"), "Without a mouse, press Move on.")
        page.click("[data-crate=c2] .on")
        self.settle()
        self.assertEqual(self.words("title"), "Now set a day for Onions")

    def test_touch_and_keyboard_get_the_button(self):
        page = self.begin(size={"width": 360, "height": 640}, has_touch=True, is_mobile=True)
        self.assertEqual(self.words(), "Press Move on.")
        self.assertEqual(page.locator(".gt-also").inner_text(), "")
        page = self.begin()
        page.keyboard.press("Tab")
        self.settle()
        self.assertEqual(self.words(), "Press Move on.")

    def test_undo_leads_back(self):
        page = self.begin()
        self.drag("c3", "packed")
        self.assertEqual(self.step(), "open:active")
        page.click("#undo")
        self.settle(800)
        self.assertEqual(self.step(), "move:active")
        self.assertEqual(self.ringed(), "c3")

    def test_somebody_else_takes_it(self):
        page = self.begin()
        self.drag("c3", "packed")
        page.evaluate("take('c3')")
        self.settle(1100)
        self.assertEqual(self.step(), "open:missing")
        self.assertIn("Somebody else may have it", self.words("status"))
        self.assertEqual(page.inner_text(RETRY), "Choose another")
        page.click(RETRY)
        self.settle()
        self.assertEqual(self.step(), "move:active")
        self.assertEqual(self.ringed(), "c1")

    def test_reveal_opens_the_closed_panel_for_the_same_item(self):
        page = self.open(self.path, size=self.wide, reduced_motion="reduce")
        page.wait_for_function("isReady")
        page.evaluate("""() => {
          window.revealed = [];
          window.extra = { subject: {
            items: '.crate', id: (el) => el.dataset.crate, place: (el) => el.closest('.lane').dataset.lane,
            reveal(id, el) { revealed.push(id); el.closest('.lane').hidden = false; }
          } };
        }""")
        page.click("#help")
        self.settle()
        self.drag("c3", "packed")
        page.evaluate("document.querySelector('[data-lane=packed]').hidden = true")
        page.wait_for_function("revealed.includes('c3')")
        self.settle()
        self.assertEqual(page.evaluate("revealed"), ["c3"])
        self.assertEqual(self.step(), "open:active")
        self.assertIn("Beans", self.words("title"))
        self.assertEqual(self.ringed(), "c3")

    def test_a_move_by_somebody_else_is_not_taken_for_yours(self):
        page = self.begin()
        page.evaluate("move('c2', 'packed')")
        self.settle()
        self.assertEqual(self.step(), "move:active")

    # A press on the guide

    def test_the_calendar_stays_open_when_the_guide_is_pressed(self):
        page = self.begin()
        self.drag("c1", "drying")
        page.click("[data-crate=c1] .open")
        self.settle(700)
        page.click("#day")
        self.settle()
        for spot in (".gt-title", ".gt-body"):
            page.click(spot)
            self.assertEqual(page.locator("#days").count(), 1, spot)
        self.assertEqual(page.evaluate("document.activeElement.id"), "day")
        page.evaluate("document.querySelector('.gt-card').focus()")
        self.assertEqual(page.locator("#days").count(), 1, "focus")
        page.click("#days button >> nth=8")
        self.settle()
        self.assertEqual(self.step(), "end:active")

    def test_and_with_a_floating_card(self):
        page = self.open(self.path, size=self.wide)
        page.wait_for_function("isReady")
        page.evaluate("window.extra = { layout: 'floating' }")
        page.click("#help")
        self.settle()
        self.drag("c1", "drying")
        page.click("[data-crate=c1] .open")
        self.settle(900)
        page.click("#day")
        self.settle()
        page.click(".gt-title")
        self.assertEqual(page.locator("#days").count(), 1)

    # Stillness

    def test_a_redraw_every_moment_never_blinks(self):
        page = self.begin(query="?poll")
        page.evaluate(WATCH)
        self.settle(1800)
        frames = page.evaluate("cancelAnimationFrame(frame_), frames_")
        self.assertGreater(len(frames), 60)
        self.assertTrue(all(f["card"] and f["ring"] and f["node"] for f in frames))
        self.assertEqual(len({tuple(f["card"]) for f in frames}), 1)
        self.assertEqual(len({tuple(f["ring"]) for f in frames}), 1)

    def test_nothing_flashes_while_the_drawer_slides_in(self):
        page = self.begin()
        self.drag("c1", "drying")
        page.evaluate(WATCH)
        page.click("[data-crate=c1] .open")
        self.settle(900)
        frames = page.evaluate("cancelAnimationFrame(frame_), frames_")
        for part in ("card", "ring"):
            places = [tuple(f[part]) for f in frames if f[part]]
            self.assertLessEqual(len({(x // 12, y // 12) for x, y, _ in places}), 2, f"{part}: {sorted(set(places))}")

    def test_the_strip_does_not_move_under_a_finger(self):
        page = self.begin()
        box = page.locator("[data-crate=c2]").bounding_box()
        page.mouse.move(box["x"] + 5, box["y"] + 5)
        page.mouse.down()
        top = page.locator(".gt-strip").bounding_box()["y"]
        page.evaluate("document.querySelector('#note').textContent = 'New note'; document.querySelector('#board').before(Object.assign(document.createElement('div'), { textContent: 'x' }))")
        self.assertLess(abs(page.locator(".gt-strip").bounding_box()["y"] - top), 60)
        page.mouse.up()

    def test_a_floating_card_stays_off_messages(self):
        page = self.open(self.path, size={"width": 380, "height": 660}, reduced_motion="reduce")
        page.wait_for_function("isReady")
        page.evaluate("window.extra = { layout: 'floating' }")
        page.click("#help")
        self.settle()
        page.click("[data-crate=c1] .on")
        self.settle()
        card, toast = page.locator(".gt-card").bounding_box(), page.locator("#toast").bounding_box()
        self.assertTrue(card["y"] + card["height"] <= toast["y"] or card["y"] >= toast["y"] + toast["height"], (card, toast))
        page.click("#undo")


if __name__ == "__main__":
    unittest.main()
