#!/usr/bin/env python3
"""Walk a tour in a real browser and check every step.

First run: walks the tour with real clicks and typing. At each step it checks the target, card, ring,
buttons, contrast, focus, and that every label the text names is on the screen and not covered.
It leaves with Escape and with the exit button and looks for leftovers. Then it does what people do:
skips the practice, starts again after finishing, acts early, cancels a form, presses Escape on an open menu.
It also measures motion. When the first run passes, the walk repeats at the other sizes, directions and themes.

Needs Playwright for Python and a Chromium or Chrome browser. Without them, inject
tour-audit.js with any browser tool and call GuidedAudit.run(...) instead.

The "do" actions are real. Point the config at a test environment.
"""
import argparse
import base64
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when Python runs isolated
sys.dont_write_bytecode = True  # leave no cache beside the skill
from guided_browser import BadInput, act, add_source_options, app_address, check_actions, load_playwright, open_browser

SIZES = [[1280, 800], [360, 640], [320, 568]]
EXAMPLE = {
    "url": "http://localhost:5173/reports",
    "open": [{"click": "#help"}],
    "launcher": "#help",
    "rtl": [{"click": "#language-ar"}],
    "steps": [
        {"id": "save", "do": [{"fill": ["#name", "Audit sample"]}, {"click": "#save"}], "expect": "text=Report saved"},
    ],
}
EPILOG = """config keys:
  url       page to open (or a path, with --serve)
  open      actions that start the tour, from its real launcher
  launcher  selector that must have focus after exit
  steps     with the bundled engine, only the steps that need input: id, do (actions),
            expect (selector of the app result), and undo (actions that take it back). Other engines: list every step with its target
  engine    guided | driver | joyride | {"card","ring","next","exit"} selectors (default guided)
  setup     actions before each run, such as signing in to a test account
  rtl       actions that switch to a right-to-left language, or "force" to only set dir=rtl
  dark      true to repeat every run with the system set to dark mode
  sizes     [[width, height], ...] (default 1280x800, 360x640 and 320x568)
actions: click, press, check, goto, wait (ms) take one value; fill takes [selector, text]
         and select takes [selector, option label or value]

exit codes: 0 all checks passed, 1 findings, 2 bad input or no browser
examples:   audit_tour.py --example                       prints a config to adapt
            audit_tour.py - --shots /tmp/shots < config    reads the config from stdin
            audit_tour.py c.json --serve .                 static files; url is a path in the folder
            audit_tour.py c.json --run "npm start" --app . starts a copy of the app, and stops it"""


