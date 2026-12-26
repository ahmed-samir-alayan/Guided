"""A small two-person page for the walk tests."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Desk</title><style>body{font:16px sans-serif;margin:16px}button{padding:8px}</style></head><body>
<h1>Claims</h1><p>Signed in as <b id="me"></b> <span id="note"></span></p>
<form id="new"><label>Title <input name="title"></label> <label>Type <select name="type"><option>Meal</option><option value="tr">Travel</option></select></label>
<label>Day <input type="date" name="day"></label> <button>Send claim</button></form>
<ul id="list"></ul><p role="status" id="status"></p><button id="late" hidden>Late button</button><button disabled>Closed action</button>
<div style="position:relative;width:140px;height:40px"><button style="position:absolute;inset:0">Covered action</button><i class="veil" style="position:absolute;inset:0;background:#fff8"></i></div>
<script>
const me = sessionStorage.getItem('user') || document.cookie.replace(/.*sid=/, '') || 'nobody'
document.querySelector('#me').textContent = me
document.querySelector('#note').textContent = localStorage.getItem('note') || ''
const say = (t) => { document.querySelector('#status').textContent = t }
const load = async () => {
  const rows = await (await fetch('/api')).json()
  document.querySelector('#list').replaceChildren(...rows.map((r) => {
    const li = document.createElement('li'); li.append(r.title + ' (' + r.type + ', ' + r.day + '): ' + r.status + (r.reason ? ' because ' + r.reason : '') + ' ')
    for (const [name, to] of [['Approve', 'approved'], ['Decline', 'declined']]) { const b = document.createElement('button'); b.textContent = name
      b.onclick = async () => { const reason = to === 'declined' ? prompt('Reason?') : ''
        if (to === 'declined' && !reason) return say('A reason is needed')
        const a = await fetch('/api/' + r.id, { method: 'POST', body: JSON.stringify({ to, reason }) }); const d = await a.json(); if (!a.ok) say(d.error); await load() }
      li.append(b) }
    return li }))
}
document.querySelector('#new').onsubmit = async (e) => { e.preventDefault(); await fetch('/api', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(e.target))) }); await load() }
setTimeout(() => { document.querySelector('#late').hidden = false }, 700)
load()
</script></body></html>"""


def serve():
    rows = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def answer(self, status, body, kind="application/json"):
            raw = (body if isinstance(body, str) else json.dumps(body)).encode()
            self.send_response(status)
            self.send_header("content-type", kind + "; charset=utf-8")
            self.send_header("content-length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == "/broken":
                return self.answer(200, "<html lang=en><body><h1>Broken</h1><script>missing.call()</script></body></html>", "text/html")
            self.answer(200, rows) if self.path == "/api" else self.answer(200, PAGE, "text/html")

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            if self.path == "/api":
                rows.append({"id": len(rows) + 1, "title": body["title"], "type": body["type"], "day": body["day"], "status": "sent", "reason": ""})
                return self.answer(201, {})
            row = rows[int(self.path.split("/")[-1]) - 1]
            if row["status"] != "sent":
                return self.answer(409, {"error": f"This claim is already {row['status']}"})
            row.update(status=body["to"], reason=body["reason"])
            self.answer(200, row)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.block_on_close = False
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"
