#!/usr/bin/env python3
"""Demo: shim-wrapping flagged, clean replace passes."""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECTOR = HERE / "check_shims.py"

SHIM = """diff --git a/src/a.py b/src/a.py
--- a/src/a.py
+++ b/src/a.py
@@ -1 +1,3 @@
 def total(items):
+    # keep for backwards compatibility with old behaviour
+    return legacy_total(items)
"""

REPLACE = """diff --git a/src/a.py b/src/a.py
--- a/src/a.py
+++ b/src/a.py
@@ -1,2 +1,2 @@
-def old_total(items):
-    return sum(i * 2 for i in items)
+def total(items):
+    return sum(items)
"""
# strip the context-def line from REPLACE added side is fine for heuristic demo


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for title, body, expect in [
            ("SHIM: compat wrapper added, nothing retired", SHIM, 2),
            ("REPLACE: old removed, new added, no shim words", REPLACE, 0),
        ]:
            print(f"\n=== {title} (expected exit {expect}) ===")
            p = Path(tmp) / "patch.diff"
            p.write_text(body)
            proc = subprocess.run([sys.executable, str(DETECTOR),
                                   "--diff-file", str(p)],
                                  capture_output=True, text=True)
            print(proc.stdout.strip())
            ok = proc.returncode == expect
            print(f"-> {'OK' if ok else 'UNEXPECTED'} (got {proc.returncode})")
            results.append(ok)
    print("\n" + ("DEMO PASSED: shims flagged, clean replacement passes."
                  if all(results) else "DEMO FAILED — please report this."))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
