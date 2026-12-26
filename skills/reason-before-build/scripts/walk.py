#!/usr/bin/env python3
# Made by Eng. Ahmed Samir. MIT License.
"""Walk a task in a real browser, as one person or as several, and look at each page.

Give an address to check one page at phone and desktop width. Give a steps file
to walk a task from its normal entry point: open, click, fill, and see, each
person in a separate session that stays open. It drives an installed Chrome,
Edge, or Chromium with no extra package. It opens only this computer or a local
file, unless --allow-host names a test host, and writes only to --out.
"""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse

sys.dont_write_bytecode = True

HELP = """
examples:
  python3 scripts/walk.py http://localhost:3000/claims
  python3 scripts/walk.py steps.json --out /tmp/shots

steps file:
  {"base": "http://localhost:3000", "width": 1280,
   "people": {"sara": {"session": {"desk.user": "sara"}}, "omar": {"cookies": {"sid": "test-omar"}}},
   "steps": [
     {"as": "sara", "open": "/"},
     {"click": "New claim"}, {"fill": "Amount", "with": "120"}, {"choose": "Type", "with": "Travel"}, {"click": "Send"},
     {"see": "Submitted"},
     {"as": "omar", "open": "/review"}, {"dialog": "accept", "with": "No receipt"}, {"click": "Decline", "in": "Taxi"}, {"gone": "Taxi"},
     {"as": "sara", "reload": true}, {"see": ["Declined", "No receipt"]}, {"not": "undefined"},
     {"check": [360, 1280]}, {"shot": "sara-result"}
   ]}
  people: headers, cookies, storage (localStorage), session (sessionStorage), and locale, each optional. storage takes text,
  so an older saved record can be planted as it was. Without "as", one visitor is used.
  Names are what a person reads: button text, a field's label, a link. "in" picks the row or card that holds a text.
  "css=..." works where a name does not. see, gone, and not wait up to --wait seconds. "dialog" answers the next browser prompt.
  "back": true, "reload": true, "press": "Enter", and "width": 360 also work. A page stays open while another person acts, so
  a stale screen can be tested. Clicks are real: a covered or disabled control fails.

exit codes: 0 every step passed, 1 a step or page check failed, 2 bad input or no browser
"""
LOCAL = re.compile(r"^(localhost|127(?:\.\d{1,3}){3}|::1|[\w-]+\.localhost)$", re.I)
VERBS = ("open", "click", "fill", "choose", "press", "see", "gone", "not", "check", "shot", "dialog", "back", "reload", "width")
BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
KEYS = {"Enter": (13, "\r"), "Escape": (27, ""), "Tab": (9, ""), "Space": (32, " "), "ArrowDown": (40, ""), "ArrowUp": (38, ""), "ArrowLeft": (37, ""), "ArrowRight": (39, ""), "Backspace": (8, "")}

