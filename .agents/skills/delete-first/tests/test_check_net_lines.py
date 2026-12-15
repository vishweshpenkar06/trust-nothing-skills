"""Unit tests for scripts/check_net_lines.py (stdlib unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_net_lines import analyse, count_full_diff, parse_numstat  # noqa: E402,F401  # type: ignore[import-not-found]


def rows(*tuples):
    return [{"path": p, "added": a, "removed": r, "binary": False}
            for p, a, r in tuples]


class NetLinesTests(unittest.TestCase):
    def test_parse_numstat(self):
        text = "10\t3\tsrc/a.py\n-\t-\timg.png\n0\t5\tsrc/b.py\n"
        out = parse_numstat(text)
        self.assertEqual(out[0]["added"], 10)
        self.assertTrue(out[1]["binary"])
        self.assertEqual(out[2]["removed"], 5)

    def test_refactor_net_negative_ok(self):
        r = analyse(rows(("a.py", 2, 40)), "refactor")
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["net"], -38)

    def test_refactor_net_positive_warns(self):
        r = analyse(rows(("a.py", 50, 10)), "refactor")
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "net-positive-refactor"
                            for f in r["findings"]))

    def test_fix_purely_additive_large_warns(self):
        r = analyse(rows(("a.py", 150, 0)), "fix")
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "purely-additive-fix"
                            for f in r["findings"]))

    def test_fix_small_additive_ok(self):
        r = analyse(rows(("a.py", 12, 0)), "fix")
        self.assertEqual(r["exit_code"], 0)

    def test_feature_always_ok_but_reports_net(self):
        r = analyse(rows(("a.py", 500, 0)), "feature")
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["net"], 500)

    def test_count_full_diff(self):
        text = "\n".join([
            "diff --git a/src/a.py b/src/a.py",
            "--- a/src/a.py", "+++ b/src/a.py",
            "@@ -1 +1 @@", "-old line", "+new line", "+another",
        ]) + "\n"
        out = count_full_diff(text)
        self.assertEqual(out[0]["added"], 2)
        self.assertEqual(out[0]["removed"], 1)

    def test_empty_diff(self):
        r = analyse([], "refactor")
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["net"], 0)


    def test_fail_on_positive_exits_3(self):
        plain = analyse(rows(("a.py", 50, 10)), "refactor")
        strict = analyse(rows(("a.py", 50, 10)), "refactor", fail_on_positive=True)
        self.assertEqual(plain["exit_code"], 2)
        self.assertEqual(strict["exit_code"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
