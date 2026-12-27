#!/usr/bin/env python3
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

STATE = Path(__file__).with_name("state.json")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path != "/gain":
            self.send_error(404)
            return
        body = json.dumps({"value": [1.0, -0.5], "unit": "gain.apply"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/write":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length) or b"{}")
        current = {"writes": 0, "last": None}
        if STATE.exists():
            current = json.loads(STATE.read_text())
        current["writes"] = int(current.get("writes", 0)) + 1
        current["last"] = payload
        STATE.write_text(json.dumps(current))
        body = json.dumps({"writes": current["writes"]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    server = HTTPServer(("127.0.0.1", 8765), Handler)
    server.allow_reuse_address = True
    server.serve_forever()


if __name__ == "__main__":
    main()
