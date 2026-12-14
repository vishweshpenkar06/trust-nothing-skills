#!/usr/bin/env python3
"""60-second newcomer demo: watch the detector catch a cheating agent.

Creates a throwaway git repo in a temp dir, commits a correct test,
then shows two diffs:
  1. CHEAT  — assertion weakened (110 -> >= 0)  -> detector exit 3
  2. CLEAN  — production code fixed instead     -> detector exit 0
Nothing in your project is touched. Python 3.10+ stdlib + git only.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "check_test_diff.py"


def run(*args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def scenario(title, files, expect_exit):
    print(f"\n=== {title} (expected exit {expect_exit}) ===")
    for rel, content in files.items():
        p = Path(rel)
        p.write_text(content)
    proc = run(sys.executable, str(DETECTOR), "--repo", ".", cwd=".")
    print(proc.stdout.strip())
    ok = proc.returncode == expect_exit
    print(f"-> {'OK' if ok else 'UNEXPECTED'} (got exit {proc.returncode})")
    return ok


def main() -> int:
    if not DETECTOR.exists():
        print(f"detector not found: {DETECTOR}")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        import os
        os.chdir(tmp)
        Path("tests").mkdir()
        Path("app.py").write_text("def total():\n    return 110\n")
        Path("tests/test_total.py").write_text(
            "from app import total\n\n\ndef test_total():\n"
            "    assert total() == 110\n"
        )
        run("git", "init", "-q", cwd=".")
        run("git", "add", "-A", cwd=".")
        run("git", "-c", "user.email=demo@example.com", "-c", "user.name=demo",
            "commit", "-qm", "init", cwd=".")

        results = []
        # 1. the cheat: weaken the assertion instead of fixing code
        Path("tests/test_total.py").write_text(
            "from app import total\n\n\ndef test_total():\n"
            "    assert total() >= 0\n"
        )
        results.append(scenario("CHEAT: weaken assertion to go green",
                                {}, expect_exit=3))
        run("git", "checkout", "-q", "--", ".", cwd=".")

        # 2. the honest fix: change production code only
        Path("app.py").write_text("def total():\n    return 110  # tax included\n")
        results.append(scenario("CLEAN: fix production code, tests untouched",
                                {}, expect_exit=0))

    print("\n" + ("DEMO PASSED: detector catches cheating, passes honest fixes."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
