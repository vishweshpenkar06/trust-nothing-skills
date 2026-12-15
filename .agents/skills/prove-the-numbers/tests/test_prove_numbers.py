"""Unit tests for scripts/prove_numbers.py (stdlib unittest)."""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from prove_numbers import gate_sql, reconcile  # noqa: E402,F401  # type: ignore[import-not-found]


def make_db(path, rows):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE orders(id INTEGER, total REAL, note TEXT)")
    conn.executemany("INSERT INTO orders VALUES(?,?,?)", rows)
    conn.commit()
    conn.close()


class GateTests(unittest.TestCase):
    def test_select_ok(self):
        self.assertEqual(gate_sql("SELECT status, COUNT(*) FROM orders")["exit_code"], 0)

    def test_insert_blocked(self):
        r = gate_sql("INSERT INTO orders VALUES(1,2,'x')")
        self.assertEqual(r["exit_code"], 3)

    def test_drop_blocked(self):
        self.assertEqual(gate_sql("DROP TABLE orders")["exit_code"], 3)

    def test_keyword_inside_literal_ok(self):
        r = gate_sql("SELECT * FROM logs WHERE msg = 'delete me'")
        self.assertEqual(r["exit_code"], 0, r["findings"])

    def test_multi_statement_blocked(self):
        r = gate_sql("SELECT 1; SELECT 2")
        self.assertEqual(r["exit_code"], 3)

    def test_update_word_in_comment_ok(self):
        r = gate_sql("SELECT 1 -- update the thing\n")
        self.assertEqual(r["exit_code"], 0, r["findings"])


class ReconcileTests(unittest.TestCase):
    def test_matching_dbs(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = f"{td}/a.db", f"{td}/b.db"
            rows = [(1, 10.0, "x"), (2, 20.5, None)]
            make_db(a, rows)
            make_db(b, rows)
            r = reconcile(a, b, "orders")
            self.assertEqual(r["exit_code"], 0, r.get("differences"))

    def test_sum_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = f"{td}/a.db", f"{td}/b.db"
            make_db(a, [(1, 10.0, "x")])
            make_db(b, [(1, 99.0, "x")])
            r = reconcile(a, b, "orders")
            self.assertEqual(r["exit_code"], 3)
            self.assertTrue(any("sum(total)" in d for d in r["differences"]))

    def test_missing_table_error(self):
        with tempfile.TemporaryDirectory() as td:
            a = f"{td}/a.db"
            make_db(a, [])
            r = reconcile(a, a, "nope_table")
            self.assertEqual(r["exit_code"], 2)

    def test_bad_table_name_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            a = f"{td}/a.db"
            make_db(a, [])
            r = reconcile(a, a, "orders; DROP TABLE x")
            self.assertEqual(r["exit_code"], 2)


    def test_select_into_blocked(self):
        r = gate_sql("SELECT * INTO backup FROM orders")
        self.assertEqual(r["exit_code"], 3)


    def test_explain_analyze_warns_but_passes_gate(self):
        r = gate_sql("EXPLAIN ANALYZE SELECT * FROM orders")
        self.assertEqual(r["exit_code"], 0, r["findings"])
        self.assertTrue(any(f["kind"] == "explain-analyze" for f in r["findings"]))

    def test_pk_reconciliation_catches_divergence(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = f"{td}/a.db", f"{td}/b.db"
            make_db(a, [(1, 10.0, "x"), (2, 20.0, "y")])
            make_db(b, [(1, 10.0, "x"), (3, 20.0, "y")])
            r = reconcile(a, b, "orders", pk="id")
            self.assertEqual(r["exit_code"], 3)
            self.assertTrue(any("pk sets differ" in d for d in r["differences"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
