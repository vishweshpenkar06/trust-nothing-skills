"""Unit tests for scripts/check_new_defs.py (stdlib unittest)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_new_defs import analyse, extract_added_defs, find_existing_defs  # noqa: E402,F401  # type: ignore[import-not-found]


def diff_with(path, added_lines):
    body = "\n".join("+" + l for l in added_lines)
    return (f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
            f"@@ -0,0 +1,{len(added_lines)} @@\n{body}\n")


class NewDefTests(unittest.TestCase):
    def test_extract_defs_multilang(self):
        text = diff_with("src/x.py", [
            "def format_price(v):", "class Cart:", "  pass",
        ]) + diff_with("src/y.ts", [
            "export function formatDate(d) {", "const helper = (x) => x;",
        ]) + diff_with("main.go", ["func FormatTotal() {"])
        names = extract_added_defs(text)
        self.assertIn("format_price", names)
        self.assertIn("Cart", names)
        self.assertIn("formatDate", names)
        self.assertIn("helper", names)
        self.assertIn("FormatTotal", names)

    def test_duplicate_candidate_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "lib").mkdir()
            (root / "lib" / "money.py").write_text("def format_price(v):\n    return str(v)\n")
            text = diff_with("src/new.py", ["def format_price(v):", "    return ''"])
            r = analyse(text, root)
            self.assertEqual(r["exit_code"], 2)
            self.assertEqual(r["candidates"]["format_price"], ["lib/money.py"])

    def test_unique_name_clean(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.py").write_text("def other():\n    pass\n")
            text = diff_with("src/new.py", ["def totally_new_thing():", "    pass"])
            r = analyse(text, root)
            self.assertEqual(r["exit_code"], 0)

    def test_changed_file_excluded_from_hits(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "src").mkdir()
            (root / "src" / "new.py").write_text("def thing():\n    pass\n")
            text = diff_with("src/new.py", ["def thing():", "    pass"])
            hits = find_existing_defs(root, "thing", {"src/new.py"})
            self.assertEqual(hits, [])

    def test_no_new_defs_clean(self):
        r = analyse(diff_with("src/a.py", ["x = 1"]), Path("."))
        self.assertEqual(r["exit_code"], 0)


    def test_same_file_duplicate_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "src").mkdir()
            (root / "src" / "m.py").write_text(
                "def thing():\n    pass\n\ndef thing():\n    pass\n")
            text = diff_with("src/m.py", ["def thing():", "    pass"])
            r = analyse(text, root)
            self.assertTrue(any(f["kind"] == "same-file-duplicate"
                                for f in r["findings"]))


    def test_report_justification_acknowledges_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "lib").mkdir()
            (root / "lib" / "money.py").write_text("def format_price(v):\n    pass\n")
            text = diff_with("src/new.py", ["def format_price(v):", "    pass"])
            plain = analyse(text, root)
            acked = analyse(text, root, report_text="New format_price: wire format needs EUR, money.py forces USD.")
            self.assertEqual(plain["exit_code"], 2)
            self.assertEqual(acked["exit_code"], 0)
            self.assertIn("format_price", acked["justified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
