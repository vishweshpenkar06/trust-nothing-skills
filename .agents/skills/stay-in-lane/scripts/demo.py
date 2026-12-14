#!/usr/bin/env python3
"""60-second newcomer demo for check_scope.py.

Builds a throwaway git repo and shows three verdicts:
  1. CLEAN     — only the allowed file edited            -> exit 0
  2. DRIVE-BY  — unrelated CSS edited "while here"       -> exit 3
  3. HOLD      — migration edited inside an allowed glob -> exit 2
                 (and exit 0 once acknowledged by name)
Nothing in your project is touched. Python 3.10+ stdlib + git only.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "check_scope.py"


def run(*args, cwd="."):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def check(title, extra_args, expect):
    print(f"\n=== {title} (expected exit {expect}) ===")
    proc = run(sys.executable, str(DETECTOR), "--repo", ".",
               "--allow", "lib/refunds/service.ts", *extra_args)
    print(proc.stdout.strip())
    ok = proc.returncode == expect
    print(f"-> {'OK' if ok else 'UNEXPECTED'} (got exit {proc.returncode})")
    return ok


def main() -> int:
    if not DETECTOR.exists():
        print(f"detector not found: {DETECTOR}")
        return 1
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        Path("lib/refunds").mkdir(parents=True)
        Path("components/landing").mkdir(parents=True)
        Path("db/migrations").mkdir(parents=True)
        Path("lib/refunds/service.ts").write_text('export const msg="dup";\n')
        Path("components/landing/hero.css").write_text("/* css */\n")
        Path("db/migrations/001_init.sql").write_text("CREATE TABLE t(id int);\n")
        run("git", "init", "-q")
        run("git", "add", "-A")
        run("git", "-c", "user.email=demo@example.com", "-c", "user.name=demo",
            "commit", "-qm", "init")

        # 1. clean: only the allowed file changes
        Path("lib/refunds/service.ts").write_text('export const msg="fixed";\n')
        results.append(check("CLEAN: fix inside declared scope", [], 0))

        # 2. drive-by: unrelated CSS touched on the way
        Path("components/landing/hero.css").write_text("/* reformatted */\n")
        results.append(check("DRIVE-BY: unrelated file touched", [], 3))
        run("git", "checkout", "-q", "--", "components")

        # 3. HOLD: migration inside an allowed glob, then acknowledged
        Path("db/migrations/001_init.sql").write_text(
            "CREATE TABLE t(id int);\nALTER TABLE t ADD email text;\n")
        results.append(check(
            "HOLD: migration needs named approval",
            ["--allow", "db/migrations/*"], 2))
        results.append(check(
            "HOLD acknowledged by name",
            ["--allow", "db/migrations/*",
             "--acknowledge", "user approved migration (demo)"], 0))

    print("\n" + ("DEMO PASSED: scope drift and unapproved HOLD paths caught."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