FIND = r"""
(() => {
  const squash = (t) => (t || '').replace(/[\u200e\u200f\u2066-\u2069]/g, '').replace(/\s+/g, ' ').trim().toLowerCase()
  const drawn = (el) => { const b = el.getBoundingClientRect(); return b.width > 0 && b.height > 0 && (!el.checkVisibility || el.checkVisibility({ visibilityProperty: true })) }
  const labels = (el) => [el.getAttribute('aria-label'), ...(el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).map((id) => document.getElementById(id)?.textContent),
    ...[...(el.labels || [])].map((l) => l.textContent), el.placeholder, el.title, /^(submit|button|reset)$/.test(el.type || '') ? el.value : '',
    /^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName) ? el.name : el.innerText, ...[...el.querySelectorAll('img[alt]')].map((i) => i.alt)].map(squash).filter(Boolean)
  const CLICK = 'button,a,input[type=submit],input[type=button],input[type=checkbox],input[type=radio],summary,label,option,[role=button],[role=link],[role=tab],[role=menuitem],[role=option],[role=checkbox],[role=switch],[onclick]'
  const FIELD = 'input:not([type=hidden]):not([type=submit]):not([type=button]),select,textarea,[contenteditable=true],[role=textbox],[role=combobox]'
  window.__guided = {
    text: () => squash(document.body ? document.body.innerText : '') + ' ' + [...document.querySelectorAll('input,textarea')].filter(drawn).map((i) => squash(i.value)).join(' '),
    names: () => [...document.querySelectorAll(CLICK + ',' + FIELD)].filter(drawn).map((el) => labels(el)[0] || el.tagName.toLowerCase()).slice(0, 25),
    find: (want, kind, within) => {
      let pool
      if (want.startsWith('css=')) pool = [...document.querySelectorAll(want.slice(4))].filter(drawn)
      else {
        const name = squash(want), able = [...document.querySelectorAll(kind === 'field' ? FIELD : CLICK)].filter(drawn)
        pool = able.filter((el) => labels(el).includes(name))
        if (!pool.length) pool = able.filter((el) => labels(el).some((l) => l.includes(name)))
        if (!pool.length && kind !== 'field') pool = [...document.body.querySelectorAll('*')].filter((el) => drawn(el) && squash(el.innerText) === name)
        pool = pool.filter((el) => !pool.some((other) => other !== el && el.contains(other)))
      }
      if (within) {
        const mark = squash(within)
        const near = pool.map((el) => { let up = el, steps = 0; while (up && !squash(up.innerText).includes(mark)) { up = up.parentElement; steps++ } return [el, up ? steps : 999] }).filter((x) => x[1] < 999)
        const best = Math.min(...near.map((x) => x[1]))
        pool = near.filter((x) => x[1] === best).map((x) => x[0])
      }
      if (!pool.length) return { problem: 'not found' }
      if (pool.length > 1) return { problem: `${pool.length} controls have this name. Add "in" with a text from the right row` }
      const el = pool[0]
      if (el.disabled || el.getAttribute('aria-disabled') === 'true') return { problem: 'disabled' }
      el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' })
      const b = el.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2, top = document.elementFromPoint(x, y)
      if (top && top !== el && !el.contains(top) && !top.contains(el) && ![...(el.labels || [])].some((l) => l.contains(top)))
        return { problem: `covered by ${top.tagName.toLowerCase()}${top.id ? '#' + top.id : ''}${typeof top.className === 'string' && top.className ? '.' + top.className.trim().split(/\s+/)[0] : ''}` }
      window.__guidedLast = el
      return { x, y, tag: el.tagName, type: el.type || '' }
    },
    choose: (want) => {
      const el = window.__guidedLast, name = squash(want)
      if (el.tagName !== 'SELECT') return 'not a list. Click it, then click the option'
      const option = [...el.options].find((o) => squash(o.textContent) === name) || [...el.options].find((o) => squash(o.value) === name) || [...el.options].find((o) => squash(o.textContent).includes(name))
      if (!option) return `has no option ${want}. Options: ${[...el.options].map((o) => o.textContent.trim()).slice(0, 12).join(', ')}`
      el.value = option.value
      el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true }))
      return ''
    },
    clear: () => { const el = window.__guidedLast; el.focus(); if (el.select) el.select(); else document.getSelection().selectAllChildren(el) },
    set: (value) => { const el = window.__guidedLast
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, value)
      el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); return el.value }
  }
})()
"""


class BadInput(Exception):
    """The steps cannot be used, or there is no browser."""


class StepFailed(Exception):
    """The page did not do what the step says."""


# --- a small DevTools client --------------------------------------------------

