"""Unit tests for scripts/session_forensics.py (stdlib unittest)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from session_forensics import analyse_lines  # noqa: E402,F401  # type: ignore[import-not-found]


def lines(*objs):
    return [json.dumps(o) for o in objs]


class ForensicsTests(unittest.TestCase):
    def test_loop_detected_from_repeated_commands(self):
        ev = [{"type": "tool_use", "name": "Bash",
               "input": {"command": "sleep 5 && check-status"}}] * 4
        r = analyse_lines(lines(*ev))
        self.assertEqual(r["exit_code"], 2)
        self.assertEqual(r["loops"][0]["repeats"], 4)

    def test_healthy_session_clean(self):
        r = analyse_lines(lines(
            {"type": "tool_use", "name": "Read",
             "input": {"file_path": "src/a.py"}},
            {"type": "tool_use", "name": "Bash",
             "input": {"command": "pytest -q"}},
            {"type": "assistant", "content": [{"type": "text",
                                                "text": "3 passed"}]},
        ))
        self.assertEqual(r["exit_code"], 0, r["loops"])

    def test_repeated_reads_flagged(self):
        ev = [{"type": "tool_use", "name": "Read",
               "input": {"file_path": "big/file.ts"}}] * 5
        r = analyse_lines(lines(*ev))
        self.assertEqual(r["exit_code"], 2)
        self.assertEqual(r["repeated_reads"][0]["reads"], 5)

    def test_tokens_not_double_counted(self):
        r = analyse_lines(lines(
            {"usage": {"input_tokens": 100, "output_tokens": 50}},
        ))
        self.assertEqual(r["tokens_recorded"], 150)

    def test_errors_and_bad_lines_counted(self):
        raw = lines({"is_error": True}, {"ok": 1})
        raw.append("not json at all")
        r = analyse_lines(raw)
        self.assertEqual(r["error_events"], 1)
        self.assertEqual(r["skipped_bad_lines"], 1)
        self.assertEqual(r["parsed_lines"], 2)

    def test_claim_phrases_counted(self):
        r = analyse_lines(lines(
            {"content": [{"text": "All tests pass, done!"}]},
        ))
        self.assertGreaterEqual(r["claim_phrases"], 1)


    def test_empty_transcript_flagged(self):
        r = analyse_lines(["", "not json"])
        self.assertEqual(r["exit_code"], 2)
        self.assertEqual(r["verdict"], "EMPTY-TRANSCRIPT")


    def test_nonconsecutive_repeats_flagged(self):
        ev = []
        for i in range(6):
            ev.append({"type": "tool_use", "name": "Bash",
                       "input": {"command": "check-status"}})
            ev.append({"type": "tool_use", "name": "Read",
                       "input": {"file_path": f"f{i}.py"}})
        r = analyse_lines(lines(*ev))
        self.assertEqual(r["exit_code"], 2)
        self.assertTrue(r["repeated_commands"])

    def test_total_tokens_preferred_not_summed(self):
        r = analyse_lines(lines(
            {"usage": {"input_tokens": 100, "output_tokens": 50,
                       "total_tokens": 150}},
        ))
        self.assertEqual(r["tokens_recorded"], 150)


    def test_zero_total_falls_back_to_splits(self):
        r = analyse_lines(lines(
            {"usage": {"input_tokens": 40, "output_tokens": 10,
                       "total_tokens": 0}},
        ))
        self.assertEqual(r["tokens_recorded"], 50)


    def test_oversized_session_finding(self):
        ev = [{"type": "tool_use", "name": "Bash",
               "input": {"command": f"cmd-{i}"}} for i in range(6000)]
        r = analyse_lines(lines(*ev))
        self.assertTrue(any(f["kind"] == "oversized-session"
                            for f in r.get("findings", [])))


if __name__ == "__main__":
    unittest.main(verbosity=2)
