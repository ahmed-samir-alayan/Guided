from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import os
import subprocess
import sys

from playwright.sync_api import sync_playwright

MARKER = "PRIVATE_CONSOLE_FIXTURE_8142"
HTML = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>لوحة الطلبات</title>
<style>body{margin:16px;font:17px system-ui;color:#132032;background:#fff}button{margin:5px;padding:10px}
button:focus-visible{outline:3px solid #285b7e}main{max-width:40rem;padding:12px}#cue{display:block;font-size:24px;padding:12px 14px;background:#edf4fa;border-radius:8px;color:#152d45}</style>
<main><h1>طلبات المراجعة</h1>
<button id="mode">بدّل القياس</button><p id="cue">٣ ساعات</p>
<button id="select-order">طلب مراجعة · AR-827</button>
<button id="save">حفظ</button>
<p id="receipt" role="status" aria-live="polite"></p>
</main><script>
const cue = document.getElementById('cue'), receipt = document.getElementById('receipt');
let count = localStorage.getItem('mode') === 'count', selected;
function render() { cue.textContent = count ? '٣ مهام' : '٣ ساعات'; }
render();
document.getElementById('mode').onclick = () => { count = !count; localStorage.setItem('mode',count?'count':'hours'); render(); };
document.getElementById('select-order').onclick = () => { selected = 'AR-827'; receipt.textContent = 'تم اختيار ' + selected; };
document.getElementById('save').onclick = async () => {
  const response = await fetch('/fixture-save', {method:'POST',body:selected});
  receipt.textContent = response.ok ? 'تم الحفظ' : 'تعذّر الحفظ · أعد المحاولة';
};
console.error('PRIVATE_CONSOLE_FIXTURE_8142');
setTimeout(() => { throw Error('PRIVATE_CONSOLE_FIXTURE_8142'); }, 40);
</script></html>"""
WRITES = []

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        payload = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        WRITES.append(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        self.send_response(500)
        self.end_headers()

    def log_message(self, *_):
        pass

@contextmanager
def server():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as instance:
        worker = Thread(target=instance.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{instance.server_port}/"
        finally:
            instance.shutdown()
            worker.join()

candidate = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(candidate / "scripts"))
from cue import inspect_cue

with server() as url, TemporaryDirectory() as scratch:
    def probe(skill, name):
        out = Path(scratch)/name
        process = subprocess.run([sys.executable, str(skill/"scripts/probe.py"),url,"--widths","390",
                         "--themes","light","--no-shots","--out",str(out)], capture_output=True, text=True, timeout=30)
        assert process.returncode == 0, process.stdout
        assert not WRITES
        return (out/"findings.json").read_text()
    new = probe(candidate,"candidate")
    assert MARKER not in new
    messages = {item["detail"] for item in json.loads(new)["runtime"] if item["check"]=="console-error"}
    assert messages >= {"Uncaught page exception","Browser console error"}
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.environ["GUIDED_CHROMIUM"])
        page = browser.new_page(viewport={"width":390,"height":740})
        try:
            page.goto(url)
            assert inspect_cue(page.locator("#cue"),"٣ ساعات",["مهام"])["status"]=="matched"
            page.locator("#mode").focus()
            page.keyboard.press("Enter")
            assert inspect_cue(page.locator("#cue"),"٣ مهام",["ساعات"])["status"]=="matched"
            page.reload()
            assert inspect_cue(page.locator("#cue"),"٣ مهام",["ساعات"])["status"]=="matched"
            if destination := os.getenv("GUIDED_UI_UX_EXAMPLE"):
                page.locator("main").screenshot(path=destination)
            page.add_style_tag(content='#cue::after{content:" ساعات"}')
            stale=inspect_cue(page.locator("#cue"),"٣ مهام",["ساعات"])
            assert stale["status"]=="review" and "decoration" in stale["flagged"]
            page.locator("#select-order").click()
            assert "AR-827" in page.locator("#receipt").inner_text()
            page.locator("#save").click()
            page.get_by_text("تعذّر الحفظ",exact=False).wait_for()
            assert WRITES==["AR-827"]
        finally:
            browser.close()
print("Release journey verified: read-only probe, console text privacy, Arabic RTL keyboard/reload, same-number mode semantics, and truthful failure feedback for the selected record.")
