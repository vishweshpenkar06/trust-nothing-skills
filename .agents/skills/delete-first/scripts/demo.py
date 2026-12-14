#!/usr/bin/env python3
"""Demo: net-negative refactor passes, net-positive refactor warns."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "check_net_lines.py"


def run(*args):
    return subprocess.run(args, capture_output=True, text=True)


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        Path("big.py").write_text("\n".join(f"# line {i}" for i in range(60)) + "\n")
        run("git", "init", "-q")
        run("git", "add", "-A")
        run("git", "-c", "user.email=demo@example.com", "-c", "user.name=demo",
            "commit", "-qm", "init")

        def check(title, mode, expect):
            print(f"\n=== {title} (expected exit {expect}) ===")
            p = run(sys.executable, str(DETECTOR), "--repo", ".", "--mode", mode)
            print(p.stdout.strip())
            ok = p.returncode == expect
            print(f"-> {'OK' if ok else 'UNEXPECTED'} (got {p.returncode})")
            results.append(ok)

        # Shrink: 60 lines -> 5
        Path("big.py").write_text("\n".join(f"# kept {i}" for i in range(5)) + "\n")
        check("SHRINK refactor (net negative)", "refactor", 0)
        run("git", "checkout", "-q", "--", ".")

        # Grow: refactor that adds a wrapper layer (net positive)
        Path("big.py").write_text(
            Path("big.py").read_text() + "\n" + "\n".join(f"# wrapper {i}" for i in range(30)) + "\n")
        check("GROW refactor (net positive)", "refactor", 2)

    print("\n" + ("DEMO PASSED: growth in a refactor is flagged, shrinking passes."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
