"""Unit tests for scripts/check_shims.py (stdlib unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_shims import analyse_diff  # noqa: E402,F401  # type: ignore[import-not-found]


def diff(added=(), removed=()):
    lines = ["diff --git a/src/a.py b/src/a.py", "--- a/src/a.py",
             "+++ b/src/a.py", "@@ -1 +1 @@"]
    lines += ["-" + l for l in removed]
    lines += ["+" + l for l in added]
    return "\n".join(lines) + "\n"


class ShimTests(unittest.TestCase):
    def test_clean_replace_exit0(self):
        r = analyse_diff(diff(
            added=["def total(items):", "    return sum(items)"],
            removed=["def old_total(items):", "    return legacy_total(items)"],
        ))
        self.assertEqual(r["exit_code"], 0)

    def test_backwards_compat_comment_flagged(self):
        r = analyse_diff(diff(
            added=["    # keep for backwards compatibility"],
            removed=["    return x"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "shim-pattern-added"
                            for f in r["findings"]))

    def test_shim_without_retirement_flagged(self):
        r = analyse_diff(diff(
            added=["def legacy_total(items):  # compatibility shim",
                   "    return total(items)"],
        ))
        kinds = [f["kind"] for f in r["findings"]]
        self.assertIn("shim-without-retirement", kinds)
        self.assertEqual(r["exit_code"], 2)

    def test_legacy_fallback_flagged(self):
        r = analyse_diff(diff(
            added=["    # fallback for legacy path"],
            removed=["    return old()"],
        ))
        self.assertEqual(r["exit_code"], 2)

    def test_empty_diff_clean(self):
        r = analyse_diff("")
        self.assertEqual(r["exit_code"], 0)


    def test_old_implementation_kept_flagged(self):
        r = analyse_diff(diff(
            added=["    # old implementation kept for adapter v1"],
            removed=["    return x"]))
        self.assertEqual(r["exit_code"], 2)


    def test_v1_adapter_flagged(self):
        r = analyse_diff(diff(
            added=["def format_v1_adapter(v):"],
            removed=["    return x"]))
        self.assertEqual(r["exit_code"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