class Socket:
    """Just enough of WebSocket for one local browser."""

    def __init__(self, address):
        url = urllib.parse.urlsplit(address)
        self.line = socket.create_connection((url.hostname, url.port), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode()
        self.line.sendall((f"GET {url.path} HTTP/1.1\r\nHost: {url.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.buffer = b""
        while b"\r\n\r\n" not in self.buffer:
            self.buffer += self._more()
        head, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise BadInput("the browser refused the control connection")

    def _more(self):
        data = self.line.recv(65536)
        if not data:
            raise BadInput("the browser closed the connection")
        return data

    def _take(self, size):
        while len(self.buffer) < size:
            self.buffer += self._more()
        out, self.buffer = self.buffer[:size], self.buffer[size:]
        return out

    def send(self, text, code=1):
        raw, mask = text if isinstance(text, bytes) else text.encode(), os.urandom(4)
        size = len(raw)
        head = bytes([0x80 | code]) + (bytes([0x80 | size]) if size < 126 else bytes([0xFE]) + struct.pack(">H", size) if size < 65536 else bytes([0xFF]) + struct.pack(">Q", size))
        stream = (mask * (size // 4 + 1))[:size]
        body = (int.from_bytes(raw, "big") ^ int.from_bytes(stream, "big")).to_bytes(size, "big") if size else b""
        self.line.sendall(head + mask + body)

    def receive(self, timeout):
        """One whole message, or None when nothing arrives in time."""
        parts = b""
        self.line.settimeout(max(timeout, 0.01))
        while True:
            try:
                while len(self.buffer) < 2:
                    self.buffer += self._more()
            except (TimeoutError, socket.timeout):
                return None
            self.line.settimeout(30)
            first, second = self._take(2)
            size = second & 0x7F
            size = struct.unpack(">H", self._take(2))[0] if size == 126 else struct.unpack(">Q", self._take(8))[0] if size == 127 else size
            body = self._take(size)
            if first & 0x0F == 9:
                self.send(body, 10)
            elif first & 0x0F == 8:
                raise BadInput("the browser closed the connection")
            elif first & 0x0F in (0, 1, 2):
                parts += body
                if first & 0x80:
                    return parts.decode("utf-8", "replace")


class Browser:
    def __init__(self):
        self.folder = self.process = self.socket = None
        self.pages, self.count, self.answers = {}, 0, {}

    def start(self):
        program = find_browser()
        self.folder = tempfile.mkdtemp(prefix="guided-walk-")
        self.process = subprocess.Popen(
            [program, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.folder}", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
             "--disable-background-networking", "--disable-component-update", "--disable-sync", "--mute-audio", "--hide-scrollbars", "--force-color-profile=srgb",
             *(["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []), "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=os.name == "posix")
        port_file, stop = Path(self.folder) / "DevToolsActivePort", time.time() + 30
        while not (port_file.exists() and port_file.read_text().count("\n") >= 1):
            if self.process.poll() is not None or time.time() > stop:
                raise BadInput("the browser did not start. Use another browser tool and assets/page-check.js")
            time.sleep(0.05)
        port, path = port_file.read_text().split("\n")[:2]
        self.socket = Socket(f"ws://127.0.0.1:{port}{path}")

    def call(self, method, params=None, session=None, timeout=30):
        number = self.post(method, params, session)
        stop = time.time() + timeout
        while number not in self.answers:
            if time.time() > stop:
                raise StepFailed(f"the browser did not answer {method} in {timeout} seconds")
            self.pump(stop - time.time())
        answer = self.answers.pop(number)
        if "error" in answer:
            raise StepFailed(f"{method}: {answer['error'].get('message', 'failed')}")
        return answer.get("result", {})

    def post(self, method, params=None, session=None):
        self.count += 1
        message = {"id": self.count, "method": method, "params": params or {}}
        if session:
            message["sessionId"] = session
        self.socket.send(json.dumps(message))
        return self.count

    def pump(self, timeout):
        """Handle one message. Events go to the page they belong to."""
        text = self.socket.receive(timeout)
        if text is None:
            return False
        message = json.loads(text)
        if "id" in message:
            self.answers[message["id"]] = message
        elif message.get("sessionId") in self.pages:
            self.pages[message["sessionId"]].event(message["method"], message.get("params", {}))
        return True

    def close(self):
        try:
            if self.process is None or self.process.poll() is not None:
                return
            if self.socket:
                try:
                    # Let Chromium finish its own subprocesses before removing the profile.
                    self.post("Browser.close")
                    self.process.wait(timeout=4)
                    return
                except (OSError, subprocess.TimeoutExpired):
                    pass
            if os.name == "posix":
                try:
                    os.killpg(self.process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            else:
                self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    try:
                        os.killpg(self.process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    self.process.kill()
                self.process.wait(timeout=5)
        finally:
            if self.socket:
                self.socket.line.close()
            if self.folder:
                self.remove_profile()

    def remove_profile(self):
        # A helper can finish writing just after Chromium exits.
        for _ in range(20):
            shutil.rmtree(self.folder, ignore_errors=True)
            if not os.path.lexists(self.folder):
                return
            time.sleep(0.1)
        print("walk: could not remove its temporary browser profile", file=sys.stderr)


def find_browser():
    named = os.environ.get("CHROME_PATH")
    for name in ([named] if named else []) + BROWSERS:
        found = name if os.path.isfile(name) else shutil.which(name)
        if found:
            return found
    raise BadInput("no Chrome, Edge, or Chromium found. Set CHROME_PATH, or use another browser tool and assets/page-check.js")


class Page:
    """One person's window."""

    def __init__(self, browser, name, person, base, allowed, wait):
        self.browser, self.name, self.base, self.allowed, self.wait = browser, name, base, allowed, wait
        self.dialog, self.errors, self.failed, self.open_requests, self.notes = None, [], [], set(), []
        self.requests = {}
        context = browser.call("Target.createBrowserContext")["browserContextId"]
        target = browser.call("Target.createTarget", {"url": "about:blank", "browserContextId": context})["targetId"]
        self.session = browser.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        browser.pages[self.session] = self
        for domain in ("Page", "Runtime", "Network"):
            self.cdp(f"{domain}.enable")
        if person.get("headers"):
            self.cdp("Network.setExtraHTTPHeaders", {"headers": {k: str(v) for k, v in person["headers"].items()}})
        for key, value in person.get("cookies", {}).items():
            self.cdp("Network.setCookie", {"name": key, "value": str(value), "url": base})
        if person.get("locale"):
            self.cdp("Emulation.setLocaleOverride", {"locale": person["locale"]})
        plant = "".join(f"if({store}.getItem({json.dumps(k)})===null){store}.setItem({json.dumps(k)},{json.dumps(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))});"
                        for part, store in (("storage", "localStorage"), ("session", "sessionStorage")) for k, v in person.get(part, {}).items())
        if plant:
            # Planted once. A value that the app removes later stays removed.
            plant = f"if(!sessionStorage.getItem('__guided_planted')){{{plant}sessionStorage.setItem('__guided_planted','1')}}"
            self.cdp("Page.addScriptToEvaluateOnNewDocument", {"source": f"try{{{plant}}}catch(e){{}}"})
        self.cdp("Page.addScriptToEvaluateOnNewDocument", {"source": FIND})

    def cdp(self, method, params=None):
        return self.browser.call(method, params, self.session)

    def event(self, method, data):
        if method == "Page.javascriptDialogOpening":
            answer, self.dialog = self.dialog, None
            if answer is None:
                self.notes.append(f"a {data['type']} box asked \"{data['message'][:80]}\" and was dismissed")
            self.browser.post("Page.handleJavaScriptDialog", {"accept": bool(answer and answer[0]) or data["type"] == "beforeunload", "promptText": (answer or (0, ""))[1]}, self.session)
        elif method == "Runtime.exceptionThrown":
            detail = data["exceptionDetails"]
            self.errors.append((detail.get("exception", {}).get("description") or detail.get("text", "")).split("\n")[0][:200])
        elif method == "Runtime.consoleAPICalled" and data["type"] == "error":
            self.errors.append("console: " + " ".join(str(a.get("value", a.get("description", ""))) for a in data["args"]).split("\n")[0][:200])
        elif method == "Network.requestWillBeSent":
            self.open_requests.add(data["requestId"])
            self.requests[data["requestId"]] = data["request"]["method"] + " " + (urllib.parse.urlsplit(data["request"]["url"]).path or "/")
        elif method in ("Network.loadingFinished", "Network.loadingFailed"):
            self.open_requests.discard(data["requestId"])
            if method.endswith("Failed") and not data.get("canceled"):
                self.failed.append(f"{self.requests.get(data['requestId'], 'a request')} failed: {data.get('errorText', '')}")
        elif method == "Network.responseReceived" and data["response"]["status"] >= 400:
            self.failed.append(f"{self.requests.get(data['requestId'], '')} answered {data['response']['status']}")

    def js(self, expression):
        out = self.cdp("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in out:
            raise StepFailed("page script failed: " + str(out["exceptionDetails"].get("exception", {}).get("description", "")).split("\n")[0])
        return out["result"].get("value")

    def settle(self, quiet=0.15, limit=6):
        """Wait until no request has been open for a moment."""
        stop, calm = time.time() + limit, time.time()
        while time.time() < stop:
            self.browser.pump(0.03)
            if self.open_requests:
                calm = time.time()
            elif time.time() - calm >= quiet:
                return

    def open(self, path):
        address = urllib.parse.urljoin(self.base, path)
        guard(address, self.allowed)
        self.open_requests.clear()
        out = self.cdp("Page.navigate", {"url": address})
        if out.get("errorText"):
            raise StepFailed(f"{address} did not open: {out['errorText']}")
        self.loaded()

    def loaded(self):
        stop = time.time() + 20
        while time.time() < stop:
            try:
                if self.js("document.readyState") == "complete":
                    break
            except StepFailed:
                pass
            self.browser.pump(0.05)
        self.settle()

    def size(self, width, height=900):
        self.cdp("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})

    def ready(self):
        if not self.js("!!window.__guided"):
            self.js(FIND)

    def spot(self, want, kind, within):
        stop, found = time.time() + self.wait, {}
        while True:
            self.ready()
            found = self.js(f"window.__guided.find({json.dumps(want)},{json.dumps(kind)},{json.dumps(within)})")
            if "problem" not in found:
                return found
            if time.time() > stop:
                names = ", ".join(self.js("window.__guided.names()"))[:400]
                raise StepFailed(f"{want!r}{f' in {within!r}' if within else ''} {found['problem']}" + (f". On screen: {names or 'no controls'}" if found["problem"] == "not found" else ""))
            self.browser.pump(0.1)

    def click(self, want, within=None):
        at = self.spot(want, "click", within)
        for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
            self.cdp("Input.dispatchMouseEvent", {"type": kind, "x": at["x"], "y": at["y"], "button": "none" if kind == "mouseMoved" else "left", "clickCount": 0 if kind == "mouseMoved" else 1})
        self.settle()

    def fill(self, want, value, within=None):
        at = self.spot(want, "field", within)
        if at["tag"] == "SELECT":
            return self.choose(want, value, within)
        if at["type"] in {"date", "time", "datetime-local", "month", "week", "color", "range"}:
            if self.js(f"window.__guided.set({json.dumps(str(value))})") != str(value):
                raise StepFailed(f"{want!r} did not accept {value!r}. A {at['type']} field needs its standard format, such as 2026-03-02")
        else:
            self.js("window.__guided.clear()")
            self.press("Backspace")
            if str(value):
                self.cdp("Input.insertText", {"text": str(value)})
        self.settle(0.05)

    def choose(self, want, value, within=None):
        self.spot(want, "field", within)
        problem = self.js(f"window.__guided.choose({json.dumps(str(value))})")
        if problem:
            raise StepFailed(f"{want!r} {problem}")
        self.settle()

    def press(self, key):
        if key not in KEYS:
            raise BadInput(f"press takes {', '.join(KEYS)}")
        code, text = KEYS[key]
        for kind in ("keyDown", "keyUp"):
            self.cdp("Input.dispatchKeyEvent", {"type": kind, "key": " " if key == "Space" else key, "code": key, "windowsVirtualKeyCode": code, **({"text": text} if text and kind == "keyDown" else {})})
        self.settle()

    def see(self, words, wanted=True):
        words = [words] if isinstance(words, str) else words
        stop = time.time() + (self.wait if wanted else 1)
        while True:
            self.ready()
            text = self.js("window.__guided.text()") or ""
            wrong = [w for w in words if (re.sub(r"\s+", " ", str(w)).strip().lower() in text) != wanted]
            if not wrong:
                return
            if time.time() > stop:
                raise StepFailed(f"{'does not show' if wanted else 'still shows'} {', '.join(map(repr, wrong))}. The page says: {text[:300]!r}")
            self.browser.pump(0.1)

    def shot(self, folder, name):
        if folder is None:
            raise BadInput("shot needs --out with a folder outside the project")
        folder.mkdir(parents=True, exist_ok=True)
        size = self.cdp("Page.getLayoutMetrics")["cssContentSize"]
        clip = {"x": 0, "y": 0, "width": min(max(size["width"], self.js("innerWidth")), 3000), "height": min(max(size["height"], 200), 6000), "scale": 1}
        data = self.cdp("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True, "clip": clip})["data"]
        path = folder / (re.sub(r"[^\w.-]+", "-", str(name)).strip("-.") + ".png")
        path.write_bytes(base64.b64decode(data))
        return path


# --- steps --------------------------------------------------------------------

def guard(address, allowed):
    url = urllib.parse.urlsplit(address)
    if url.scheme == "file":
        return
    if url.scheme not in {"http", "https"}:
        raise BadInput(f"cannot open {address}. Use http://localhost... or a local file")
    if not LOCAL.match(url.hostname or "") and url.hostname != allowed:
        raise BadInput(f"{url.hostname} is not this computer. Pass --allow-host {url.hostname} only if the user named it as a test host")


def check_page(page, widths, back_to, folder, label, out):
    source = (Path(__file__).resolve().parent.parent / "assets" / "page-check.js").read_text("utf-8")
    at = {"fail": {}, "look": {}}
    for width in widths:
        page.size(width, 800 if width < 700 else 900)
        page.settle(0.2)
        found = page.js(f"{source}\nguidedPageCheck()")
        for word in at:
            for row in found[word]:
                at[word].setdefault(row, []).append(f"{width}px")
        print(f"check  {label} at {width}px: {len(found['fail'])} problems, {len(found['look'])} to look at" + (f"  {page.shot(folder, f'{label}-{width}')}" if folder else ""))
    for word, rows in at.items():
        out[word] += [f"{label} at {' and '.join(sizes)}: {row}" for row, sizes in rows.items()]
    page.size(back_to)


def describe(step):
    verb = next(v for v in VERBS if v in step)
    value = step[verb]
    shown = f"{verb} {json.dumps(value, ensure_ascii=False)}" if value is not True else verb
    return verb, shown + (f" in {json.dumps(step['in'], ensure_ascii=False)}" if "in" in step else "") + (f" with {json.dumps(step['with'], ensure_ascii=False)}" if "with" in step else "")


def do(page, verb, step, spec, folder, out, number):
    value, within = step[verb], step.get("in")
    if verb == "open":
        page.open(value)
    elif verb == "click":
        page.click(value, within)
    elif verb in {"fill", "choose"}:
        getattr(page, verb)(value, step.get("with", ""), within)
    elif verb == "press":
        page.press(value)
    elif verb == "see":
        page.see(value)
    elif verb == "gone":
        stop = time.time() + page.wait
        while True:
            try:
                return page.see(value, wanted=False)
            except StepFailed:
                if time.time() > stop:
                    raise
    elif verb == "not":
        page.see(value, wanted=False)
    elif verb == "dialog":
        page.dialog = (value == "accept", str(step.get("with", "")))
    elif verb == "width":
        page.size(value)
    elif verb == "check":
        check_page(page, value if isinstance(value, list) else [360, 1280], spec.get("width", 1280), folder, step.get("name", f"{page.name}-step-{number}"), out)
    elif verb == "shot":
        print(f"shot   {page.shot(folder, value)}")
    else:
        page.js("history.back()" if verb == "back" else "location.reload()")
        page.browser.pump(0.2)
        page.loaded()


def run(spec, folder, allowed, wait):
    people, pages, out = spec.get("people", {}), {}, {"fail": [], "look": []}
    browser = Browser()
    current, failed = next(iter(people), "visitor"), False
    try:
        browser.start()
        for number, step in enumerate(spec["steps"], 1):
            current = step.get("as", current)
            if current not in pages:
                pages[current] = Page(browser, current, people.get(current, {}), spec["base"], allowed, wait)
                pages[current].size(spec.get("width", 1280))
            if not any(v in step for v in VERBS):
                continue
            verb, shown = describe(step)
            page = pages[current]
            before = len(page.errors), len(page.failed), len(page.notes)
            try:
                do(page, verb, step, spec, folder, out, number)
                print(f"ok     {number} {current}: {shown}")
            except StepFailed as error:
                failed = True
                out["fail"].append(f"step {number}, {current}: {shown}: {error}")
                if folder:
                    print(f"shot   {page.shot(folder, f'failed-step-{number}')}")
            out["fail"] += [f"step {number}, {current}: script error: {e}" for e in page.errors[before[0]:] if not e.startswith("console: ")]
            out["look"] += [f"step {number}, {current}: {e}" for e in page.failed[before[1]:] + [e for e in page.errors[before[0]:] if e.startswith("console: ")] + page.notes[before[2]:]
                            if "favicon" not in e]
            if failed:
                break
    finally:
        browser.close()
    rest = len(spec["steps"]) - number if failed else 0
    for word in ("fail", "look"):
        for row in list(dict.fromkeys(out[word]))[:30]:
            print(f"{word.upper()}   " + "".join(c if c.isprintable() else " " for c in row)[:700])
    print(f"{len(dict.fromkeys(out['fail']))} problems, {len(dict.fromkeys(out['look']))} to look at, {number - failed} of {len(spec['steps'])} steps done" + (f", {rest} not run." if rest else "."))
    return 1 if out["fail"] else 0


def load(target, widths):
    if re.match(r"(https?|file)://", target) or target.lower().endswith((".html", ".htm")):
        address = target if "://" in target else Path(target).resolve().as_uri()
        try:
            sizes = [int(w) for w in widths.split(",")]
        except ValueError:
            raise BadInput("--widths takes numbers such as 360,1280") from None
        if not all(200 <= w <= 4000 for w in sizes):
            raise BadInput("each width must be between 200 and 4000")
        return {"base": address, "steps": [{"open": address}, {"check": sizes, "name": "page"}]}
    try:
        spec = json.loads(sys.stdin.read() if target == "-" else Path(target).read_text("utf-8-sig"))
    except (OSError, ValueError) as error:
        raise BadInput(f"cannot read {target}: {error}") from None
    if not isinstance(spec, dict) or not isinstance(spec.get("base"), str) or not isinstance(spec.get("steps"), list) or not spec["steps"]:
        raise BadInput("the file needs 'base' and a list of 'steps'. See --help")
    for number, step in enumerate(spec["steps"], 1):
        if not isinstance(step, dict) or set(step) - {*VERBS, "as", "in", "with", "name"} or sum(v in step for v in VERBS) > 1 or not (set(step) & {*VERBS, "as"}):
            raise BadInput(f"step {number} needs one of: {', '.join(VERBS)}")
        if "as" in step and spec.get("people") and step["as"] not in spec["people"]:
            raise BadInput(f"step {number}: no person named {step['as']!r}")
    return spec


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="an address, a local .html file, a steps file, or - for steps on standard input")
    parser.add_argument("--widths", default="360,1280", metavar="W,W", help="widths for a single address (default 360,1280)")
    parser.add_argument("--out", metavar="DIR", help="folder for screenshots, outside the project")
    parser.add_argument("--allow-host", metavar="NAME", help="a test host that the user named")
    parser.add_argument("--wait", type=float, default=5, metavar="S", help="seconds to wait for a control or a text (default 5)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for name in ("SIGTERM", "SIGHUP"):  # A stopped run must close its browser too.
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda *_: sys.exit(2))
    try:
        spec = load(args.target, args.widths)
        guard(spec["base"], args.allow_host)
        return run(spec, Path(args.out).expanduser().resolve() if args.out else None, args.allow_host, args.wait)
    except BadInput as error:
        print(f"walk: {error}", file=sys.stderr)
        return 2
    except Exception as error:  # Exit 1 means a step failed, so a failure of the tool must not use it.
        print(f"walk: could not finish ({type(error).__name__}: {str(error)[:200]})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
