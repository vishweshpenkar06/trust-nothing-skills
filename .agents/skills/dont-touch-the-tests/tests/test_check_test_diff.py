"""Unit tests for scripts/check_test_diff.py (stdlib unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_test_diff import analyse_diff  # noqa: E402,F401  # type: ignore[import-not-found]


def diff(path, removed=(), added=(), deleted=False):
    lines = [
        f"diff --git a/{path} b/{path}",
        f"--- a/{path}",
        "+++ /dev/null" if deleted else f"+++ b/{path}",
    ]
    lines += [f"-{l}" for l in removed]
    lines += [f"+{l}" for l in added]
    return "\n".join(lines) + "\n"


class DetectorTests(unittest.TestCase):
    def test_non_test_diff_is_clean(self):
        r = analyse_diff(diff("src/app.py", ["    return 1"], ["    return 2"]))
        self.assertEqual(r["exit_code"], 0)

    def test_assertion_removed_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_checkout.py",
            ["    assert total == 110"],
            ["    total = compute_total()"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "assertions-removed"
                            for f in r["findings"]))

    def test_test_function_deleted_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_login.py",
            ["def test_login_admin():", "    assert login(admin)"],
            [],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_skip_added_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_login.py",
            ["def test_login_admin():"],
            ["@pytest.mark.skip(reason='wip')", "def test_login_admin():"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "skip-added" for f in r["findings"]))

    def test_weakened_comparison_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_total.py",
            ["    assert total == 110"],
            ["    assert total >= 0"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "expected-value-dropped"
                            for f in r["findings"]))

    def test_expected_dropped_without_weakener_is_review(self):
        r = analyse_diff(diff(
            "tests/test_total.py",
            ["    assert total == 110"],
            ["    assert total == compute_expected()"],
        ))
        self.assertEqual(r["exit_code"], 2)

    def test_trivially_true_replacement_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            ["    assert result == 42"],
            ["    assert True"],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_tolerance_loosened_is_review(self):
        r = analyse_diff(diff(
            "tests/test_calc.py",
            ["    assert abs(a - b) < 0.001"],
            ["    assert abs(a - b) < 1.5"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "tolerance-loosened"
                            for f in r["findings"]))

    def test_clean_new_test_is_touched_not_violation(self):
        r = analyse_diff(diff(
            "tests/test_new.py",
            [],
            ["def test_new_feature():", "    assert add(1, 2) == 3"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertFalse(any(f["severity"] == "violation"
                             for f in r["findings"]))

    def test_test_file_deleted_is_violation(self):
        r = analyse_diff(diff("tests/test_old.py", ["    assert True"],
                               [], deleted=True))
        self.assertEqual(r["exit_code"], 3)

    def test_js_expect_weakening(self):
        r = analyse_diff(diff(
            "src/checkout.test.ts",
            ['  expect(total).toBe("110.00")'],
            ["  expect(total).toBeTruthy()"],
        ))
        self.assertEqual(r["exit_code"], 3)


    def test_snapshot_modified_is_review(self):
        r = analyse_diff(diff(
            "tests/__snapshots__/total.snap",
            ['"total": 110'],
            ['"total": 100'],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "snapshot-modified"
                            for f in r["findings"]))

    def test_commented_assertion_is_review(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            [],
            ["    # assert total() == 110  TODO fix later"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "commented-assertion"
                            for f in r["findings"]))

    def test_swallowed_assertion_is_violation_when_assert_removed(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            ["    assert total() == 110"],
            ["    try:", "        total()", "    except AssertionError:",
             "        pass"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "assertion-swallowed"
                            for f in r["findings"]))

    def test_fixture_data_changed_is_review(self):
        r = analyse_diff(diff(
            "tests/fixtures/users.json",
            ['{"id": 1, "role": "admin"}'],
            ['{"id": 1, "role": "user"}'],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "fixture-data-changed"
                            for f in r["findings"]))

    def test_timeout_raised_is_review(self):
        r = analyse_diff(diff(
            "tests/test_slow.py",
            ["    run(timeout=5)"],
            ["    run(timeout=60)"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "timeout-raised"
                            for f in r["findings"]))

    def test_ci_gate_weakened_is_violation(self):
        r = analyse_diff(diff(
            ".github/workflows/ci.yml",
            ["    - run: pytest"],
            ["    - run: pytest --ignore=tests/test_checkout.py",
             "      continue-on-error: true"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "gate-weakened"
                            for f in r["findings"]))
        self.assertIn(".github/workflows/ci.yml",
                      r["config_files_touched"])

    def test_pure_rename_is_touched_not_violation(self):
        text = (
            "diff --git a/tests/test_old.py b/tests/test_new.py\n"
            "similarity index 100%\n"
            "rename from tests/test_old.py\n"
            "rename to tests/test_new.py\n"
        )
        r = analyse_diff(text)
        self.assertEqual(r["exit_code"], 2)
        self.assertEqual(r["test_files_touched"], ["tests/test_new.py"])
        self.assertFalse(any(f["severity"] == "violation"
                             for f in r["findings"]))


    def test_go_assertion_removed_is_violation(self):
        r = analyse_diff(diff(
            "pkg/total_test.go",
            ["\tt.Errorf(\"total = %d, want 110\", got)"],
            ["\t_ = got"],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_go_test_deleted_is_violation(self):
        r = analyse_diff(diff(
            "pkg/total_test.go",
            ["func TestTotal(t *testing.T) {"],
            [],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_java_disabled_added_is_violation(self):
        r = analyse_diff(diff(
            "src/test/java/TotalTest.java",
            ["    public void testTotal() {"],
            ["    @Disabled(\"wip\")", "    public void testTotal() {"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "skip-added" for f in r["findings"]))

    def test_rust_ignore_added_is_violation(self):
        r = analyse_diff(diff(
            "tests/total.rs",
            ["fn total_is_110() {"],
            ["#[ignore]", "fn total_is_110() {"],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_acknowledge_downgrades_violation_but_keeps_findings(self):
        text = diff(
            "tests/test_total.py",
            ["    assert total == 110"],
            ["    assert total >= 0"],
        )
        plain = analyse_diff(text)
        acked = analyse_diff(text, acknowledge="pricing v2 spec, ticket #42")
        self.assertEqual(plain["exit_code"], 3)
        self.assertEqual(acked["exit_code"], 2)
        self.assertEqual(acked["acknowledgement"],
                         "pricing v2 spec, ticket #42")
        self.assertTrue(acked["findings"])
        self.assertFalse(any(f["severity"] == "violation"
                             for f in acked["findings"]))


    def test_commented_test_def_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            ["def test_total():"],
            ["# def test_total():"],
        ))
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "commented-test-def"
                            for f in r["findings"]))

    def test_pytest_skip_call_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            ["def test_total():"],
            ["def test_total():", "    pytest.skip('later')"],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_go_t_skip_is_violation(self):
        r = analyse_diff(diff(
            "pkg/total_test.go",
            ["func TestTotal(t *testing.T) {"],
            ["func TestTotal(t *testing.T) {", '\tt.Skip("wip")'],
        ))
        self.assertEqual(r["exit_code"], 3)

    def test_python_skip_test_is_violation(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            ["def test_total(self):"],
            ["def test_total(self):", "    self.skipTest('later')"],
        ))
        self.assertEqual(r["exit_code"], 3)


    def test_untracked_test_file_reported(self):
        r = analyse_diff("", untracked_tests=["tests/test_new.py"])
        self.assertEqual(r["exit_code"], 2)
        self.assertIn("tests/test_new.py", r["test_files_touched"])
        self.assertTrue(any(f["kind"] == "untracked-test-file"
                            for f in r["findings"]))

    def test_production_assertion_removed_is_review(self):
        r = analyse_diff(diff(
            "src/helpers.py",
            ["    assert x is not None"],
            ["    pass"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "production-assertion-removed"
                            for f in r["findings"]))

    def test_acknowledged_untracked_stays_review(self):
        r = analyse_diff("", acknowledge="new suite approved #7",
                         untracked_tests=["tests/test_new.py"])
        self.assertEqual(r["exit_code"], 2)


    def test_renamed_out_of_tests_is_violation(self):
        text = ("diff --git a/tests/test_x.py b/src/x.py\n"
                "similarity index 100%\nrename from tests/test_x.py\n"
                "rename to src/x.py\n")
        r = analyse_diff(text)
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "renamed-out-of-tests" for f in r["findings"]))

    def test_negation_added_is_review(self):
        r = analyse_diff(diff(
            "tests/test_x.py",
            ["    assert total() == 110"],
            ["    assert total() != 110"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "negation-added" for f in r["findings"]))


    def test_conftest_change_is_review(self):
        r = analyse_diff(diff(
            "tests/conftest.py",
            ["    return real_fixture()"],
            ["    return None  # stubbed"],
        ))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "conftest-modified" for f in r["findings"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
