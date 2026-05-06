#!/usr/bin/env python3
"""Proxy local mínimo para BSD API (resolve bloqueio CORS no browser)."""

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json
import os

HOST = os.getenv("BSD_PROXY_HOST", "127.0.0.1")
PORT = int(os.getenv("BSD_PROXY_PORT", "8787"))
DEFAULT_BASE = os.getenv("BSD_BASE_URL", "https://sports.bzzoiro.com/api")


def cors(handler: BaseHTTPRequestHandler) -> None:
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, X-BSD-Token, X-BSD-Base")


class ProxyHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        cors(self)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/health":
            self.send_response(200)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "service": "bsd_proxy"}).encode("utf-8"))
            return

        if parsed.path.startswith("/api/events/"):
            self._handle_event_detail(parsed)
            return

        if parsed.path != "/api/events":
            self.send_response(404)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Use /api/events ou /health"}).encode("utf-8"))
            return

        query = parse_qs(parsed.query)
        params = {
            "limit": query.get("limit", ["100"])[0],
            "tz": query.get("tz", ["Europe/Lisbon"])[0],
        }
        for k in ("date", "from", "to"):
            if query.get(k):
                params[k] = query[k][0]

        token = self.headers.get("X-BSD-Token", "").strip()
        if not token:
            self.send_response(400)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Falta X-BSD-Token no pedido"}).encode("utf-8"))
            return

        base = self.headers.get("X-BSD-Base", DEFAULT_BASE).strip().rstrip("/")
        url = f"{base}/events/?{urlencode(params)}"

        req = Request(url, headers={"Authorization": f"Token {token}", "Accept": "application/json"})
        try:
            with urlopen(req, timeout=30) as response:
                raw = response.read()
                status = response.status
                ctype = response.headers.get("Content-Type", "application/json")

            self.send_response(status)
            cors(self)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(raw)
        except HTTPError as e:
            self.send_response(e.code)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            body = e.read().decode("utf-8", errors="ignore")
            self.wfile.write(json.dumps({"error": "BSD HTTP error", "status": e.code, "body": body}).encode("utf-8"))
        except URLError as e:
            self.send_response(502)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "BSD unreachable", "detail": str(e)}).encode("utf-8"))

    def _handle_event_detail(self, parsed):
        event_id = parsed.path.rsplit("/", 1)[-1].strip()
        if not event_id:
            self.send_response(400)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Event ID em falta"}).encode("utf-8"))
            return

        token = self.headers.get("X-BSD-Token", "").strip()
        if not token:
            self.send_response(400)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Falta X-BSD-Token no pedido"}).encode("utf-8"))
            return

        base = self.headers.get("X-BSD-Base", DEFAULT_BASE).strip().rstrip("/")
        url = f"{base}/events/{event_id}/"
        req = Request(url, headers={"Authorization": f"Token {token}", "Accept": "application/json"})
        try:
            with urlopen(req, timeout=30) as response:
                raw = response.read()
                status = response.status
                ctype = response.headers.get("Content-Type", "application/json")
            self.send_response(status)
            cors(self)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(raw)
        except HTTPError as e:
            self.send_response(e.code)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            body = e.read().decode("utf-8", errors="ignore")
            self.wfile.write(json.dumps({"error": "BSD HTTP error", "status": e.code, "body": body}).encode("utf-8"))
        except URLError as e:
            self.send_response(502)
            cors(self)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "BSD unreachable", "detail": str(e)}).encode("utf-8"))


def run():
    server = HTTPServer((HOST, PORT), ProxyHandler)
    print(f"BSD proxy a correr em http://{HOST}:{PORT}")
    print("Health: /health")
    server.serve_forever()


if __name__ == "__main__":
    run()
