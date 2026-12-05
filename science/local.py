"""Optional loopback-only control surface. Never enabled in static deployments."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import secrets
import subprocess
import sys
from engine import Engine, FLOW
from design import ROOT, dump, spec
from build import local, render

HOST = "127.0.0.1:8543"
TOKEN = secrets.token_hex(32)


class Control(BaseHTTPRequestHandler):
    def reply(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers["Host"] != HOST or self.path != "/":
            self.send_error(404)
            return
        self.reply(render(local(self.server.ledger), TOKEN), "text/html;charset=utf-8")

    def do_POST(self):
        if (
            self.headers["Host"] != HOST
            or self.headers.get("Origin") != "http://" + HOST
            or self.headers.get("X-Lab") != TOKEN
            or self.path != "/"
        ):
            self.send_error(403)
            return
        e = self.server.ledger
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 512:
                raise ValueError()
            req = json.loads(self.rfile.read(size))
            cmd = req["op"]
            ident = req.get("id")
            if cmd == "queue":
                ident = e.queue(spec(req["key"], req["seed"], req["value"]))
            elif cmd in ("cancel", "retry"):
                e.move(
                    ident,
                    "Cancelled" if cmd == "cancel" else FLOW[5],
                    "Local user request",
                )
            elif cmd not in ("status", "work"):
                raise ValueError()
            jobs = e.status()
            busy = self.server.worker and self.server.worker.poll() is None
            if cmd in ("queue", "work", "retry") and not busy:
                self.server.worker = subprocess.Popen(
                    [
                        sys.executable,
                        str(ROOT / "engine.py"),
                        "work",
                        "--home",
                        str(e.home),
                    ]
                )
            self.reply(
                dump(
                    dict(
                        id=ident,
                        jobs=jobs,
                        busy=bool(
                            self.server.worker and self.server.worker.poll() is None
                        ),
                    )
                ),
                "application/json",
            )
        except (TypeError, KeyError, ValueError):
            self.send_error(400)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8543), Control)
    server.ledger = Engine(sys.argv[1] if len(sys.argv) > 1 else "runs")
    server.worker = None
    print("Open http://" + HOST, flush=True)
    server.serve_forever()
