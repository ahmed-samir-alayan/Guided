#!/usr/bin/env python3
"""Exercise write failures on disposable, isolated loopback fixtures only.

python scripts/fault.py http://127.0.0.1:8800/ --fixture --out faults.json
Use --open to reveal a form or --submit with repeated --fill selector=value
for one specific action. See references/faults.md for evidence and limits.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
import re
import sys
from time import monotonic
from urllib.parse import urlsplit

from playwright.sync_api import Error, sync_playwright
from browser_support import launch

MODES = ("http500", "offline", "slow")
MAX_FORMS, MAX_FIELDS = 8, 24
FIELD = "input, textarea, select"
BUTTON = "button:not([type]), button[type=submit], input[type=submit]"
SAMPLE = {"email": "test@example.com", "tel": "01000000000", "number": "2", "date": "2027-01-15",
          "time": "10:00", "url": "https://example.com", "password": "Test-pass-123",
          "datetime-local": "2027-01-15T10:00", "month": "2027-01", "week": "2027-W02"}
TELEMETRY = re.compile(r"(?:^|[/_.-])(?:analytics|telemetry|metrics|track|tracking|beacon|collect|pixel|sentry)(?:$|[/_.-])", re.I)
SUCCESS = re.compile(r"\b(saved|success(?:ful(?:ly)?)?|sent|created|confirmed|submitted|updated|completed|thank you)\b|بنجاح|تم (ال)?(حفظ|حجز|إرسال|ارسال|إضافة|تسجيل|تحديث)", re.I)
ERROR = re.compile(r"\b(not|never|couldn.t|can.t|cannot|unable|unsuccessful|unsaved|offline|denied|invalid|retry|try again|timeout|timed out|disconnected)\b|n['’]t\b|\b(?:fail|error|reject)\w*|لم |لن |تعذ|فشل|خطأ|حاول|غير ناجح|لا يمكن", re.I)
PENDING = re.compile(r"\b(saving|adding|sending|creating|updating|submitting|processing|working|loading|pending|please wait)\b|جار[يٍ]? |انتظر|…|\.\.\.", re.I)


def origin(url):
    u = urlsplit(url)
    if (u.scheme not in ("http", "https") or u.hostname not in ("127.0.0.1", "localhost", "::1")
            or u.username is not None or any(c in url for c in "\r\n\t\\")):
        raise ValueError("expected HTTP(S) on localhost, 127.0.0.1 or [::1] without credentials")
    return u.scheme, u.hostname, u.port or (80 if u.scheme == "http" else 443)


class Traffic:
    """Never forward writes. Distinguish setup and each attempted press."""
    def __init__(self, args, mode):
        self.origin = origin(args.url)
        self.endpoint = args.endpoint
        self.mode = mode
        self.phase = 0
        self.setup = set()
        self.writes = []
        self.ignored = []
        self.held = []
        self.blocked = set()

    def route(self, route):
        req = route.request
        try:
            try:
                local = origin(req.url) == self.origin
            except ValueError:
                local = False
            if not local:
                self.blocked.add("cross-origin request")
                return route.abort()
            path = urlsplit(req.url).path
            if req.method in ("GET", "HEAD"):
                if self.phase and req.is_navigation_request():
                    self.blocked.add("navigation after press")
                    return route.abort()
                # continue_ can follow a redirect outside the fixture without a second route callback.
                response = route.fetch(max_redirects=0, timeout=3500)
                if 300 <= response.status < 400 and "location" in response.headers:
                    self.blocked.add("redirect")
                    return route.abort()
                return route.fulfill(response=response)
            if req.method == "OPTIONS":
                return route.fulfill(status=204)
            key = f"{req.method} {path}"
            if not self.phase:
                self.setup.add(key)
                return route.fulfill(status=200, json={})
            excluded = (path != self.endpoint if self.endpoint else
                        TELEMETRY.search(path) or key in self.setup or req.resource_type == "ping")
            if len(self.writes) + len(self.ignored) >= 64:
                self.blocked.add("excessive traffic")
                return route.abort()
            if excluded:
                self.ignored.append(key)
                return route.fulfill(status=200, json={})
            self.writes.append((self.phase, key))
            if self.mode == "slow":
                self.held.append(route)
            elif self.mode == "offline":
                route.abort("internetdisconnected")
            else:
                route.fulfill(status=500, json={})
        except Error:
            self.blocked.add("interception failed or request cancelled")
            try:
                route.abort()
            except Error:
                pass


@contextmanager
def fixture(browser, args, mode):
    context = browser.new_context(storage_state=args.state, service_workers="block",
                                  viewport={"width": args.width, "height": 800})
    try:
        traffic = Traffic(args, mode)
        context.set_default_timeout(1800)
        context.route("**/*", traffic.route)
        context.route_web_socket("**/*", lambda ws: traffic.blocked.add("WebSocket"))
        dialogs = []
        context.on("dialog", lambda d: (dialogs.append(d.message[:180]), d.dismiss()))
        page = context.new_page()
        response = page.goto(args.url, timeout=6000, wait_until="domcontentloaded")
        if not response or not response.ok:
            raise ValueError("fixture did not load successfully")
        if args.open:
            page.locator(args.open).first.click()
        page.wait_for_timeout(200)
        dialogs.clear()
        try:
            yield page, traffic, dialogs
        finally:
            # Release exactly the held batch even on a partial or ambiguous run.
            traffic.phase = 0
            for route in traffic.held:
                try:
                    route.fulfill(status=200, json={})
                except Error:
                    pass  # The page may have cancelled the request.
    finally:
        context.close()


def discover(browser, args):
    if args.submit:
        return [(0, None)]
    with fixture(browser, args, "discover") as (page, _, __):
        return page.locator("form").evaluate_all("""(forms,button) => forms.flatMap((f,i) =>
          !['get','dialog'].includes((f.getAttribute('method')||'').toLowerCase()) &&
          f.getAttribute('role') !== 'search' && f.checkVisibility() &&
          [...f.querySelectorAll(button)].some(b=>b.checkVisibility()) ? [[i, f.id]] : [])""", BUTTON)


# Re-resolve locators on each read. A detached handle cannot show that a new
# empty copy replaced the filled field. Compare values in memory only.
FIELD_STATE = """els => els.length!==1 ? null : (e => [
  [e.id,e.name,e.type], e.type==='checkbox'||e.type==='radio' ? e.checked :
  e.multiple && e.options ? [...e.selectedOptions].map(o=>o.value) : e.value
])(els[0])"""


def prepare(page, args, index, form_id):
    fields = []
    if args.submit:
        btn = page.locator(args.submit).first
        for pair in args.fill:
            # Keep equals signs inside CSS attribute selectors and field values.
            sel, value = re.split(r"=(?![^\[\]]*\])", pair, maxsplit=1)
            el = page.locator(sel)
            el.fill(value)
            fields.append(el)
    else:
        form = (page.locator("form[id=" + json.dumps(form_id, ensure_ascii=False) + "]")
                if form_id else page.locator("form").nth(index))
        btn = form.locator(BUTTON).filter(visible=True).first
        controls = form.locator(FIELD)
        if controls.count() > MAX_FIELDS:
            raise ValueError("too many fields, target a specific flow with --submit and --fill")
        for el in controls.all():
            if not el.is_visible() or not el.is_editable():
                continue
            kind, required = el.evaluate("e=>[e.type,e.required]")
            if kind in ("button", "submit", "reset", "image", "file", "color", "range"):
                continue
            if kind.startswith("select"):
                choice = el.evaluate("""e=>[...e.options].find(o=>!o.disabled && o.value &&
                    !o.selected)?.index""")
                if choice is not None:
                    el.select_option(index=choice)
            elif kind in ("checkbox", "radio"):
                if required:
                    el.check()
            else:
                el.fill(SAMPLE.get(kind, "Test"))
            fields.append(el)
    page.wait_for_timeout(180)
    return btn, [(el, el.evaluate_all(FIELD_STATE)) for el in fields]


# Ignore other forms and separate button state from changed message text.
SNAPSHOT = """buttons => {
  const b=buttons[0], f=b?.form || b?.closest('form');
  const progress='[aria-busy=true], [role=progressbar], progress';
  const visible=e=>e.checkVisibility({checkOpacity:true,visibilityProperty:true,opacityProperty:true}) && !!e.getClientRects().length;
  const lines=new Set(), walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  let seen=0;
  while(walker.nextNode() && lines.size<800 && ++seen<=5000) {
    const n=walker.currentNode, e=n.parentElement;
    if(!n.textContent.trim() || e.closest('script,style,button,textarea,select,nav') ||
       (e.closest('form') && e.closest('form')!==f) || !visible(e)) continue;
    let block=e;
    while(block.parentElement && getComputedStyle(block).display==='inline' &&
          !block.matches('[role=alert],[role=status],[aria-live]')) block=block.parentElement;
    const text=block.matches('body,form,main,section') ? n.textContent : block.innerText;
    for(const s of (text||'').split('\\n')) if(s.trim()) lines.add(s.trim().slice(0,180));
  }
  const busy=!!b && (b.disabled || !!b.closest('[aria-disabled=true],[aria-busy=true]') ||
    [...(f||b).querySelectorAll(progress)].some(visible));
  return {lines:[...lines], busy, truncated:seen>5000||lines.size>=800,
          button:b ? (b.innerText||b.value||b.ariaLabel||'').trim() : null};
}"""


def feedback(btn, before, dialogs):
    state = btn.evaluate_all(SNAPSHOT)
    changed = [t for t in state["lines"] if t not in before["lines"]]
    if state["button"] and state["button"] != before["button"]:
        changed.append(state["button"])
    return list(dict.fromkeys(changed + dialogs)), state


def check_values(fields, row):
    lost = unknown = 0
    for el, old in fields:
        new = el.evaluate_all(FIELD_STATE)
        if old is None or new is None or old[0] != new[0]:
            unknown += 1
        elif old[1] and old[1] != new[1]:
            lost += 1
    if lost:
        row["fail"].append(f"LOST-INPUT: {lost} field(s) cleared or changed after failure")
    if unknown:
        row["note"].append(f"{unknown} field(s) missing or identity changed, verify retention")
    row["fields"] = {"tracked": len(fields), "changed": lost, "unresolved": unknown}


def run(browser, args, target, mode, row, *, repeat=True):
    index, form_id = target
    fails, notes = row["fail"], row["note"]
    with fixture(browser, args, mode) as (page, traffic, dialogs):
        btn, fields = prepare(page, args, index, form_id)
        before = btn.evaluate_all(SNAPSHOT)
        if before["button"] is None or not btn.is_enabled():
            notes.append("submit control missing or disabled before press")
            return
        dialogs.clear()
        traffic.phase = 1
        try:
            btn.click(timeout=1300)
            row["press"] = "pointer"
        except Error as exc:
            if "intercepts pointer" not in str(exc):
                raise
            fails.append("BLOCKED: another element intercepts the pointer")
            btn.press("Enter")
            row["press"] = "keyboard fallback"
        page.wait_for_timeout(300)
        early, state = feedback(btn, before, dialogs)
        first = Counter(key for phase, key in traffic.writes if phase == 1)
        if mode == "slow" and first:
            row["pending"] = {"text": early[:5], "busy": state["busy"]}
            row["second_press"] = False
            if repeat and state["button"] is not None and btn.is_enabled():
                try:
                    traffic.phase = 2
                    if row["press"] == "keyboard fallback":
                        btn.press("Enter", timeout=550)
                    else:
                        btn.click(timeout=550)
                    row["second_press"] = True
                except Error:
                    notes.append("repeat press could not be exercised")
            page.wait_for_timeout(650)
        else:
            page.wait_for_timeout(550)
        end, final = feedback(btn, before, dialogs)
        writes = list(traffic.writes)
        row.update(early_text=early[:5], new_text=end[:5], dialogs=dialogs[:3], writes=[k for _, k in writes[:8]],
                   ignored=sorted(set(traffic.ignored))[:5], write_count=len(writes))
        if traffic.blocked:
            notes.append("blocked: " + ", ".join(sorted(traffic.blocked)))
        if any(snapshot["truncated"] for snapshot in (before, state, final)):
            notes.append("incomplete text scan")
            return
        if not writes:
            notes.append("no attributable write (validation, storage, navigation or background activity)")
            return
        if len(set(k for _, k in writes)) > 1:
            notes.append("multiple write targets, isolate one with --endpoint")
            return
        evidence = list(dict.fromkeys(early + end))
        success = next((s for s in evidence if SUCCESS.search(s) and not ERROR.search(s)), None)
        if mode == "slow":
            if not first:
                notes.append("late request, pending and repeat press not verified")
                return
            if success:
                fails.append(f"EARLY-SUCCESS: {success[:90]!r} while pending")
            if state["button"] is None:
                notes.append("submit control disappeared, verify pending feedback and repeat action")
            elif not state["busy"] and not any(PENDING.search(s) for s in early):
                fails.append("NO-PENDING: no busy state or pending message at 300 ms")
            second = Counter(key for phase, key in writes if phase == 2)
            row["writes_by_window"] = [sum(first.values()), sum(second.values())]
            if row["second_press"] and first.keys() & second.keys():
                row["repeat_candidate"] = True
            elif len(writes) > 1:
                notes.append("multiple requests without a confirmed repeat press, inspect retries")
        else:
            if success:
                fails.append(f"FALSE-SUCCESS: {success[:90]!r} although the write failed")
            elif not any(ERROR.search(s) for s in evidence):
                if any(not PENDING.search(s) for s in evidence):
                    notes.append("unrecognized feedback, verify failure messaging")
                else:
                    fails.append("SILENT-FAILURE: no failure message observed")
            if final["busy"]:
                notes.append("still busy after failure, verify recovery")
            check_values(fields, row)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--fixture", action="store_true", required=True,
                    help="confirm isolated disposable local fixture with no real effects")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--modes", nargs="+", default=list(MODES))
    ap.add_argument("--endpoint", help="exact local pathname of intended write")
    ap.add_argument("--fill", action="append", default=[])
    ap.add_argument("--submit")
    ap.add_argument("--open")
    ap.add_argument("--state")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    try:
        origin(args.url)
    except ValueError as exc:
        ap.error(str(exc))
    modes = list(dict.fromkeys(",".join(args.modes).split(",")))
    if set(modes) - set(MODES):
        ap.error("choose modes from " + ", ".join(MODES))
    if not 240 <= args.width <= 4096:
        ap.error("width must be 240–4096")
    if args.endpoint and not args.endpoint.startswith("/"):
        ap.error("endpoint must be a pathname such as /api/orders")
    if args.fill and (not args.submit or len(args.fill) > MAX_FIELDS or
                      any("=" not in pair for pair in args.fill)):
        ap.error(f"use --submit and at most {MAX_FIELDS} --fill selector=value pairs")
    results = []

    def record(index=None, mode="discovery", note=None):
        row = dict(form=index, mode=mode, width=args.width, fail=[], note=[note] if note else [])
        if args.endpoint:
            row["endpoint"] = args.endpoint
        results.append(row)
        return row

    try:
        with sync_playwright() as p:
            browser = launch(p)
            deadline = monotonic() + 90
            targets = discover(browser, args)
            if not targets:
                record(note="no testable forms, try --open or --submit")
            if len(targets) > MAX_FORMS:
                record(note=f"stopped at {MAX_FORMS} forms, target remaining actions explicitly")
            for target in targets[:MAX_FORMS]:
                for mode in modes:
                    row = record(target[0], mode)
                    row["target"] = args.submit or target[1] or f"form[{target[0]}]"
                    if monotonic() >= deadline:
                        row["note"].append("90 second run budget reached before case")
                        continue
                    try:
                        run(browser, args, target, mode, row)
                        if row.pop("repeat_candidate",False):
                            control = {"note":[], "fail":[]}
                            run(browser, args, target, mode, control, repeat=False)
                            row["single_press_control"] = control.get("write_count")
                            if (control.get("write_count")==1 and not control["note"] and
                                    control["writes"]==row["writes"][:1] and control.get("press")==row.get("press")):
                                row["fail"].append("DUPLICATE: repeated request after second press, one in single-press control")
                            else:
                                row["note"].append("repeat not isolated from retries or background traffic")
                    except (Error, ValueError, AttributeError) as exc:
                        row["note"].append("incomplete: " + str(exc).splitlines()[0][:160])
            browser.close()
    except (Error, ValueError, OSError, AttributeError) as exc:
        record(note="could not run: " + str(exc).splitlines()[0][:160])
    for row in results:
        row["status"] = "FAIL" if row["fail"] else "UNVERIFIED" if row["note"] else "OBSERVED"
        detail = " | ".join(row["fail"] + row["note"])
        target = "page" if row["form"] is None else f"form{row['form']}"
        print(f"{target} {row['mode']:9s} {row['status']} {detail}".rstrip())
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if any(r["fail"] for r in results) else 2 if any(r["note"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