def load_config(path):
    try:
        config = json.loads(sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8"))
    except OSError as error:
        raise BadInput(f"Cannot read {path}: {error.strerror}. Create one with --example.") from error
    except json.JSONDecodeError as error:
        raise BadInput(f"{path} is not valid JSON: line {error.lineno}, {error.msg}.") from error
    if not isinstance(config, dict):
        raise BadInput("The config must be a JSON object. See --example.")
    is_bundled = config.get("engine", "guided") == "guided"
    config.setdefault("steps", [])
    missing = [key for key in ("url", "open", "steps") if not config.get(key) and not (key == "steps" and is_bundled)]
    if missing:
        raise BadInput(f"The config needs: {', '.join(missing)}. See --example.")
    shapes = {"url": str, "open": list, "setup": list, "steps": list, "sizes": list, "launcher": str, "engine": (str, dict)}
    for key, kind in shapes.items():
        if key in config and not isinstance(config[key], kind):
            raise BadInput(f'"{key}" has the wrong type. See --example. Received: {json.dumps(config[key])}')
    if config.get("rtl") not in (None, "force") and not isinstance(config["rtl"], list):
        raise BadInput(f'"rtl" takes a list of actions, or "force". Received: {json.dumps(config["rtl"])}')
    for size in config.get("sizes", []):
        if not (isinstance(size, list) and len(size) == 2 and all(isinstance(n, int) and n > 0 for n in size)):
            raise BadInput(f'"sizes" takes [width, height] pairs. Received: {json.dumps(size)}')
    for index, step in enumerate(config["steps"], 1):
        if not isinstance(step, dict) or not isinstance(step.get("do", []), list) or not step.get("id") or not (step.get("target") or is_bundled):
            raise BadInput(f'Step {index} needs "id"' + ('.' if is_bundled else ' and "target".'))
    rtl = config.get("rtl")
    groups = [config["open"], config.get("setup", []), [] if rtl in (None, "force") else rtl]
    for group in groups + [s.get("do", []) for s in config["steps"]]:
        check_actions(group)
    return config


CANCEL = re.compile(r"^\s*(cancel|close|discard|إلغاء|الغاء|إغلاق|annuler|cancelar|abbrechen)\s*$", re.I)


class Run:
    """One pass over the tour at one size, direction and theme."""

    def __init__(self, page, config, address, name, shots):
        self.page, self.config, self.address, self.name, self.shots = page, config, address, name, shots
        self.is_bundled = config.get("engine", "guided") == "guided"
        self.steps, self.findings, self.checks, self.not_run, self.early, self.pictures = config["steps"], [], 0, [], [], []
        self.fixes, self.did, self.counts, self.is_first = {}, [], {}, False

    def js(self, call, *args):
        return self.page.evaluate(f"(args) => GuidedAudit.{call}(...args)", list(args))

    def note(self, step, check, detail):
        self.checks += 1
        self.findings.append({"step": step, "check": check, "level": "fail", "detail": detail, "fix": self.fixes.get(check, "")})

    def add(self, report):
        self.checks += report["checks"]
        self.findings += report["findings"]

    def attempt(self, step, check, actions):
        """Real input. A covered or missing control fails here just as it would for a person."""
        try:
            act(self.page, actions)
            return True
        except Exception as error:  # Playwright raises its own error types
            self.note(step, check, " ".join(str(error).split())[:220])
            return False

    def until(self, script, args=None, seconds=7):
        """The first truthy value of a page expression, or None."""
        try:
            return self.page.wait_for_function(script, arg=args, timeout=seconds * 1000).json_value()
        except Exception:
            return None

    def load(self, is_rtl):
        self.page.goto(self.address)
        if not self.attempt("(setup)", "setup-works", self.config.get("setup", [])):
            return False
        if is_rtl and self.config["rtl"] == "force":
            self.page.evaluate("document.documentElement.dir = 'rtl'")
        elif is_rtl and not self.attempt("(setup)", "rtl-works", self.config["rtl"]):
            return False
        self.page.evaluate((Path(__file__).parent / "tour-audit.js").read_text(encoding="utf-8"))
        self.js("begin", self.config.get("engine", "guided"))
        self.fixes = self.page.evaluate("GuidedAudit.fixes")
        return True

    def opens_by_itself(self):
        self.page.wait_for_timeout(600)
        self.checks += 1
        if self.js("place"):
            self.note("(open)", "opens-by-itself", "a tour card was on the page before anyone asked for it")

    def open(self, label="(open)"):
        if not self.attempt(label, "launcher-works", self.config["open"]):
            return False
        if not self.until("() => GuidedAudit.place()"):
            self.note(label, "launcher-works", "no tour card appeared")
            return False
        self.steps = self.js("steps", self.config["steps"])
        return True

    def closed(self, step):
        if self.until("(isBundled) => !GuidedAudit.place() && !(isBundled && document.querySelector('.gt-layer'))", self.is_bundled, seconds=2):
            return True
        self.note(step, "tour-closes", "the card is still open")
        return False

    def walk(self, is_checked=True, stop=None, is_skipping=False):
        """Follow the tour. It may pass over steps, so look for any step that is still ahead."""
        shown, skipped = -1, False
        while shown + 1 < len(self.steps):
            ahead = [step["id"] for step in self.steps[shown + 1:]]
            found = self.until("([ids, mayEnd]) => ids.find((id) => GuidedAudit.isReady(id)) || (mayEnd && !GuidedAudit.place() && '(closed)')",
                               [ahead, self.is_bundled and shown >= 0])  # other engines show no card between steps
            if found == "(closed)":
                self.unseen([] if is_skipping else ahead)
                ending = self.js("ending")
                if ending == "complete":
                    break
                self.note(ahead[0], "step-opens", f"the tour closed itself ({ending}) before this step")
                return False
            if found not in ahead:
                self.note(ahead[0], "step-opens", "the step did not appear. On screen: " + (" ".join(self.js("place").split()) or "no card"))
                return False
            self.unseen([] if is_skipping else ahead[:ahead.index(found)])
            shown += 1 + ahead.index(found)
            step = self.steps[shown]
            if stop and step["id"] == stop["id"]:
                return True
            if skipped:
                self.js("settle")
                self.checks += 1
                words = self.js("claim")
                if words:
                    self.note(step["id"], "claims-after-skip", f'after Skip practice the card still says "{words}"')
            if not is_checked:
                self.js("settle")
            else:
                self.add(self.js("check", step))
                self.count(step)
                self.is_result_seen(shown)
                self.find_early(shown)
                self.picture(step, shown + 1)
                if self.is_first and not self.click_card(step):
                    return False
            if is_skipping and step.get("isPractice") and self.page.locator(self.js("selectors").get("skip") or "#none").is_visible():
                skipped = True
                if not self.attempt(step["id"], "skip-works", [{"click": self.js("selectors")["skip"]}]):
                    return False
            elif not self.leave(step, is_checked and step.get("isPart")):
                return False
        return self.closed("(finish)")

    def click_card(self, step):
        """A press on the card must not count as a press outside the app's own drawer, menu or dialog."""
        spot = self.js("cardSpot")
        if not spot:
            return True
        self.page.mouse.click(*spot)
        self.page.wait_for_timeout(120)
        self.checks += 1
        if self.js("isReady", step["id"]) and self.js("isTargetShown", step):
            return True
        self.note(step["id"], "card-click", "a press on the card closed the target, or the guide itself")
        return False

    def picture(self, step, number):
        if not self.shots:
            return
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(step["id"]))  # an id comes from the page
        self.pictures.append(self.shots / f"{self.name}-{number}-{safe_id}.png")
        self.page.screenshot(path=str(self.pictures[-1]))

    def fill_in(self, step):
        """A form step moves from field to field. Look at each one, not only at the first."""
        for index, action in enumerate(step["do"][:-1]):
            (kind, value), = action.items()
            if not self.attempt(step["id"], "practice-works", [action]):
                return False
            if kind in ("fill", "select", "check"):
                self.page.keyboard.press("Tab")  # as people do
                self.page.wait_for_timeout(60)
                if not self.js("isReady", step["id"]):
                    return True
                self.add(self.js("check", step))
                self.picture(step, f"{self.steps.index(step) + 1}{chr(98 + min(index, 20))}")
        return self.attempt(step["id"], "practice-works", step["do"][-1:])

    def count(self, step):
        """No two cards may show the same number."""
        number = self.js("progress")
        self.checks += 1
        if number and self.counts.setdefault(number, step["id"]) != step["id"]:
            self.note(step["id"], "progress-unique", f'"{number}" was already on "{self.counts[number]}"')

    def is_result_seen(self, index):
        """The step after a practice: is the thing people just made in sight?"""
        result = self.steps[index - 1].get("expect") if index else None
        if not result:
            return
        self.checks += 1
        script = """(els) => els.length === 0 || els.some((el) => { const r = el.getBoundingClientRect(); const [x, y] = [r.left + Math.min(r.width / 2, 60), r.top + r.height / 2];
          const hit = document.elementFromPoint(x, y); return r.width > 0 && Boolean(hit) && (el.contains(hit) || hit.contains(el)); })"""
        try:
            if not self.page.locator(result).evaluate_all(script):
                self.note(self.steps[index]["id"], "result-visible", f"{result} is off the screen or under the card right after it was made")
        except Exception:
            pass  # a selector that only Playwright's wait understands


    def unseen(self, ids):
        """The tour may pass over a step, but the reader must know that nobody looked at it."""
        self.not_run += [f'step "{name}". The tour passed over it' for name in ids]

    def leave(self, step, is_form=False):
        """Do what the step asks, then press Next if the card still offers it."""
        before = self.js("place")
        name, selectors = step["id"], self.js("selectors")
        if step.get("do"):
            if self.is_first and not is_form:
                self.js("shoot", True)
            if not (self.fill_in(step) if is_form else self.attempt(name, "practice-works", step["do"])):
                return False
            if step.get("expect"):
                self.checks += 1
                try:
                    self.page.wait_for_selector(step["expect"], timeout=7000)
                except Exception:
                    self.note(name, "app-result", f"{step['expect']} did not appear after the practice")
                    return False
            if self.is_first and not is_form:
                self.page.wait_for_timeout(700)
                self.is_still(name)
            if not self.is_bundled and step["id"] != self.steps[-1]["id"]:
                self.moved(before)
                return True
            self.until("(id) => !GuidedAudit.isReady(id) || GuidedAudit.canPressNext()", name)
            if not self.js("canPressNext") or not self.js("isReady", name):
                return True
        elif step.get("isPractice") and not self.js("canPressNext"):
            self.not_run.append(f'practice on "{name}". Add it to "steps" with "do"')
            return self.attempt(name, "skip-works", [{"click": selectors["skip"]}])
        elif not self.js("canPressNext"):
            self.note(name, "next-works", 'Next is off until the learner does something. Add this step to "steps" with "do"')
            return False
        if not self.attempt(name, "next-works", [{"click": selectors["next"]}]):
            return False
        if self.moved(before):
            return True
        self.note(name, "next-works", "Next did not move the tour")
        return False

    def is_still(self, name):
        """While the page moves, card and ring may be where they were and where they go, and nowhere between."""
        seen = self.js("settled")
        self.checks += 1
        for part in ("card", "ring"):
            if seen[part]["places"] > 3 or seen[part]["gaps"] > 1:
                self.note(name, "flashes", f"after this action the {part} showed at {seen[part]['places']} places and vanished {seen[part]['gaps']} times on the way")

    def redraw(self):
        """The app writes its rows again, over and over. The guide must not blink."""
        if not self.open() or not self.until("(id) => GuidedAudit.isReady(id)", self.steps[0]["id"]):
            return
        self.js("settle")
        seen = self.page.evaluate("(step) => GuidedAudit.redraw(step)", self.steps[0])
        if not seen:
            return
        self.checks += 1
        self.did.append("redrew the page under the guide")
        if seen["lost"] or seen["swapped"] or seen["card"]["places"] > 2 or seen["ring"]["gaps"]:
            self.note(self.steps[0]["id"], "blinks", f"while the app redrew its rows the card was missing in {seen['lost']} of {seen['frames']} frames, stood at {seen['card']['places']} places, and the ring vanished {seen['ring']['gaps']} times")

    def other_item(self, step):
        """People take another item than the one suggested. The guide has to follow that one."""
        press = next((a["click"] for a in reversed(step.get("do", [])) if "click" in a), None)
        if not press or self.page.locator(press).count() < 2 or not self.open() or not self.walk(is_checked=False, stop=step):
            return
        second = self.page.locator(press).nth(1)
        has_subject = self.is_bundled and self.js("subject") is not None
        wanted = second.evaluate("(el) => document.querySelector('.gt-layer').guidedTour.idOf(el)" if has_subject else "(el) => GuidedAudit.itemOf(el)")
        if not wanted:
            return
        second.click()
        self.page.wait_for_timeout(700)
        self.checks += 1
        self.did.append("used another item than the suggested one")
        now = next((s for s in self.steps if self.js("isReady", s["id"])), None) if self.is_bundled else None
        found = self.js("subject") if has_subject else self.js("pointedItem", now)
        if found and found != wanted:
            self.note(step["id"], "follows-item", f'the learner used "{wanted}", and the guide went on with "{found}"')

    def undo(self, step):
        if not self.open() or not self.walk(is_checked=False, stop=step) or not self.attempt(step["id"], "practice-works", step["do"]):
            return
        self.page.wait_for_timeout(900)
        if not self.attempt(step["id"], "undo-leads-back", step["undo"]):
            return
        self.page.wait_for_timeout(1200)
        self.checks += 1
        self.did.append("Undo")
        if self.js("place") and not self.js("isReady", step["id"]):
            self.note(step["id"], "undo-leads-back", f"after Undo the guide still shows \"{self.js('place').split('|')[0]}\"")

    def popup(self, step):
        """Open what the target opens, then press the card. The calendar or menu must stay."""
        if not self.open() or not self.walk(is_checked=False, stop=step):
            return False
        old = self.js("popups")
        try:
            self.page.locator(f"{step['target']} >> visible=true").first.click(timeout=2000)
        except Exception:
            return False
        self.page.wait_for_timeout(350)
        now, spot = self.js("popups"), self.js("cardSpot")
        if now <= old or not spot:
            return False
        self.page.mouse.click(*spot)
        self.page.wait_for_timeout(200)
        self.checks += 1
        self.did.append("pressed the card with a menu or calendar open")
        if self.js("popups") < now:
            self.note(step["id"], "card-closes-popup", "a press on the card closed what the app had just opened")
        return True

    def moved(self, before):
        """Other engines animate one shared card, so wait until it rests."""
        has_moved = self.until("(before) => GuidedAudit.place() !== before", before)
        if has_moved and not self.is_bundled and self.js("place"):
            self.js("settle")
        return bool(has_moved)

    def find_early(self, index):
        """Is the control of a later practice already inside this highlight?"""
        for later in self.steps[index + 1:]:
            press = next((a["click"] for a in reversed(later.get("do", [])) if "click" in a), None)
            if not press:
                continue
            control = self.page.locator(press).first
            if {"click": press} not in self.steps[index].get("do", []) and control.count() and control.evaluate("(el, step) => GuidedAudit.isInTarget(el, step)", self.steps[index]):
                self.early.append((self.steps[index], later))
            return

    def act_early(self, step, later):
        """People do not wait for the right card. The tour has to follow."""
        if not self.open() or not self.walk(is_checked=False, stop=step):
            return
        before = self.js("place")
        if not self.attempt(step["id"], "early-action", step.get("do", []) + later["do"]):
            return
        self.checks += 1
        moved = "(before) => { const now = GuidedAudit.place(); return now !== before && !/\\|(waiting|missing)\\|/.test(now) || !now }"
        if not self.until(moved, before, 3):
            self.note(step["id"], "early-action", f'doing "{later["id"]}" already on this step left the tour behind: ' + " ".join(self.js("place").split()))

    def cancel(self, step):
        """Press the form's own Cancel. The card must not go on talking about a form that is gone."""
        if not self.open() or not self.walk(is_checked=False, stop=step):
            return False
        button = self.page.locator(f"{step['target']} >> visible=true").locator("button, [role=button]").filter(has_text=CANCEL)
        if step.get("isPart") or not button.count():
            button = self.page.locator("form:visible, dialog[open]").locator("button, [role=button]").filter(has_text=CANCEL)
        if not button.count():
            return False
        before = self.js("place")
        button.first.click(timeout=3000)
        self.page.wait_for_timeout(1300)
        self.checks += 1
        self.did.append("cancelled the form")
        is_gone = not self.page.locator(f"{step['target']} >> visible=true").count()
        if is_gone and self.js("place") == before:
            self.note(step["id"], "after-cancel", "the form closed, and the card still explains it")
        return True

    def escape_menu(self, step):
        """With a menu open, Escape closes the menu and leaves the tour."""
        if not self.open() or not self.walk(is_checked=False, stop=step):
            return
        opener = f"{step['target']}[aria-haspopup][aria-expanded=false]"
        if not self.page.locator(opener).count() or not self.attempt(step["id"], "escape-order", [{"click": opener}]):
            return
        self.page.wait_for_timeout(200)
        is_open = self.page.locator(f"{step['target']}[aria-expanded=true]").count()
        if not is_open or not self.js("place"):
            return
        self.page.keyboard.press("Escape")
        self.page.wait_for_timeout(250)
        self.checks += 1
        self.did.append("Escape on an open menu")
        if self.page.locator(f"{step['target']}[aria-expanded=true]").count() or not self.js("place"):
            self.note(step["id"], "escape-order", "Escape closed the tour, or left the menu open")

    def calm(self):
        """Reduced motion is on in every checked run: nothing of the tour may move."""
        if not self.open() or not self.until("(id) => GuidedAudit.isReady(id)", self.steps[0]["id"]):
            return
        seen = self.js("motion")["moves"]
        if self.js("canPressNext") and len(self.steps) > 1:
            self.page.locator(self.js("selectors")["next"]).first.evaluate("(el) => el.click()")
            seen += self.js("motion")["moves"]
        self.checks += 1
        if seen:
            self.note("(motion)", "motion-calm", f"moves although the system asks for less motion: {', '.join(dict.fromkeys(seen))[:160]}")

    def hold_save(self, step, is_failing):
        """Answer the app's own save request badly, or late. Only a save that uses the network can be tested this way."""
        held = []

        def handle(route):
            if route.request.method in ("GET", "HEAD", "OPTIONS"):
                route.continue_()
            elif is_failing and not held:
                held.append(route)
                route.abort()
            elif not is_failing and not held:
                held.append(route)  # answered below
            else:
                route.continue_()

        if not self.open() or not self.walk(is_checked=False, stop=step):
            return
        self.page.route("**/*", handle)
        before = self.js("place")
        try:
            act(self.page, step["do"])
        except Exception:
            return
        self.page.wait_for_timeout(900)
        if not held:
            self.not_run.append("a failed save and a late save: this save makes no network request. Make the app's own save fail once, and watch the card")
            return
        self.checks += 1
        if is_failing:
            self.did.append("a failed save, then a good one")
            if self.js("place").split("|")[0] != before.split("|")[0]:
                self.note(step["id"], "failure-stays", "the save failed, and the guide went on")
                return
            if self.is_bundled and not self.page.locator('.gt-status[data-gt-tone="error"]').count():
                self.findings.append({"step": step["id"], "check": "failure-shown", "level": "warn", "detail": "the save failed, and the card says nothing", "fix": self.fixes["failure-shown"]})
            if self.attempt(step["id"], "practice-works", step["do"][-1:]) and not self.until("(before) => GuidedAudit.place().split('|')[0] !== before", before.split("|")[0], 5):
                self.note(step["id"], "failure-stays", "after the failed save, a good one did not move the guide on")
            return
        self.did.append("left during a slow save and started again")
        self.page.keyboard.press("Escape")
        self.page.wait_for_timeout(250)
        if self.js("place") or not self.open("(open again)"):
            held[0].continue_()
            return
        self.js("settle")
        again = self.js("place")
        held[0].continue_()
        self.page.wait_for_timeout(1500)
        now = self.js("place").split("|")[0]
        order = [s["id"] for s in self.steps]
        if self.is_bundled and now in order and again.split("|")[0] in order and order.index(now) > order.index(step["id"]):
            self.note(step["id"], "late-save", f'a save from before the restart moved the new guide from "{again.split("|")[0]}" to "{now}"')

    def motion(self):
        """The same tour with motion on: only cheap properties, and no late frames."""
        if not self.open() or not self.until("(id) => GuidedAudit.isReady(id)", self.steps[0]["id"]):
            return
        self.js("record", True)
        costly = self.js("motion")["costly"]
        for _ in self.steps[1:4]:
            if not self.js("canPressNext"):
                break
            self.page.locator(self.js("selectors")["next"]).first.evaluate("(el) => el.click()")
            costly += self.js("motion")["costly"]
            self.page.wait_for_timeout(450)
        seen = self.js("record", False)
        self.checks += 2
        if costly:
            self.findings.append({"step": "(motion)", "check": "motion-cheap", "level": "warn", "detail": f"animates layout: {', '.join(dict.fromkeys(costly))[:160]}", "fix": self.fixes["motion-cheap"]})
        if seen["count"] > 20 and seen["late"] > max(3, seen["count"] * 0.05):
            self.findings.append({"step": "(motion)", "check": "motion-smooth", "level": "warn", "detail": f"{seen['late']} of {seen['count']} frames were late, the worst took {seen['worst']} ms", "fix": self.fixes["motion-smooth"]})

    def finish(self):
        self.add(self.js("end", {"launcher": self.config.get("launcher")}))

    def leave_early(self, how):
        """Open the tour and leave from the first step."""
        if not self.open(f"(open, then {how})"):
            return
        self.js("settle")
        if how == "exit button" and len(self.steps) == 1 and not self.page.locator(self.js("selectors")["exit"]).first.is_visible():
            return  # one hint: its only button is the way out, and the walk presses it
        self.attempt(f"({how})", "exit-works", [{"press": "Escape"}] if how == "escape" else [{"click": self.js("selectors")["exit"]}])
        if self.closed(f"({how})"):
            self.finish()


