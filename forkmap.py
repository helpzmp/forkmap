#!/usr/bin/env python3
"""One-command ForkMap launcher.

Examples:
    python3 forkmap.py
    python3 forkmap.py --demo
    python3 forkmap.py --events runs/my-run.jsonl --port 8765
"""
import argparse
import os
import socket
import threading
import time
import webbrowser

from serve import run

HERE = os.path.dirname(os.path.abspath(__file__))


def free_port(preferred):
    for port in range(preferred, preferred + 50):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"No free port found from {preferred} to {preferred + 49}")


def main():
    parser = argparse.ArgumentParser(description="Start ForkMap and open it in your browser.")
    parser.add_argument("--events", default="events.jsonl", help="event JSONL file (default: events.jsonl)")
    parser.add_argument("--port", type=int, default=8765, help="preferred local port (default: 8765)")
    parser.add_argument("--demo", action="store_true", help="use the bundled demo events")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser")
    args = parser.parse_args()

    events = os.path.join(HERE, "examples", "demo-events.jsonl") if args.demo else args.events
    port = free_port(args.port)
    url = f"http://127.0.0.1:{port}/"

    if not args.no_browser and os.environ.get("FORKMAP_NO_BROWSER") != "1":
        def open_browser():
            time.sleep(0.4)
            webbrowser.open(url)
        threading.Thread(target=open_browser, daemon=True).start()

    run(events, port)


if __name__ == "__main__":
    main()
