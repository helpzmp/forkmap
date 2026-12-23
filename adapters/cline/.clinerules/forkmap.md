# ForkMap adapter for Cline

Use ForkMap as the visible construction map for this task. The human owns
direction and speed; Cline runs the work and reports evidence.

## Before starting

- Use the event file named by the user. If none is named, use `events.jsonl`
  in the workspace root.
- Do not edit the event JSONL by hand. Append events only through
  `forkmap_event.py` from the ForkMap folder.
- Read the user's goal and forbidden zone before acting. Never widen the
  forbidden zone yourself.

## Reporting each step

After every meaningful step, append one event before reporting it in chat:

```bash
python3 /path/to/forkmap/forkmap_event.py --events events.jsonl add \
  --title "Plain-language step title" \
  --state confirmed \
  --evidence "One sentence saying what this step proved"
```

States:

- `confirmed`: verified fact or completed step
- `main`: current main route
- `side`: useful side branch, parked for now
- `pending`: fork waiting for the human's decision
- `dead`: route proven unusable; keep it on the map

Titles must be plain language a non-specialist can judge. Evidence must say
what was proved, not merely what command ran.

## Forks and stopping

When one result creates multiple plausible next moves, record all branches at
once, then stop and ask the human to choose:

```bash
python3 /path/to/forkmap/forkmap_event.py --events events.jsonl fork \
  --branch "Read logs|May reveal the timeout cause" \
  --branch "Check resources|CPU or disk may be saturated"
```

Do not start a pending branch before the human chooses it. Also stop when you
hit the forbidden zone, evidence contradicts the plan, or the human says stop.

## Safety

- Never put passwords, hashes, tokens, private keys, or credential values in
  titles or evidence. Write "credential found" or "credential not found".
- A dead end still gets an event, with the reason it died.
- If the adapter rejects an event, fix the report; do not bypass it by
  editing the JSONL directly.