def extra_walks(run, page_for):
    """What people really do, once, at the first size."""
    practices = [s for s in run.steps if s.get("isPractice") or s.get("do")]
    if practices and run.is_bundled and run.load(is_rtl=False):
        run.did.append("skipped every practice")
        if run.open() and run.walk(is_checked=False, is_skipping=True):
            pass
    for step in [s for s in practices if s.get("target")][:3]:
        if run.load(is_rtl=False) and run.cancel(step):
            break
    saves = [s for s in practices if s.get("expect") and s.get("do")][:1]
    for step, is_failing in [(s, f) for s in saves for f in (True, False)]:
        if run.load(is_rtl=False):
            run.hold_save(step, is_failing)
    menus = [s for s in run.steps if s.get("target") and run.page.locator(f"{s['target']}[aria-haspopup]").count()]
    for step in menus[:1]:
        if run.load(is_rtl=False):
            run.escape_menu(step)
    for step in [s for s in practices if s.get("target") and s["target"].count("form") == 0][:4]:
        if run.load(is_rtl=False) and run.popup(step):
            break
    if run.load(is_rtl=False):
        run.redraw()
    for step in practices[:2]:
        if run.load(is_rtl=False):
            run.other_item(step)
    for step in [s for s in practices if s.get("undo")][:1]:
        if run.load(is_rtl=False):
            run.undo(step)
    if run.load(is_rtl=False):
        run.calm()
    still = run.page
    run.page = page_for("no-preference")
    if run.load(is_rtl=False):
        run.motion()
    run.page = still


