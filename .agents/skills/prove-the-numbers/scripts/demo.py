#!/usr/bin/env python3
"""Demo: gate blocks a DELETE, reconcile catches a silently wrong sum."""
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "prove_numbers.py"


def run(*args):
    return subprocess.run([sys.executable, str(DETECTOR), *args],
                          capture_output=True, text=True)


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        def scenario(title, proc, expect):
            print(f"\n=== {title} (expected exit {expect}) ===")
            print(proc.stdout.strip())
            ok = proc.returncode == expect
            print(f"-> {'OK' if ok else 'UNEXPECTED'} (got {proc.returncode})")
            results.append(ok)

        scenario("GATE blocks DELETE",
                 run("gate", "--sql", "DELETE FROM orders WHERE id=1"), 3)
        scenario("GATE allows SELECT with 'delete' in a literal",
                 run("gate", "--sql", "SELECT * FROM orders WHERE note='delete me'"), 0)

        a, b = Path(tmp) / "a.db", Path(tmp) / "b.db"
        for path, total in [(a, 30.5), (b, 30.5)]:
            c = sqlite3.connect(path)
            c.execute("CREATE TABLE orders(id INTEGER, total REAL)")
            c.executemany("INSERT INTO orders VALUES(?,?)",
                          [(1, 10.0), (2, total - 10.0)])
            c.commit(); c.close()
        scenario("RECONCILE identical copies",
                 run("reconcile", "--a", str(a), "--b", str(b), "--table", "orders"), 0)

        c = sqlite3.connect(b)
        c.execute("UPDATE orders SET total = total + 100 WHERE id = 2")
        c.commit(); c.close()
        scenario("RECONCILE after silent corruption (+100)",
                 run("reconcile", "--a", str(a), "--b", str(b), "--table", "orders"), 3)

    print("\n" + ("DEMO PASSED: mutations blocked, drift caught by reconciliation."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
