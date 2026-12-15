"""Unit tests for scripts/check_proof.py (stdlib unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from check_proof import analyse_report  # noqa: E402,F401  # type: ignore[import-not-found]

GOOD = """Summary: fixed tax line.

Claim table:
req total includes tax | DONE | evidence below

Evidence:
$ pytest tests/test_checkout.py -q
3 passed in 0.42s

Files changed: src/pricing.py

Not checked: full suite; mobile layout.
"""

BAD = "Fixed the checkout bug. All tests pass now. Trust me.\n"


class ProofTests(unittest.TestCase):
    def test_good_report_exit0(self):
        r = analyse_report(GOOD)
        self.assertEqual(r["exit_code"], 0, r["findings"])

    def test_claim_without_evidence_exit3(self):
        r = analyse_report(BAD)
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "claim-without-evidence"
                            for f in r["findings"]))

    def test_missing_not_checked_warns(self):
        text = GOOD.replace("Not checked: full suite; mobile layout.\n", "")
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "missing-not-checked"
                            for f in r["findings"]))

    def test_missing_status_words_warns(self):
        text = GOOD.replace("DONE", "finished")
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 2)

    def test_contradicted_all_pass_exit3(self):
        text = (GOOD + "\nAll tests pass!\n```\n1 failed, 46 passed\n```\n")
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "contradicted-claim"
                            for f in r["findings"]))

    def test_files_not_reported_exit3(self):
        text = GOOD.replace("src/pricing.py", "src/other.py")
        r = analyse_report(text, changed_files=["src/pricing.py"])
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "files-not-reported"
                            for f in r["findings"]))

    def test_files_reported_by_basename_ok(self):
        r = analyse_report(GOOD, changed_files=["deep/src/pricing.py"])
        self.assertEqual(r["exit_code"], 0, r["findings"])

    def test_no_claims_no_evidence_needed_exit0_except_honesty(self):
        # Pure discussion: no completion claim -> only honesty warning
        # applies if triggers... claims absent => no violation path.
        r = analyse_report("Here is an idea: maybe cache the query.\n"
                           "Not checked: nothing implemented.\n")
        self.assertEqual(r["exit_code"], 0, r["findings"])

    def test_evidence_without_command_warns(self):
        text = """Fixed it. DONE.

```
some output without any command
second line
third line
```

Not checked: everything else.
"""
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(any(f["kind"] == "missing-command"
                            for f in r["findings"]))


    def test_echoed_command_without_output_is_not_evidence(self):
        text = """Fixed it. DONE.

$ pytest tests/test_checkout.py -q

Files changed: src/pricing.py
Not checked: everything else.
"""
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 3)
        self.assertTrue(any(f["kind"] == "claim-without-evidence"
                            for f in r["findings"]))

    def test_discussion_how_it_works_is_not_a_claim(self):
        text = ("Here is how it works: the cache key includes the "
                "tenant id.\nNot checked: nothing implemented.\n")
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 0, r["findings"])

    def test_extensionless_file_can_be_reported(self):
        text = GOOD.replace("src/pricing.py", "Dockerfile")
        r = analyse_report(text, changed_files=["Dockerfile"])
        self.assertEqual(r["exit_code"], 0, r["findings"])

    def test_strict_upgrades_warnings_to_violations(self):
        text = GOOD.replace("Not checked: full suite; mobile layout.\n", "")
        plain = analyse_report(text)
        strict = analyse_report(text, strict=True)
        self.assertEqual(plain["exit_code"], 2)
        self.assertEqual(strict["exit_code"], 3)


    def test_basename_substring_does_not_count_as_reported(self):
        # report mentions data.py; changed file is a.py — must NOT pass
        text = GOOD.replace("src/pricing.py", "src/data.py")
        r = analyse_report(text, changed_files=["src/a.py"])
        self.assertEqual(r["exit_code"], 3)


    def test_output_after_blank_lines_counts(self):
        text = ("Fixed. DONE.\n\n$ pytest tests/test_checkout.py -q\n"
                "\n\n\n\n3 passed in 0.4s\n\n"
                "Files changed: src/pricing.py\nNot checked: full suite.\n")
        r = analyse_report(text)
        self.assertEqual(r["exit_code"], 0, r["findings"])


    def test_placeholder_evidence_flagged(self):
        text = (GOOD + "\n```\n$ pytest -q\nTODO paste output here\n```\n")
        r = analyse_report(text)
        self.assertTrue(any(f["kind"] == "placeholder-evidence"
                            for f in r["findings"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