def audit(browser, config, address, shots, is_full):
    directions = ["ltr"] + (["rtl"] if config.get("rtl") else [])
    schemes = ["light"] + (["dark"] if config.get("dark") else [])
    results = []
    for width, height, direction, scheme in [(*size, d, s) for size in config.get("sizes", SIZES) for s in schemes for d in directions]:
        name = f"{width}x{height}-{direction}" + ("-dark" if scheme == "dark" else "")
        errors, contexts = [], []

        def page_for(motion):
            contexts.append(browser.new_context(viewport={"width": width, "height": height}, reduced_motion=motion, color_scheme=scheme,
                                                has_touch=width < 500, is_mobile=width < 500))
            page = contexts[-1].new_page()
            page.on("pageerror", lambda error, seen=errors: seen.append(str(error)))
            return page

        run = Run(page_for("reduce"), config, address, name, shots)
        run.is_first = not results
        if run.load(direction == "rtl"):
            if not results:
                run.opens_by_itself()
                run.leave_early("escape")
                run.leave_early("exit button")
            if run.open() and run.walk():
                run.finish()
                if not results:
                    run.did.append("started it again after finishing")
                    before = len(run.findings)
                    if run.open("(second run)"):
                        run.walk(is_checked=False, is_skipping=True)
                    for finding in run.findings[before:]:
                        if finding["check"] in ("step-opens", "next-works", "launcher-works", "tour-closes"):
                            finding.update(check="replay", detail=f"on a second run after finishing: {finding['detail']}", fix=run.fixes["replay"])
                    for step, later in run.early[:3]:
                        if run.load(is_rtl=False):
                            run.did.append(f"did {later['id']} early")
                            run.act_early(step, later)
                    if not has_failed([{"findings": run.findings}]):
                        extra_walks(run, page_for)
        for error in dict.fromkeys(errors[:5]):
            run.note("(page)", "no-script-errors", error[:220])
        results.append({"run": name, "checks": run.checks, "findings": run.findings, "not_run": run.not_run, "did": list(dict.fromkeys(run.did)),
                        "early": [f"{later['id']} on {step['id']}" for step, later in run.early],
                        **({"shots": run.pictures} if shots else {})})
        for context in contexts:
            context.close()
        if not is_full and has_failed(results):
            break
    return results


