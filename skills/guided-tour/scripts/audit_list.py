#!/usr/bin/env python3
"""Prove a setup checklist or a what's-new list in a real browser, bundled or built by hand.

Checklist: states in words, a press ticks nothing, each item lands on its exact section, real work ticks it and removing
the work unticks it, it survives a reload, Hide is remembered and has a way back, also on a second device, waiting items name
who and the ways on, other roles see no dead button, a refusal names what is missing, and there is one clear finish.
What's new: closed until asked, a dot with words, read once, leaves with Escape.
A check that the config does not describe is listed as NOT RUN.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when Python runs isolated
sys.dont_write_bytecode = True  # leave no cache beside the skill
from guided_browser import BadInput, act, add_source_options, app_address, check_actions, load_playwright, open_browser

SIZES = [[1280, 800], [360, 640], [320, 568]]
EXAMPLE = {
    "kind": "checklist", "url": "http://localhost:3000/", "setup": [{"goto": "http://localhost:3000/in?as=owner"}, {"goto": "http://localhost:3000/"}],
    "list": ".gt-checklist", "hide": ".gt-list-hide", "back": [{"click": "#help"}], "accounts": True,
    "items": [
        {"id": "name", "row": "[data-gt-item=name]", "land": "#part-name", "do": [{"fill": ["#name", "Guide sample"]}, {"click": "#save-name"}]},
        {"id": "bed", "row": "[data-gt-item=bed]", "land": "#part-bed", "do": [{"fill": ["#bed", "Guide sample"]}, {"click": "#add-bed"}], "undo": [{"click": ".remove"}]},
        {"id": "water", "row": "[data-gt-item=water]", "waits": "Mona", "ways": 2, "do": [{"request": "http://localhost:3000/council"}]},
    ],
    "refusal": {"do": [{"click": "#open"}], "names": ["the garden name", "a bed"]},
    "other_role": {"setup": [{"goto": "http://localhost:3000/in?as=helper"}, {"goto": "http://localhost:3000/"}], "cannot": {"name": "Karim"}},
    "finish": "Ready to open", "finished": [{"click": "#open"}], "reset": [{"goto": "http://localhost:3000/reset"}], "rtl": [{"click": "#lang"}],
}
EPILOG = """config for a checklist (--example prints one):
  url, setup      the page, and actions before it, such as signing in
  list, hide, back   the list, its Hide button, and the actions that bring it back
  items           id, row (selector), and what you know of: land (exact section), do (real work), undo (removes it),
                  waits (who must act), ways (how many ways on the row offers, default 2)
  refusal         do: press the last action too early. names: what the app must then name
  other_role      setup, and cannot: {item id: whose it is}
  accounts        true when Hide must follow the person to another device
  finish, finished   the words when all is done, and actions that make the account live or closed
  reset           actions that put the test data back. Used before each part
  rtl, dark, sizes   as in audit_tour.py
config for what's new: kind "whatsnew", url, setup, launcher, dot (selector), panel (selector)
actions: click, fill, select, press, check, goto, wait, and request (loads an address without leaving the page)

