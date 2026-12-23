#!/usr/bin/env python3
"""ForkMap local viewer server (Python standard library only).

Usage:
    python3 serve.py [events.jsonl] [port]
"""
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))


def make_handler(events_path):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/live.html"):
                self._send(os.path.join(HERE, "live.html"), "text/html; charset=utf-8")
            elif path == "/events.jsonl":
                self._send(events_path, "text/plain; charset=utf-8")
            else:
                self.send_error(404)

        def _send(self, filepath, content_type):
            try:
                with open(filepath, "rb") as file:
                    body = file.read()
            except OSError:
                body = b""
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def run(events_path="events.jsonl", port=8765):
    events_path = os.path.abspath(os.path.expanduser(events_path))
    parent = os.path.dirname(events_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if not os.path.exists(events_path):
        open(events_path, "a", encoding="utf-8").close()
    server = HTTPServer(("127.0.0.1", port), make_handler(events_path))
    print(f"ForkMap: http://127.0.0.1:{port}/")
    print(f"Events:  {events_path}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nForkMap stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run(
        sys.argv[1] if len(sys.argv) > 1 else "events.jsonl",
        int(sys.argv[2]) if len(sys.argv) > 2 else 8765,
    )
