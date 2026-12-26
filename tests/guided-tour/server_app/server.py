"""A tiny app with its own server. It writes a pid file and a log beside itself, as many do.

server.py PORT                       one page with two buttons
server.py PORT ENGINE.js [bug]       a page with a tour whose save uses the network. bug: click, stale, drawer
"""
import http.server
import os
import sys

open("server.pid", "w").write(str(os.getpid()))
open("server.log", "a").write("started\n")
ENGINE = open(sys.argv[2], encoding="utf-8").read() if len(sys.argv) > 2 else ""
BUG = sys.argv[3] if len(sys.argv) > 3 else ""
PAGE = "<!doctype html><html lang=en><title>Shed</title><button id=help>Help</button><button id=add>Add a tool</button>"
TOUR = """<!doctype html><html lang=en><meta name=viewport content="width=device-width"><title>Shed</title>
<style>body{font:16px sans-serif;padding:16px}button,input{min-height:44px}#form{padding:12px}</style>
<button id=help>Help</button> <button id=add>Add a tool</button>
<form id=form hidden><label>Name <input id=name required></label> <button id=save>Save tool</button> <button type=button id=cancel>Cancel</button><p id=error role=alert></p></form><ul id=list></ul>
<script src=/engine.js></script><script>
const $ = (id) => document.getElementById(id), bus = new EventTarget(), bug = '%s';
let n = 0; const tell = (type, id) => bus.dispatchEvent(new CustomEvent(type, { detail: { id } }));
$('add').onclick = () => { $('form').hidden = false; }; $('cancel').onclick = () => { $('form').hidden = true; };
if (bug === 'drawer') window.addEventListener('pointerdown', (e) => { if (!e.target.closest('#form, #add')) $('form').hidden = true; }, true);
$('form').onsubmit = async (e) => {
  e.preventDefault(); const id = ++n; const name = $('name').value; tell('start', id); $('error').textContent = '';
  if (bug === 'click') tell('ok', id);
  try { const r = await fetch('/api/tools', { method: 'POST', body: name }); if (!r.ok) throw 0; }
  catch { $('error').textContent = 'Not saved.'; tell('bad', id); return; }
  $('list').prepend(Object.assign(document.createElement('li'), { textContent: name })); $('form').hidden = true; $('name').value = ''; tell(bug === 'stale' ? 'any' : 'ok', id);
};
const watch = bug === 'stale' ? ({ done, signal }) => bus.addEventListener('any', done, { signal }) : GuidedTour.watchOperation(bus, { start: 'start', success: 'ok', failure: 'bad' });
const tour = GuidedTour.createTour({ id: 't', launcher: () => $('help'), steps: [
  { id: 'open', target: '#add', title: 'Start', body: 'Press Add a tool.', doneWhen: () => !$('form').hidden },
  { id: 'save', target: '#form', title: 'Name it', body: 'Press Save tool.', submit: '#save', fields: [{ target: '#name', body: 'The name on the tag.' }], watch },
  { id: 'row', target: '#list li', title: 'There it is', body: 'New tools come first.', after: 'save' } ] });
$('help').onclick = () => tour.start();
</script>""" % BUG


class Handler(http.server.BaseHTTPRequestHandler):
    def reply(self, text, kind="text/html"):
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        self.reply(ENGINE, "text/javascript") if self.path == "/engine.js" else self.reply(TOUR if ENGINE else PAGE)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.reply("{}", "application/json")

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
