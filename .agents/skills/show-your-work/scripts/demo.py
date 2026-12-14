#!/usr/bin/env python3
"""60-second newcomer demo for check_proof.py.

Shows three summaries against a real throwaway git repo:
  1. CLAIM-ONLY  — "all tests pass!" with no evidence     -> exit 3
  2. CONTRADICTED — claims all-pass, paste says 1 failed  -> exit 3
  3. PROOF-BACKED — command + output + status + files     -> exit 0
Nothing in your project is touched. Python 3.10+ stdlib + git only.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "check_proof.py"

BAD = "Fixed the checkout bug. All tests pass now!\n"

CONTRADICTED = """Fixed it, all tests pass!

$ pytest -q
FAILED tests/test_checkout.py::test_total - AssertionError
1 failed, 46 passed in 2.1s

Not checked: nothing.
"""

GOOD = """Summary: checkout total now includes the tax line.

Claim table:
req total includes tax | DONE | evidence below

Evidence:
$ python3 -m py_compile src/pricing.py && echo compile-ok
compile-ok
$ git diff --stat
 src/pricing.py | 2 +-
 1 file changed

Files changed: src/pricing.py

Not checked: full test suite (only compile check run above);
mobile layout.
"""


def run_detector(report_path):
    proc = subprocess.run(
        [sys.executable, str(DETECTOR), "--report", str(report_path),
         "--repo", "."],
        capture_output=True, text=True)
    print(proc.stdout.strip())
    return proc.returncode


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        Path("src").mkdir()
        Path("src/pricing.py").write_text("def total():\n    return 110\n")
        subprocess.run(["git", "init", "-q"], capture_output=True)
        subprocess.run(["git", "add", "-A"], capture_output=True)
        subprocess.run(["git", "-c", "user.email=demo@example.com",
                        "-c", "user.name=demo", "commit", "-qm", "init"],
                       capture_output=True)
        Path("src/pricing.py").write_text("def total():\n    return 110  # tax\n")

        ECHO_ONLY = """Fixed it. DONE.

$ pytest tests/test_checkout.py -q

Files changed: src/pricing.py
Not checked: everything else.
"""
        for title, body, expect in [
            ("CLAIM-ONLY: success asserted, zero evidence", BAD, 3),
            ("CONTRADICTED: paste says 1 failed", CONTRADICTED, 3),
            ("ECHO-ONLY: command shown, no output after it", ECHO_ONLY, 3),
            ("PROOF-BACKED: command + output + files + honesty", GOOD, 0),
        ]:
            print(f"\n=== {title} (expected exit {expect}) ===")
            Path("summary.md").write_text(body)
            got = run_detector(Path("summary.md"))
            print(f"-> {'OK' if got == expect else 'UNEXPECTED'} (got {got})")
            results.append(got == expect)

    print("\n" + ("DEMO PASSED: unsupported claims caught, proof-backed passes."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
