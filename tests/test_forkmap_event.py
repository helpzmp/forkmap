import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "forkmap_event.py"


class ForkMapEventTest(unittest.TestCase):
    def run_tool(self, events, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), "--events", str(events), *args],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_add_fork_and_check(self):
        with tempfile.TemporaryDirectory() as directory:
            events = Path(directory) / "events.jsonl"
            first = self.run_tool(
                events, "add", "--title", "Service is down", "--state", "confirmed",
                "--evidence", "Users report timeouts",
            )
            self.assertEqual(first.returncode, 0, first.stderr)
            fork = self.run_tool(
                events, "fork",
                "--branch", "Read logs|May reveal the cause",
                "--branch", "Check resources|CPU may be saturated",
            )
            self.assertEqual(fork.returncode, 0, fork.stderr)
            rows = [json.loads(line) for line in events.read_text().splitlines()]
            self.assertEqual([row["id"] for row in rows], ["e1", "e2", "e3"])
            self.assertEqual([row["parent"] for row in rows], [None, "e1", "e1"])
            self.assertEqual([row["state"] for row in rows[1:]], ["pending", "pending"])
            check = self.run_tool(events, "check")
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertTrue(json.loads(check.stdout)["ok"])

    def test_secret_like_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            events = Path(directory) / "events.jsonl"
            result = self.run_tool(
                events, "add", "--title", "Found config", "--state", "confirmed",
                "--evidence", "password=do-not-store-this",
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(events.exists())


if __name__ == "__main__":
    unittest.main()
