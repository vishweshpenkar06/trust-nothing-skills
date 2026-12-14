#!/usr/bin/env python3
"""Demo: synthetic looping transcript flagged; healthy one passes."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "session_forensics.py"


def scenario(title, events, expect):
    print(f"\n=== {title} (expected exit {expect}) ===")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "session.jsonl"
        p.write_text("\n".join(json.dumps(e) for e in events) + "\n")
        proc = subprocess.run([sys.executable, str(DETECTOR), str(p)],
                              capture_output=True, text=True)
        print(proc.stdout.strip())
        ok = proc.returncode == expect
        print(f"-> {'OK' if ok else 'UNEXPECTED'} (got {proc.returncode})")
        return ok


def main() -> int:
    loop_events = (
        [{"type": "tool_use", "name": "Read",
          "input": {"file_path": "src/big.py"}}] * 6
        + [{"type": "tool_use", "name": "Bash",
            "input": {"command": "sleep 2; check-status"}}] * 8
        + [{"is_error": True}] * 3
    )
    healthy = [
        {"type": "tool_use", "name": "Read", "input": {"file_path": "src/a.py"}},
        {"type": "tool_use", "name": "Bash", "input": {"command": "pytest -q"}},
        {"usage": {"input_tokens": 1200, "output_tokens": 300}},
        {"content": [{"type": "text", "text": "3 passed"}]},
    ]
    results = [
        scenario("LOOPING session (polls + re-reads + errors)", loop_events, 2),
        scenario("HEALTHY session", healthy, 0),
    ]
    print("\n" + ("DEMO PASSED: loops flagged, healthy session passes."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
