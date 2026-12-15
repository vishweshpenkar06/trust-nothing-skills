"""Unit tests for scripts/check_scope.py (stdlib unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_scope import (  # noqa: E402,F401  # type: ignore[import-not-found]
    analyse,
    classify,
    is_high_risk,
    parse_diff_paths,
    parse_scope_file,
    repo_relative,
)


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


    def test_baseline_paths_excluded_from_verdict(self):
        r = analyse(["src/app.py", "src/unrelated_dirty.py"],
                    ["src/app.py"], [], baseline=["src/unrelated_dirty.py"])
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["pre_existing"], ["src/unrelated_dirty.py"])

    def test_acknowledge_downgrades_hold_to_clean_with_record(self):
        changed = ["db/migrations/2026_add_email.sql"]
        plain = analyse(changed, ["db/migrations/*"], [])
        acked = analyse(changed, ["db/migrations/*"], [],
                        acknowledge="user approved migration 2026-12-14")
        self.assertEqual(plain["exit_code"], 2)
        self.assertEqual(acked["exit_code"], 0)
        self.assertEqual(acked["acknowledged"], changed)
        self.assertEqual(acked["acknowledgement"],
                         "user approved migration 2026-12-14")

    def test_acknowledge_does_not_excuse_out_of_scope(self):
        r = analyse(["src/other.py"], ["src/app.py"], [],
                    acknowledge="user said go ahead")
        self.assertEqual(r["exit_code"], 3)

    def test_scope_file_parsing(self):
        text = "# my scope\nsrc/app.py\n\n  src/lib/*  \n# tests too\ntests/\n"
        self.assertEqual(parse_scope_file(text),
                         ["src/app.py", "src/lib/*", "tests/"])

    def test_new_high_risk_samples(self):
        for p in [".aws/config", "home/.ssh/id_rsa", "prod.tfstate.backup",
                  "config/credentials.json", "src/login_handler.py",
                  "app/auth_middleware.py", ".envrc"]:
            self.assertTrue(is_high_risk(p), p)

    def test_diff_content_cannot_spoof_header_path(self):
        text = "\n".join([
            "diff --git a/src/a.py b/src/a.py",
            "--- a/src/a.py",
            "+++ b/src/a.py",
            "@@ -1,2 +1,2 @@",
            "--- a/src/fake.py",
            "+++ b/src/fake.py",
            " x",
        ]) + "\n"
        self.assertEqual(parse_diff_paths(text), ["src/a.py"])


    def test_repo_relative_meta_files(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(repo_relative(f"{d}/scope.txt", d), "scope.txt")
            self.assertIsNone(repo_relative("/etc/hosts", d))


    def test_author_py_not_false_positive_auth(self):
        self.assertFalse(is_high_risk("src/author.py"))
        self.assertFalse(is_high_risk("src/authors/books.ts"))
        self.assertTrue(is_high_risk("src/auth.py"))
        self.assertTrue(is_high_risk("app/auth_middleware.py"))


    def test_ignore_patterns_exclude_files(self):
        r = analyse(["src/app.py", "logs/debug.log"], ["src/app.py"], [],
                    ignore=["logs/*"])
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["ignored"], ["logs/debug.log"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