exit codes: 0 all checks passed, 1 findings, 2 bad input or no browser"""
FIXES = {
    "list-shown": "Show it to someone who still needs it. Check root, when, and the hidden state.",
    "in-the-page": "Put the list in the page. A layer covers the work it asks for.",
    "state-in-words": "Write the state beside the icon: Done, Waiting, To do.",
    "press-ticks-nothing": "Read the app's state in status() or load(). Never tick from the press.",
    "lands-there": "Use landOn('#section', { open }) so that the exact section is open, in view, and its first field has the focus.",
    "ticks": "Refresh after the save. Read the same rule that the app uses.",
    "unticks": "Read the state each time. Do not store ticks.",
    "after-reload": "Keep nothing in memory only.",
    "hide-remembered": "Store it, and read it before showing.", "way-back": "Give one entry in Help that opens it again.",
    "other-device": "Keep the hidden state with the account: hidden: { get, set }.",
    "waiting-names-who": "Say who must act and since when, from the first visit.", "waiting-has-ways": "Offer both ways on, such as a reminder and another route.",
    "other-role": "Say whose item it is, and show no button, not even a gray one.",
    "refusal-names": "Name what is missing in the refusal, in the same words as the list.",
    "one-finish": "End with one clear sentence and the next action.", "gone-when-finished": "Finished, live, and paused accounts never see it: when().",
    "list-fits": "Let long words wrap. Set no fixed width.", "text-contrast": "Use a stronger text color: 4.5:1 for normal text.",
    "button-size": "At least 40 px high on phones.", "focus-kept": "Put the focus back into the list after drawing it again.",
    "works": "A person could not do this either. See what covers or hides it.", "no-script-errors": "Fix the error first.",
    "news-closed": "Open it only from a press.", "news-dot": "Show a dot with words for screen readers while something is unread.",
    "news-read": "Drop the dot when the list was opened, and remember it.", "news-leaves": "Escape closes it, and the focus goes back to its button.",
}
STATE_WORDS = re.compile(r"\b(done|complete[d]?|finished|waiting|pending|to do|not (?:yet|done|started)|missing|needed|open|for \w+)\b|تم|مكتمل|منتهي|في انتظار|بانتظار|لم يتم|مطلوب|باقي|fertig|offen|wartet|fait|terminé|en attente|à faire|hecho|pendiente|bitti|bekliyor", re.I)
LOOK = """(selector) => {
  const root = [...document.querySelectorAll(selector)].find((el) => el.getClientRects().length);
  if (!root) return null;
  const px = (color) => { const c = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true }); c.fillStyle = color; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data]; };
  const light = (c) => c.slice(0, 3).map((v) => v / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const back = (el) => { for (let n = el; n; n = n.parentElement) { const c = px(getComputedStyle(n).backgroundColor); if (c[3] === 255) return c; } return [255, 255, 255, 255]; };
  const pale = [...root.querySelectorAll('*')].filter((el) => el.getBoundingClientRect().width > 1 && el.checkVisibility() && [...el.childNodes].some((n) => n.nodeType === 3 && n.data.trim()))
    .map((el) => { const [a, b] = [light(px(getComputedStyle(el).color)), light(back(el))].sort((x, y) => y - x); return [el.textContent.trim().slice(0, 30), (a + 0.05) / (b + 0.05)]; }).filter(([, ratio]) => ratio < 4.5);
  const r = root.getBoundingClientRect();
  return { position: getComputedStyle(root).position, pale, wide: Math.max(root.scrollWidth - root.clientWidth, Math.round(r.right - innerWidth), Math.round(-r.left)),
    small: [...root.querySelectorAll('button, a[href]')].filter((b) => b.checkVisibility() && b.getBoundingClientRect().height < 35.5).map((b) => b.innerText.trim().slice(0, 30)) };
}"""
LANDED = """([section, row]) => {
  const active = document.activeElement;
  if (!active || active === document.body || active.closest(row)) return 'the focus did not go there';
  const box = section ? document.querySelector(section) : active;
  if (!box || !box.getClientRects().length) return `${section} is closed or not there`;
  if (section && !box.contains(active) && active !== box) return `the focus is outside ${section}`;
  const r = active.getBoundingClientRect();
  if (r.bottom < 1 || r.top > innerHeight - 1) return 'the focused place is off the screen';
  const hit = document.elementFromPoint(r.left + Math.min(r.width / 2, 40), Math.max(1, Math.min(innerHeight - 1, r.top + Math.min(r.height / 2, 20))));
  return hit && (active.contains(hit) || hit.contains(active)) ? '' : 'something covers it, such as a sticky bar';
}"""


class Walk:
    def __init__(self, browser, config, base, size=(1280, 800), scheme="light"):
        self.browser, self.config, self.base, self.size, self.scheme = browser, config, base, size, scheme
        self.findings, self.not_run, self.seen, self.checks, self.contexts = [], [], [], 0, []
        self.page = self.device()

    def device(self):
        """A fresh browser: nothing remembered on this machine."""
        narrow = self.size[0] < 500
        self.contexts.append(self.browser.new_context(viewport={"width": self.size[0], "height": self.size[1]}, reduced_motion="reduce", color_scheme=self.scheme, has_touch=narrow, is_mobile=narrow))
        page = self.contexts[-1].new_page()
        page.on("pageerror", lambda error: self.test(False, "(page)", "no-script-errors", str(error)[:200]))
        return page

    def close(self):
        for context in self.contexts:
            context.close()

    def test(self, is_ok, where, check, detail, level="fail"):
        self.checks += 1
        if not is_ok:
            self.findings.append({"step": where, "check": check, "level": level, "detail": detail, "fix": FIXES[check]})
        return is_ok

    def do(self, actions, where, page=None):
        page = page or self.page
        for action in actions or []:
            try:
                if "request" in action:
                    page.request.get(action["request"])
                else:
                    act(page, [action])
            except Exception as error:
                self.test(False, where, "works", " ".join(str(error).split())[:200])
                return False
        return True

    def go(self, page=None, setup=None):
        page = page or self.page
        setup = self.config.get("setup") if setup is None else setup
        self.do(setup, "(setup)", page)
        if not setup or not any("goto" in a for a in setup):
            page.goto(self.base)
        page.wait_for_timeout(500)

    def reset(self):
        if self.config.get("reset"):
            self.do(self.config["reset"], "(reset)")

    def sees(self, selector, page=None, seconds=2):
        try:
            (page or self.page).locator(f"{selector} >> visible=true").first.wait_for(timeout=seconds * 1000)
            return True
        except Exception:
            return False

    def row(self, item, page=None):
        return (page or self.page).locator(item["row"]).first

    def sign(self, item):
        """How this row looks to eye and ear. A tick must change it."""
        try:
            return self.row(item).evaluate("(el) => [el.dataset.state, el.innerText, el.className, el.getAttribute('aria-checked'), [...el.querySelectorAll('[aria-label], input')].map((n) => `${n.getAttribute('aria-label')}${n.checked}`)].join('|')")
        except Exception:
            return ""

    def changes(self, item, old, seconds=4):
        for _ in range(int(seconds * 10)):
            if self.sign(item) != old:
                return True
            self.page.wait_for_timeout(100)
        return False


def look_at(walk, where):
    look = walk.page.evaluate(LOOK, walk.config["list"])
    if not look:
        return
    walk.test(look["position"] not in ("fixed", "absolute"), where, "in-the-page", "the list floats over the page", "warn")
    walk.test(look["wide"] <= 1, where, "list-fits", f"it is {look['wide']}px too wide")
    for text, ratio in look["pale"][:3]:
        walk.test(False, where, "text-contrast", f'"{text}" is {ratio:.1f}:1')
    if walk.size[0] < 500:
        walk.test(not look["small"], where, "button-size", f"{', '.join(look['small'][:4])} under 36 px high on a phone")


def walk_checklist(walk):
    config, page = walk.config, walk.page
    items = config["items"]
    missing = lambda what, why: walk.not_run.append(f"{what}. Add {why} to the config")
    walk.reset()
    walk.go()
    if not walk.test(walk.sees(config["list"], seconds=4), "(first visit)", "list-shown", f"{config['list']} is not on the page"):
        return
    look_at(walk, "(first visit)")
    for item in items:  # everything that must be true before anybody did anything
        name, row = item["id"], walk.row(item)
        text = row.inner_text() if row.count() else ""
        walk.test(bool(STATE_WORDS.search(text)), name, "state-in-words", f'the row says "{" ".join(text.split())[:80]}" and its state only shows as a picture')
        if item.get("waits"):
            walk.test(str(item["waits"]).lower() in text.lower(), name, "waiting-names-who", f'the row does not name {item["waits"]} on the first visit')
            ways = row.locator("button:visible, a:visible").count()
            walk.test(ways >= item.get("ways", 2), name, "waiting-has-ways", f"the row offers {ways} ways on")
    if config.get("refusal"):
        if walk.do(config["refusal"]["do"], "(too early)"):
            page.wait_for_timeout(900)
            said = page.locator("body").inner_text().lower()
            outside = said.replace((page.locator(config["list"]).first.inner_text() if walk.sees(config["list"]) else "").lower(), "")
            for name in config["refusal"]["names"]:
                walk.test(name.lower() in outside, "(too early)", "refusal-names", f'the refusal does not name "{name}"')
            walk.seen.append("a refused last action")
    else:
        missing("a refused last action", '"refusal"')
    walk.go()
    for item in items:
        work_on(walk, item, missing)
    finish(walk, missing)


def work_on(walk, item, missing):
    page, name = walk.page, item["id"]
    if not walk.sees(item["row"]):
        walk.test(False, name, "list-shown", f"{item['row']} is not on the page")
        return
    if not item.get("waits"):
        old = walk.sign(item)
        button = walk.row(item).locator("button:visible, a:visible").first
        if button.count() or walk.row(item).evaluate("(el) => el.matches('button, a')"):
            address = page.url
            (button if button.count() else walk.row(item)).click()
            page.wait_for_timeout(900)
            fault = page.evaluate(LANDED, [item.get("land"), item["row"]])
            walk.test(not fault, name, "lands-there", fault)
            if page.url.split("#")[0] == address.split("#")[0] or walk.sees(item["row"], seconds=1):
                walk.test(walk.sign(item) == old, name, "press-ticks-nothing", "the row changed from the press alone")
            else:
                walk.go()
        else:
            walk.test(False, name, "lands-there", "the row has nothing to press")
        if not item.get("land"):
            missing(f'the exact section of "{name}"', '"land"')
    if not item.get("do"):
        missing(f'the real work of "{name}"', '"do"')
        return
    old = walk.sign(item)
    if not walk.do(item["do"], name):
        return
    if not walk.changes(item, old, 4 if not item.get("waits") else 1):
        page.evaluate("window.dispatchEvent(new Event('focus'))")  # somebody else acted: the person comes back to the tab
        if not walk.changes(item, old, 2):
            walk.go()
            walk.test(False, name, "ticks", "the work was done, and the row changed only after a reload" if walk.sign(item) != old else "the work was done, and the row did not change")
            return
    walk.seen.append(f"{name} ticked by itself")
    walk.test(page.evaluate("document.activeElement !== null"), name, "focus-kept", "the focus was lost")
    done = walk.sign(item)
    if item.get("undo"):
        if walk.do(item["undo"], name):
            walk.test(walk.changes(item, done), name, "unticks", "the work was removed, and the row still says done")
            walk.seen.append(f"{name} unticked after removing the work")
            walk.do(item["do"], name)
            walk.changes(item, old, 3)
    else:
        missing(f'removing the work of "{name}"', '"undo"')


def finish(walk, missing):
    config, page = walk.config, walk.page
    everything = all(item.get("do") for item in config["items"])
    if everything and config.get("finish"):
        page.wait_for_timeout(500)
        walk.test(page.locator("body").inner_text().lower().count(config["finish"].lower()) == 1, "(all done)", "one-finish", f'"{config["finish"]}" is not there exactly once')
        walk.go()
        walk.test(not walk.sees(config["list"], seconds=1), "(all done)", "gone-when-finished", "everything is done, and the list is still there on the next visit")
        walk.seen.append("the finish, and no list on the next visit")
    else:
        missing("the finish", '"finish", and "do" for every item')
    if config.get("finished"):
        walk.do(config["finished"], "(live account)")
        page.wait_for_timeout(600)
        walk.go()
        walk.test(not walk.sees(config["list"], seconds=1), "(live account)", "gone-when-finished", "a live or closed account still sees the list")
    else:
        missing("a finished, live, or paused account", '"finished"')
    if config.get("hide") and config.get("back") and config.get("reset"):
        walk.reset()
        walk.go()
        if walk.sees(config["list"]) and walk.do([{"click": config["hide"]}], "(hide)"):
            page.wait_for_timeout(500)
            walk.go()
            walk.test(not walk.sees(config["list"], seconds=1), "(hide)", "hide-remembered", "it is back after a reload")
            if config.get("accounts"):
                other = walk.device()
                walk.go(other)
                walk.test(not walk.sees(config["list"], other, 1), "(second device)", "other-device", "it was hidden on one device and shows on another")
                walk.seen.append("Hide on a second device")
            else:
                missing("Hide on a second device", '"accounts": true, if the app has accounts')
            walk.do(config["back"], "(way back)")
            walk.test(walk.sees(config["list"]), "(way back)", "way-back", "nothing brings the hidden list back")
            walk.seen.append("Hide, reload, and the way back")
    else:
        missing("Hide and the way back", '"hide", "back", and "reset"')
    role = config.get("other_role")
    if role and config.get("reset"):
        walk.reset()
        other = walk.device()
        walk.go(other, role["setup"])
        for item in [i for i in config["items"] if i["id"] in role["cannot"]]:
            row = walk.row(item, other)
            if not row.count():
                continue
            owner = role["cannot"][item["id"]]
            walk.test(row.locator("button, a[href]").count() == 0, f"{item['id']} (other role)", "other-role", "somebody who may not do this still has a button")
            walk.test(owner.lower() in row.inner_text().lower(), f"{item['id']} (other role)", "other-role", f"the row does not say that it is for {owner}")
        walk.seen.append("another role")
    else:
        missing("another role", '"other_role" and "reset", if the app has roles')


def walk_news(walk):
    config, page = walk.config, walk.page
    walk.go()
    walk.test(not walk.sees(config["panel"], seconds=1), "(first visit)", "news-closed", "it opened by itself")
    walk.test(walk.sees(config["dot"], seconds=1) and bool(page.locator(config["launcher"]).first.evaluate("(el) => /\\d|new|جديد|neu|nouveau|nuevo|yeni/i.test(`${el.textContent}${el.getAttribute('aria-label')}`)")),
              "(first visit)", "news-dot", "no dot, or a dot without words")
    if not walk.do([{"click": config["launcher"]}], "(open)"):
        return
    walk.test(walk.sees(config["panel"]), "(open)", "list-shown", "a press on the launcher does not open it")
    walk.config = {**config, "list": config["panel"]}
    look = page.evaluate(LOOK, config["panel"])
    if look:
        walk.test(look["wide"] <= 1, "(open)", "list-fits", f"it is {look['wide']}px too wide")
        for text, ratio in look["pale"][:3]:
            walk.test(False, "(open)", "text-contrast", f'"{text}" is {ratio:.1f}:1')
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    walk.test(not walk.sees(config["panel"], seconds=1) and page.locator(config["launcher"]).first.evaluate("(el) => el === document.activeElement || el.contains(document.activeElement)"),
              "(leave)", "news-leaves", "Escape did not close it, or the focus went elsewhere")
    walk.go()
    walk.test(not walk.sees(config["dot"], seconds=1), "(next visit)", "news-read", "the dot is back after it was read")
    walk.seen.append("opened, left with Escape, and read once")


def load(path):
    try:
        config = json.loads(sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8"))
    except OSError as error:
        raise BadInput(f"Cannot read {path}: {error.strerror}. Create one with --example.") from error
    except json.JSONDecodeError as error:
        raise BadInput(f"{path} is not valid JSON: line {error.lineno}, {error.msg}.") from error
    needs = {"checklist": ("url", "list", "items"), "whatsnew": ("url", "launcher", "dot", "panel")}.get(config.get("kind") if isinstance(config, dict) else None)
    if not needs:
        raise BadInput('"kind" must be checklist or whatsnew. See --example.')
    if [key for key in needs if not config.get(key)]:
        raise BadInput(f"The config needs: {', '.join(key for key in needs if not config.get(key))}. See --example.")
    if any(not isinstance(item, dict) or not item.get("id") or not item.get("row") for item in config.get("items", [])):
        raise BadInput('Each item needs "id" and "row". See --example.')
    groups = [config.get(key) or [] for key in ("setup", "back", "finished", "reset")] + [i.get(k) or [] for i in config.get("items", []) for k in ("do", "undo")]
    for group in groups + [(config.get("refusal") or {}).get("do", []), (config.get("other_role") or {}).get("setup", [])]:
        check_actions([action for action in group if not (isinstance(action, dict) and list(action) == ["request"])])
    return config


def audit(browser, config, base, shots):
    results = []
    first = Walk(browser, config, base)
    (walk_checklist if config["kind"] == "checklist" else walk_news)(first)
    results.append(("the whole walk at 1280x800", first))
    schemes = ["light"] + (["dark"] if config.get("dark") else [])
    for size, scheme, is_rtl in [(size, scheme, rtl) for size in config.get("sizes", SIZES) for scheme in schemes for rtl in ([False, True] if config.get("rtl") else [False])]:
        walk = Walk(browser, config, base, size, scheme)
        walk.reset()
        walk.go()
        if is_rtl:
            walk.page.evaluate("document.documentElement.dir = 'rtl'") if config["rtl"] == "force" else walk.do(config["rtl"], "(rtl)")
        name = f"{size[0]}x{size[1]}{'-rtl' if is_rtl else ''}{'-dark' if scheme == 'dark' else ''}"
        if config["kind"] == "whatsnew":
            walk.do([{"click": config["launcher"]}], "(open)")
            walk.config = {**config, "list": config["panel"]}
            walk.page.wait_for_timeout(300)
        if walk.test(walk.sees(walk.config["list"]), "(shown)", "list-shown", "it is not on the page") and config["kind"] == "checklist":
            look_at(walk, "(look)")
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            walk.page.screenshot(path=str(shots / f"{name}.png"))
        results.append((name, walk))
    return results


def report(results):
    told = set()
    for name, walk in results:
        fails = [f for f in walk.findings if f["level"] == "fail"]
        print(f"{'FAIL' if fails else 'PASS'}  {name}  {walk.checks} checks, {len(fails)} failed")
        for one in walk.findings[:25]:
            print(f"      {one['level']}  {one['step']}  {one['check']}: {one['detail']}")
            if one["check"] not in told:
                told.add(one["check"])
                print(f"            fix: {one['fix']}")
    seen = list(dict.fromkeys(results[0][1].seen))
    print(f"OBSERVED  {'; '.join(seen) or 'nothing passed'}. Looked at {', '.join(name for name, _ in results[1:])}")
    for text in dict.fromkeys(results[0][1].not_run):
        print(f"NOT RUN  {text}")
    print("NOT RUN  screen reader speech, real phones. Text on the page that says the opposite of the list is for you to read.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", nargs="?", help="JSON file, or - for stdin")
    parser.add_argument("--example", action="store_true", help="print an example config and stop")
    parser.add_argument("--shots", metavar="DIR", help="save one picture for each size here")
    parser.add_argument("--json", metavar="FILE", help="write the result to FILE, or - for stdout")
    add_source_options(parser)
    args = parser.parse_args()
    if args.example:
        print(json.dumps(EXAMPLE, indent=2))
        return 0
    try:
        if not args.config:
            raise BadInput("Give a config file. Create one with --example.")
        config = load(args.config)
        Error, sync_playwright = load_playwright()
        with app_address(config["url"], args.serve, args.run, args.app) as base, sync_playwright() as playwright:
            browser = open_browser(playwright, args.headed)
            try:
                results = audit(browser, config, base, Path(args.shots) if args.shots else None)
            except Error as error:
                raise BadInput(f"The page could not be checked: {str(error).splitlines()[0]}") from error
            finally:
                browser.close()
    except BadInput as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    is_failing = any(f["level"] == "fail" for _, walk in results for f in walk.findings)
    if args.json:
        text = json.dumps({"ok": not is_failing, "runs": [{"run": name, "checks": w.checks, "findings": w.findings, "seen": w.seen, "not_run": w.not_run} for name, w in results]}, indent=2, ensure_ascii=False)
        print(text) if args.json == "-" else Path(args.json).write_text(text + "\n", encoding="utf-8")
    if args.json != "-":
        report(results)
    return 1 if is_failing else 0


if __name__ == "__main__":
    sys.exit(main())
