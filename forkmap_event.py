#!/usr/bin/env python3
"""Append validated ForkMap events without hand-writing JSON.

Examples:
    python3 forkmap_event.py --events events.jsonl add \
      --title "Check process" --state main --evidence "Process is alive"

    python3 forkmap_event.py --events events.jsonl fork \
      --parent e3 \
      --branch "Read logs|May reveal the timeout cause" \
      --branch "Check resources|CPU or disk may be saturated"
"""
import argparse
import json
import os
import re
import sys

STATES = {"confirmed", "main", "side", "pending", "dead"}
SECRET_LIKE = re.compile(
    r"(\$S\$|\$2[aby]\$|BEGIN [A-Z ]*PRIVATE KEY|"
    r"(?:password|passwd|api[_-]?key|access[_-]?token)\s*[:=]\s*\S+)",
    re.IGNORECASE,
)


def load_events(path):
    if not os.path.exists(path):
        return []
    events = []
    with open(path, encoding="utf-8") as file:
        for number, line in enumerate(file, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{number} is not valid JSON: {error}") from error
            for field in ("id", "title", "state", "evidence", "parent"):
                if field not in event:
                    raise ValueError(f"{path}:{number} is missing {field!r}")
            if event["state"] not in STATES:
                raise ValueError(f"{path}:{number} has unknown state {event['state']!r}")
            events.append(event)
    ids = [event["id"] for event in events]
    if len(ids) != len(set(ids)):
        raise ValueError("event ledger contains duplicate IDs; fix it before appending")
    known = set(ids)
    for event in events:
        if event["parent"] is not None and event["parent"] not in known:
            raise ValueError(f"{event['id']} points to missing parent {event['parent']}")
    return events


def validate_text(label, value, limit):
    value = " ".join(value.strip().split())
    if not value:
        raise ValueError(f"{label} must not be empty")
    if len(value) > limit:
        raise ValueError(f"{label} is too long ({len(value)} > {limit} characters)")
    if SECRET_LIKE.search(value):
        raise ValueError(f"{label} looks like it contains a secret; describe the finding, not the secret")
    return value


def next_number(events):
    numbers = []
    for event in events:
        match = re.fullmatch(r"e(\d+)", str(event["id"]))
        if match:
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def append_events(path, new_events):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "a", encoding="utf-8") as file:
        for event in new_events:
            file.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")


def build_event(events, title, state, evidence, parent):
    if state not in STATES:
        raise ValueError(f"unknown state {state!r}; choose one of {sorted(STATES)}")
    known = {event["id"] for event in events}
    if parent is None and events:
        parent = events[-1]["id"]
    if parent is not None and parent not in known:
        raise ValueError(f"parent {parent!r} is not in the ledger")
    return {
        "id": f"e{next_number(events)}",
        "title": validate_text("title", title, 80),
        "state": state,
        "evidence": validate_text("evidence", evidence, 240),
        "parent": parent,
    }


def command_add(args):
    events = load_events(args.events)
    event = build_event(events, args.title, args.state, args.evidence, args.parent)
    append_events(args.events, [event])
    print(json.dumps(event, ensure_ascii=False))
    return 0


def command_fork(args):
    if len(args.branch) < 2:
        raise ValueError("fork needs at least two --branch values")
    events = load_events(args.events)
    if not events:
        raise ValueError("cannot fork an empty ledger; add the first event first")
    parent = args.parent or events[-1]["id"]
    new_events = []
    working = list(events)
    for branch in args.branch:
        if "|" not in branch:
            raise ValueError("each --branch must use 'Title|Evidence'")
        title, evidence = branch.split("|", 1)
        event = build_event(working, title, "pending", evidence, parent)
        new_events.append(event)
        working.append(event)
    append_events(args.events, new_events)
    for event in new_events:
        print(json.dumps(event, ensure_ascii=False))
    return 0


def command_check(args):
    events = load_events(args.events)
    numbers = sorted(
        int(match.group(1))
        for event in events
        if (match := re.fullmatch(r"e(\d+)", str(event["id"])))
    )
    gaps = []
    if numbers:
        gaps = [f"e{number}" for number in range(min(numbers), max(numbers) + 1) if number not in numbers]
    result = {"events": len(events), "gaps": gaps, "ok": not gaps}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Append validated events to a ForkMap ledger.")
    parser.add_argument("--events", default="events.jsonl", help="event JSONL file")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add = subparsers.add_parser("add", help="append one event")
    add.add_argument("--title", required=True)
    add.add_argument("--state", required=True, choices=sorted(STATES))
    add.add_argument("--evidence", required=True)
    add.add_argument("--parent", help="parent event ID; defaults to the latest event")
    add.set_defaults(func=command_add)

    fork = subparsers.add_parser("fork", help="append pending branches from one parent")
    fork.add_argument("--parent", help="parent event ID; defaults to the latest event")
    fork.add_argument("--branch", action="append", required=True, help="'Title|Evidence'; repeat for each branch")
    fork.set_defaults(func=command_fork)

    check = subparsers.add_parser("check", help="validate the ledger")
    check.set_defaults(func=command_check)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError) as error:
        print(f"forkmap_event: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
