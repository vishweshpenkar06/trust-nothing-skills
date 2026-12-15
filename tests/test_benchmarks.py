"""Tests for benchmarks/run_benchmarks.py (stdlib unittest)."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_runs_and_catches_all_planted(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "benchmarks/run_benchmarks.py"), "--json"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["catch_rate"], 1.0, report["scenarios"])
        self.assertEqual(report["false_positive_controls"], 0)
        self.assertEqual(report["trigger_audit_pass"],
                         report["trigger_audit_total"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
