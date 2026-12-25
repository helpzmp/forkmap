#!/usr/bin/env python3
"""ForkMap local viewer server (Python standard library only).

Usage:
    python3 serve.py [events.jsonl] [port]
"""
import json
import os
import sys
import time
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

        def do_POST(self):
            """Human verdict write-back: POST /verdict {"id":"e3","choice":"go|dead|side"}.

            Appends a verdict event to the ledger and to verdicts.jsonl next to
            it, so the agent can read the human's decision before continuing.
            """
            if self.path.split("?", 1)[0] != "/verdict":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except Exception:
                self.send_error(400)
                return
            vid = str(data.get("id", ""))
            choice = str(data.get("choice", ""))
            state = {"go": "main", "dead": "dead", "side": "side"}.get(choice)
            if not vid or not state:
                self.send_error(400)
                return
            title, maxn = vid, 0
            try:
                with open(events_path, encoding="utf-8") as file:
                    for line in file:
                        if not line.strip():
                            continue
                        event = json.loads(line)
                        raw = str(event.get("id", ""))
                        if raw[1:].isdigit():
                            maxn = max(maxn, int(raw[1:]))
                        if event.get("id") == vid:
                            title = event.get("title", vid)
            except OSError:
                pass
            event = {
                "id": f"e{maxn + 1}",
                "parent": vid,
                "title": f"Verdict: {title} -> {choice}",
                "state": state,
                "evidence": f"Human clicked {choice} on the map, {time.strftime('%Y-%m-%d %H:%M:%S')}",
                "verdict_for": vid,
                "verdict": choice,
            }
            line = json.dumps(event, ensure_ascii=False) + "\n"
            with open(events_path, "a", encoding="utf-8") as file:
                file.write(line)
            verdicts_path = os.path.join(os.path.dirname(os.path.abspath(events_path)), "verdicts.jsonl")
            with open(verdicts_path, "a", encoding="utf-8") as file:
                file.write(line)
            body = json.dumps({"ok": True, "event": event}, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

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
    host = os.environ.get("FORKMAP_HOST", "127.0.0.1")
    server = HTTPServer((host, port), make_handler(events_path))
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