def has_failed(results):
    return any(f["level"] == "fail" for r in results for f in r["findings"])


def make_sheet(browser, results, shots):
    """Every step on one picture, one row per run, so one look covers them."""
    def picture(path):
        return f'<img src="data:image/png;base64,{base64.b64encode(path.read_bytes()).decode()}">'

    rows = "".join(f"<section><b>{r['run']}</b><div>{''.join(map(picture, r.pop('shots')))}</div></section>" for r in results)
    page = browser.new_page(viewport={"width": 1800, "height": 400})
    page.set_content("<style>body{display:flex;flex-wrap:wrap;gap:16px;font:16px sans-serif;background:#999}div{display:flex;gap:6px;margin-top:4px}"
                     f"img{{max-width:440px;max-height:420px}}</style>{rows}")
    page.screenshot(path=str(shots / "sheet.png"), full_page=True)
    page.close()


def print_text(results, has_rtl, total):
    told = set()
    for result in results:
        fails = [f for f in result["findings"] if f["level"] == "fail"]
        print(f"{'FAIL' if fails else 'PASS'}  {result['run']}  {result['checks']} checks, {len(fails)} failed")
        for finding in result["findings"][:25]:
            print(f"      {finding['level']}  {finding['step']}  {finding['check']}: {finding['detail']}")
            if finding.get("fix") and finding["check"] not in told:
                told.add(finding["check"])
                print(f"            fix: {finding['fix']}")
        if len(result["findings"]) > 25:
            print(f"      ... {len(result['findings']) - 25} more. Use --json for all.")
    if len(results) < total:
        print(f"STOPPED  Fix these first. {total - len(results)} more runs follow once this one passes, or use --all.")
    done = [r["run"].removesuffix("-ltr") for r in results if not any(f["level"] == "fail" for f in r["findings"])]
    if done:
        print(f"OBSERVED  every step walked with real input at {', '.join(done)}; left with Escape and the exit button" + "".join(f"; {what}" for what in results[0]["did"]))
    for text in dict.fromkeys(text for result in results for text in result["not_run"]):
        print(f"NOT RUN  {text}")
    if not has_rtl:
        print('NOT RUN  right-to-left. Add "rtl" to the config if the app supports it.')
    print("NOT RUN  screen reader speech, touch with a real soft keyboard, native popup closing. Check these by hand.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", nargs="?", help="JSON file that describes the tour, or - for stdin")
    parser.add_argument("--example", action="store_true", help="print an example config and stop")
    parser.add_argument("--shots", metavar="DIR", help="save one screenshot per step here, and all of them on one sheet.png")
    parser.add_argument("--all", action="store_true", help="run every size, direction and theme even when the first run fails")
    parser.add_argument("--json", metavar="FILE", help="write the full result to FILE, or - for stdout")
    add_source_options(parser)
    args = parser.parse_args()
    if args.example:
        print(json.dumps(EXAMPLE, indent=2))
        return 0
    try:
        if not args.config:
            raise BadInput("Give a config file. Create one with --example.")
        config = load_config(args.config)
        shots = Path(args.shots) if args.shots else None
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
        Error, sync_playwright = load_playwright()
        with app_address(config["url"], args.serve, args.run, args.app) as address, sync_playwright() as playwright:
            browser = open_browser(playwright, args.headed)
            try:
                results = audit(browser, config, address, shots, args.all)
                if shots:
                    make_sheet(browser, results, shots)
            except Error as error:
                raise BadInput(f"The page could not be audited: {str(error).splitlines()[0]}") from error
            finally:
                browser.close()
    except BadInput as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    except Exception as error:  # exit 1 means findings, so a crash must not look like one
        print(f"Error: the audit stopped unexpectedly: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    is_failing = has_failed(results)
    total = len(config.get("sizes", SIZES)) * (2 if config.get("rtl") else 1) * (2 if config.get("dark") else 1)
    report = json.dumps({"ok": not is_failing, "runs": results}, indent=2, ensure_ascii=False)
    if args.json and args.json != "-":
        Path(args.json).write_text(report + "\n", encoding="utf-8")
    print(report) if args.json == "-" else print_text(results, bool(config.get("rtl")), total)
    return 1 if is_failing else 0


if __name__ == "__main__":
    sys.exit(main())
