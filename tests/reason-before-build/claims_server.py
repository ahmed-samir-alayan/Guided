"""A small claims app for the probe and walk tests. Pass "leaky" for the version with real faults."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import threading
import time
from urllib.parse import parse_qs, urlsplit

PEOPLE = {"sara": "staff", "omar": "manager", "laila": "manager"}


class Claims:
    def __init__(self, leaky):
        self.leaky, self.lock = leaky, threading.Lock()
        self.claims = [{"id": f"C-{n}", "owner": "sara", "title": f"Taxi {n}", "status": "submitted", "salary": 9000} for n in range(1, 24)]
        self.history = []

    def decide(self, claim_id, who):
        if self.leaky:
            claim = next((c for c in self.claims if c["id"] == claim_id), None)
            waiting = claim["status"] == "submitted"
            time.sleep(0.05)
            if not waiting:
                return 409, {"error": "Already decided"}
        else:
            self.lock.acquire()
            try:
                claim = next((c for c in self.claims if c["id"] == claim_id), None)
                if not claim:
                    return 404, {"error": "No such claim"}
                if claim["status"] != "submitted":
                    return 409, {"error": f"This claim is already {claim['status']}"}
                claim["status"] = "approved"
                self.history.append({"id": claim_id, "type": "approved", "by": who})
                return 200, claim
            finally:
                self.lock.release()
        claim["status"] = "approved"
        self.history.append({"id": claim_id, "type": "approved", "by": who})
        return 200, claim


def handler(app):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def send(self, status, body, kind="application/json", extra=()):
            raw = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            for name, value in (("content-type", kind + "; charset=utf-8"), ("content-length", str(len(raw))), *extra):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(raw)

        def who(self):
            cookie = re.search(r"sid=(\w+)", self.headers.get("cookie", ""))
            token = re.search(r"Bearer t-(\w+)", self.headers.get("authorization", ""))
            name = self.headers.get("x-user") or (cookie or token or [None, None])[1]
            return name if name in PEOPLE else None

        def do_GET(self):
            url = urlsplit(self.path)
            query, me = parse_qs(url.query), self.who()
            if url.path == "/admin":
                return self.send(200, "Admin", "text/html") if me and PEOPLE[me] == "manager" else self.send(302, "", extra=[("location", "/login?next=/admin")])
            if not me:
                return self.send(401, {"error": "Sign in"})
            if url.path == "/api/claims":
                if "upto" in query:
                    return self.send(200, {"items": [{"id": c["id"]} for c in app.claims[:int(query["upto"][0]) * 10]], "total": len(app.claims)})
                if "overlap" in query:
                    first = (int(query["overlap"][0]) - 1) * 9
                    return self.send(200, {"items": [{"id": c["id"]} for c in app.claims[first:first + 10]], "total": len(app.claims)})
                page, rows = int(query.get("page", ["1"])[0]), app.claims
                if app.leaky:
                    page = min(page, 2)
                return self.send(200, {"items": [{"id": c["id"], "title": c["title"]} for c in rows[(page - 1) * 10:page * 10]], "total": len(rows)})
            if url.path == "/api/claims.csv":
                if PEOPLE[me] != "manager" and not app.leaky:
                    return self.send(403, {"error": "Managers only"})
                keys = ["id", "title"] + (["salary"] if app.leaky else [])
                return self.send(200, "\n".join([",".join(keys)] + [",".join(str(c[k]) for k in keys) for c in app.claims]), "text/csv")
            if url.path == "/api/history":
                return self.send(200, {"items": app.history})
            return self.send(404, {"error": "Not found"})

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("content-length", 0)))
            if self.path == "/login":
                name = parse_qs(raw.decode()).get("user", [""])[0]
                return self.send(200, {"data": {"token": f"t-{name}"}}, extra=[("set-cookie", f"sid={name}; Path=/; HttpOnly")]) if name in PEOPLE else self.send(401, {})
            me = self.who()
            if not me:
                return self.send(401, {"error": "Sign in"})
            body = json.loads(raw or b"{}")
            decision = re.fullmatch(r"/api/claims/([\w-]+)/decision", self.path)
            if decision:
                if PEOPLE[me] != "manager":
                    return self.send(403, {"error": "Managers only"})
                return self.send(*app.decide(decision.group(1), me))
            if self.path == "/api/claims":
                if app.leaky:
                    try:
                        return self.send(201, {"title": body["title"], "amount": body["amount"] + 0})
                    except (KeyError, TypeError):
                        return self.send(500, {"error": "boom"})
                title, amount = body.get("title"), body.get("amount")
                if not isinstance(title, str) or not 0 < len(title.strip()) <= 200 or isinstance(amount, bool) or not isinstance(amount, (int, float)) or not 0 < amount < 1e6:
                    return self.send(422, {"error": "Check the title and the amount"})
                return self.send(201, {"title": title.strip(), "amount": amount})
            return self.send(404, {"error": "Not found"})

    return Handler


def serve(leaky=False, port=0):
    """Start in a thread and return (server, base address)."""
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(Claims(leaky)))
    server.daemon_threads = True
    server.block_on_close = False
    server.request_queue_size = 128
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"
