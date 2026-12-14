#!/usr/bin/env python3
"""Demo: a reinvented helper is flagged; a unique definition passes."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "check_new_defs.py"


def check(title, diff_text, expect):
    print(f"\n=== {title} (expected exit {expect}) ===")
    Path("patch.diff").write_text(diff_text)
    p = subprocess.run([sys.executable, str(DETECTOR), "--repo", ".",
                        "--diff-file", "patch.diff"],
                       capture_output=True, text=True)
    print(p.stdout.strip())
    ok = p.returncode == expect
    print(f"-> {'OK' if ok else 'UNEXPECTED'} (got {p.returncode})")
    return ok


def mkdiff(path, *added):
    body = "\n".join("+" + l for l in added)
    return (f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
            f"@@ -0,0 +1,{len(added)} @@\n{body}\n")


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        Path("lib").mkdir()
        Path("lib/money.py").write_text(
            "def format_price(v):\n    return f'${v:.2f}'\n")
        Path("lib/dates.py").write_text("def today():\n    return '2026-01-01'\n")

        results.append(check(
            "REINVENTED: new format_price while one exists",
            mkdiff("src/cart.py", "def format_price(v):", "    return str(v)"), 2))
        results.append(check(
            "UNIQUE: genuinely new definition",
            mkdiff("src/cart.py", "def cart_fingerprint(items):", "    return hash(tuple(items))"), 0))

    print("\n" + ("DEMO PASSED: reinvention flagged, novel code passes."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
