# Agent adapters

## Cline

Copy `adapters/cline/.clinerules/forkmap.md` into your project's
`.clinerules/` folder, then replace `/path/to/forkmap` in that file with the
folder containing this repository.

Start the map:

```bash
python3 forkmap.py --events events.jsonl
```

Cline will append each step through `forkmap_event.py`. The adapter assigns
IDs, links parents, validates states, creates pending forks, and rejects
secret-looking text before it reaches the ledger.

## Other agents

Any agent that can run a shell command can use the same adapter:

```bash
python3 forkmap_event.py --events events.jsonl add \
  --title "Check process" \
  --state main \
  --evidence "Process is alive, so the service did not fully exit"
```

Create a decision fork:

```bash
python3 forkmap_event.py --events events.jsonl fork \
  --branch "Read logs|May reveal the timeout cause" \
  --branch "Check resources|CPU or disk may be saturated"
```

Validate a ledger:

```bash
python3 forkmap_event.py --events events.jsonl check
```
