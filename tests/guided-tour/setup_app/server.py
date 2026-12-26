"""A setup flow with accounts, roles, one rule on the server, and an item that waits for somebody else.

server.py PORT EXTRAS.js [bug]      sign in with /in?as=owner or /in?as=helper
bug: click-ticks, icon-only, nowhere, forget-hide, dead-button, silent-wait, copied-rule
"""
import http.server
import json
import sys
import urllib.parse

EXTRAS = open(sys.argv[2], encoding="utf-8").read()
BUG = sys.argv[3] if len(sys.argv) > 3 else ""
GARDEN = {"name": "", "beds": [], "water": "sent", "live": False, "hidden": {}}


def setup(user):
    """The one rule. The list shows it and /api/open enforces it."""
    water = "done" if GARDEN["water"] == "ok" else {"state": "waiting", "note": "" if BUG == "silent-wait" else "Mona at the council checks the water. Sent on Monday."}
    beds = "done" if GARDEN["beds"] else "todo"
    if user == "helper":
        return {"name": "done" if GARDEN["name"] else {"state": "theirs", "who": "Karim"}, "bed": beds, "water": water}
    return {"name": "done" if GARDEN["name"] else "todo", "bed": beds, "water": water}


PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Garden</title><link rel=icon href="data:,">
<style>body{margin:0;font:16px/1.5 system-ui,sans-serif;color:#22301f;background:#fbfaf4}header{position:sticky;top:0;z-index:2;display:flex;gap:12px;padding:10px 16px;background:#2d4a2b;color:#fff}main{max-width:640px;margin:auto;padding:16px}
section.part{margin-block:24px;padding:16px;background:#fff;border:1px solid #d9ddcd;border-radius:10px}button,input{min-height:44px;font:inherit}.gap{height:700px}%s</style>
<header><strong>Garden</strong><button id=help>Help</button></header><main><h1>Your garden</h1><div id=setup></div><button id=open>Open the garden</button><p id=answer role=alert></p>
<div class=gap></div><section class=part id=part-name><h2>Name</h2><label>Garden name <input id=name></label> <button id=save-name>Save name</button></section>
<details class=part id=beds><summary>Beds</summary><section id=part-bed><h2>Beds</h2><label>Bed <input id=bed></label> <button id=add-bed>Add bed</button><ul id=bedlist></ul></section></details><div class=gap></div></main>
<script src=/extras.js></script><script>
const $=(id)=>document.getElementById(id),bug='%s',user='%s';
const call=(path,body)=>fetch(path,{method:body===undefined?'GET':'POST',body:body===undefined?undefined:JSON.stringify(body)}).then((r)=>r.json());
const drawBeds=(beds)=>{$('bedlist').replaceChildren(...beds.map((b)=>{const li=document.createElement('li');const x=Object.assign(document.createElement('button'),{textContent:'Remove '+b,className:'remove',onclick:async()=>drawBeds((await call('/api/remove',b)).beds)});li.append(b,' ',x);return li;}));};
$('save-name').onclick=()=>call('/api/name',$('name').value);
$('add-bed').onclick=async()=>{drawBeds((await call('/api/bed',$('bed').value)).beds);};
$('open').onclick=async()=>{const r=await call('/api/open',1);$('answer').textContent=r.missing?'Not yet. Missing: '+r.missing.join(', '):'The garden is open.';};
let clicked=JSON.parse(localStorage.getItem('clicked')||'{}');
const go=(id,part)=>()=>{if(bug==='click-ticks'){clicked[id]=1;localStorage.setItem('clicked',JSON.stringify(clicked));list.refresh();}if(bug!=='nowhere')GuidedTour.landOn(part);};
const memory=bug==='forget-hide'?undefined:{get:async()=>(await call('/api/hidden')).hidden,set:(v)=>call('/api/hidden',v)};
const list=GuidedTour.createChecklist({id:'garden',root:()=>$('setup'),title:'Get the garden ready',hidden:memory,when:()=>!%s,
 load:async()=>{const s=await call('/api/setup');for(const k in s){if(bug==='click-ticks'&&clicked[k])s[k]='done';if(s[k].state==='waiting')s[k].actions=[{label:bug==='silent-wait'?'Remind':'Remind Mona',run:()=>call('/api/remind',1)},{label:'Use the old certificate',run:()=>GuidedTour.landOn('#part-name')}];}return s;},
 items:[{id:'name',label:'Name the garden',detail:'Neighbours look for it by this name.',run:go('name','#part-name')},{id:'bed',label:'Add a first bed',detail:'One is enough to open.',run:go('bed','#part-bed')},{id:'water',label:'Water check'}],
 finish:{text:'Ready to open.',action:{label:'Open the garden now',run:()=>$('open').click()}}});
list.show({isAsked:false}).then(()=>{if(bug==='dead-button'&&user==='helper')document.querySelector('[data-gt-item=name]').append(Object.assign(document.createElement('button'),{textContent:'Name it',disabled:true}));});
$('help').onclick=()=>list.show();
</script>"""


class Handler(http.server.BaseHTTPRequestHandler):
    @property
    def user(self):
        return "helper" if "as=helper" in (self.headers.get("Cookie") or "") else "owner"

    def reply(self, body, kind="application/json", extra=()):
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        for name, value in extra:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write((body if isinstance(body, str) else json.dumps(body)).encode())

    def do_GET(self):
        path = urllib.parse.urlparse(self.path)
        if path.path == "/extras.js":
            return self.reply(EXTRAS, "text/javascript")
        if path.path == "/in":
            who = urllib.parse.parse_qs(path.query)["as"][0]
            return self.reply("<p>in</p>", "text/html", [("Set-Cookie", f"as={who}")])
        if path.path == "/reset":
            GARDEN.update(name="", beds=[], water="sent", live=False, hidden={})
            return self.reply({})
        if path.path == "/council":
            GARDEN["water"] = "ok"
            return self.reply({})
        if path.path == "/api/setup":
            return self.reply(setup(self.user))
        if path.path == "/api/hidden":
            return self.reply({"hidden": GARDEN["hidden"].get(self.user, False)})
        return self.reply(PAGE % (".gt-state{display:none}" if BUG == "icon-only" else "", BUG, self.user, "true" if GARDEN["live"] else "false"), "text/html")

    def do_POST(self):
        value = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "null")
        if self.path == "/api/name":
            GARDEN["name"] = value
        elif self.path == "/api/bed" and value:
            GARDEN["beds"].append(value)
        elif self.path == "/api/remove":
            GARDEN["beds"].remove(value)
        elif self.path == "/api/hidden":
            GARDEN["hidden"][self.user] = value
        elif self.path == "/api/open":
            missing = [name for name, state in setup("owner").items() if state != "done"]
            words = {"name": "the garden name", "bed": "a bed", "water": "the water check"}
            if missing:
                return self.reply({"missing": ["something"] if BUG == "copied-rule" else [words[name] for name in missing]})
            GARDEN["live"] = True
        self.reply(GARDEN)

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
