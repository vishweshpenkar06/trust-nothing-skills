"""Unit tests for scripts/check_scope.py (stdlib unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_scope import analyse, classify, is_high_risk, parse_diff_paths  # noqa: E402,F401  # type: ignore[import-not-found]


class ClassifyTests(unittest.TestCase):
    def test_all_in_scope_exit0(self):
        r = analyse(["lib/refunds/service.ts"], ["lib/refunds/service.ts"], [])
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["in_scope"], ["lib/refunds/service.ts"])

    def test_out_of_scope_exit3(self):
        r = analyse(["components/landing/hero.css"],
                    ["lib/refunds/service.ts"], [])
        self.assertEqual(r["exit_code"], 3)
        self.assertEqual(r["out_of_scope"], ["components/landing/hero.css"])

    def test_no_allow_everything_out(self):
        r = analyse(["src/app.py"], [], [])
        self.assertEqual(r["exit_code"], 3)

    def test_directory_glob(self):
        cats = classify(["tests/test_a.py", "tests/sub/test_b.py"],
                        ["tests/"], [])
        self.assertEqual(len(cats["in_scope"]), 2)

    def test_star_glob(self):
        cats = classify(["lib/refunds/service.ts"], ["lib/refunds/*"], [])
        self.assertEqual(cats["in_scope"], ["lib/refunds/service.ts"])

    def test_bare_filename_pattern_any_depth(self):
        cats = classify(["a/b/service.ts"], ["service.ts"], [])
        self.assertEqual(cats["in_scope"], ["a/b/service.ts"])

    def test_denied_beats_allow(self):
        cats = classify(["src/app.py"], ["src/*"], ["src/app.py"])
        self.assertEqual(cats["denied"], ["src/app.py"])

    def test_high_risk_inside_scope_is_hold_exit2(self):
        r = analyse(["db/migrations/2026_add_email.sql"],
                    ["db/migrations/*"], [])
        self.assertEqual(r["exit_code"], 2)
        self.assertEqual(r["hold"], ["db/migrations/2026_add_email.sql"])

    def test_high_risk_outside_scope_exit3_and_flagged(self):
        r = analyse([".github/workflows/ci.yml"], ["src/*"], [])
        self.assertEqual(r["exit_code"], 3)
        self.assertEqual(r["high_risk_out_of_scope"],
                         [".github/workflows/ci.yml"])

    def test_deleted_file_paths_classify_like_edits(self):
        cats = classify(["src/old.py"], ["src/*"], [])
        self.assertEqual(cats["in_scope"], ["src/old.py"])


class HighRiskTests(unittest.TestCase):
    def test_high_risk_paths(self):
        for p in [".env", ".env.local", "certs/server.pem",
                  "migrations/001_init.sql", "db/schema.prisma",
                  ".github/workflows/ci.yml", "Dockerfile",
                  "package-lock.json", "src/auth/session.ts",
                  "billing/invoice.py", "config/aws_secret_key.txt"]:
            self.assertTrue(is_high_risk(p), p)

    def test_normal_paths_not_high_risk(self):
        for p in ["src/app.py", "lib/refunds/service.ts", "README.md",
                  "tests/test_app.py", "src/components/Button.tsx"]:
            self.assertFalse(is_high_risk(p), p)


class ParseDiffTests(unittest.TestCase):
    def test_modify_and_delete_and_rename(self):
        text = "\n".join([
            "diff --git a/src/a.py b/src/a.py",
            "--- a/src/a.py",
            "+++ b/src/a.py",
            "@@ -1 +1 @@",
            "-x",
            "+y",
            "diff --git a/src/gone.py b/src/gone.py",
            "--- a/src/gone.py",
            "+++ /dev/null",
            "@@ -1 +0 @@",
            "-z",
            "diff --git a/src/old.py b/src/new.py",
            "similarity index 100%",
            "rename from src/old.py",
            "rename to src/new.py",
        ]) + "\n"
        self.assertEqual(parse_diff_paths(text),
                         ["src/a.py", "src/gone.py", "src/new.py"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
