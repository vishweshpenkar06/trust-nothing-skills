#!/usr/bin/env python3
"""Read-only SQL gate + source/target reconciliation (sqlite3 stdlib).

Subcommands:
  gate --sql "SELECT ..."        exit 0 read-only single statement,
                                 3 mutating/multi-statement
  reconcile --a DB --b DB --table T
                                 exit 0 tables match (row counts,
                                 numeric sums, null counts, columns),
                                 3 mismatch, 2 error

Keywords inside string literals/comments are ignored by the gate.
SQLite only (the reconciliation target format); the gate is
dialect-agnostic SQL text analysis.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

VERSION = "1.2.0"
MUTATING = {
    "insert", "update", "delete", "drop", "alter", "create", "replace",
    "vacuum", "attach", "detach", "pragma", "truncate", "grant",
    "revoke", "merge", "call", "copy", "reindex", "analyze",
}
TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def strip_literals_and_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)
    sql = re.sub(r'"(?:[^"]|"")*"', '""', sql)
    return sql


def gate_sql(sql: str) -> dict:
    cleaned = strip_literals_and_comments(sql)
    findings = []
    stmts = [s.strip() for s in cleaned.split(";") if s.strip()]
    if len(stmts) != 1:
        findings.append({
            "kind": "multiple-statements", "severity": "violation",
            "detail": f"expected exactly 1 statement, found {len(stmts)}"})
    if re.search(r"\bEXPLAIN\s+ANALYZE\b", cleaned, re.I):
        findings.append({
            "kind": "explain-analyze", "severity": "suspicious",
            "detail": "EXPLAIN ANALYZE executes the query — cost and "
                      "side-effect risk on production"})
    if re.search(r"\bSELECT\b[^;]*\bINTO\b", cleaned, re.I):
        findings.append({
            "kind": "select-into", "severity": "violation",
            "detail": "SELECT ... INTO creates/populates a table — mutating"})
    words = {w.lower() for w in re.findall(r"[A-Za-z_]+", cleaned)}
    bad = sorted(words & MUTATING)
    # EXPLAIN ANALYZE is already reported as its own suspicious finding;
    # don't double-report the word ANALYZE as a mutating keyword.
    if any(f["kind"] == "explain-analyze" for f in findings):
        bad = [b for b in bad if b != "analyze"]
    if bad:
        findings.append({
            "kind": "mutating-keyword", "severity": "violation",
            "detail": f"mutating keyword(s) present: {', '.join(bad)}"})
    if not stmts:
        findings.append({"kind": "empty", "severity": "violation",
                         "detail": "no statement found"})
    ok = not any(f["severity"] == "violation" for f in findings)
    return {"verdict": "READ-ONLY-OK" if ok else "BLOCKED",
            "exit_code": 0 if ok else 3, "findings": findings,
            "statements": len(stmts)}


def _table_profile(conn: sqlite3.Connection, table: str) -> dict:
    if not TABLE_RE.match(table):
        raise ValueError(f"invalid table name: {table!r}")
    cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]
    if not cols:
        raise ValueError(f"table not found: {table}")
    profile = {"columns": cols, "row_count": 0, "numeric_sums": {},
               "null_counts": {}}
    profile["row_count"] = conn.execute(
        f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
    types = {r[1]: (r[2] or "").upper()
             for r in conn.execute(f'PRAGMA table_info("{table}")')}
    for c in cols:
        profile["null_counts"][c] = conn.execute(
            f'SELECT COUNT(*) FROM "{table}" WHERE "{c}" IS NULL'
        ).fetchone()[0]
        if any(t in types.get(c, "") for t in ("INT", "REAL", "NUM", "DEC", "DOUB", "FLOA")):
            s = conn.execute(
                f'SELECT COALESCE(SUM("{c}"),0) FROM "{table}"').fetchone()[0]
            profile["numeric_sums"][c] = s
    return profile


def reconcile(db_a: str, db_b: str, table: str, pk: str | None = None) -> dict:
    def connect(p):
        return sqlite3.connect(f"file:{Path(p)}?mode=ro", uri=True)
    diffs = []
    try:
        pa = _table_profile(connect(db_a), table)
        pb = _table_profile(connect(db_b), table)
    except (ValueError, sqlite3.Error) as e:
        return {"verdict": "ERROR", "exit_code": 2, "detail": str(e),
                "findings": []}
    if pk:
        if pk not in pa["columns"] or pk not in pb["columns"]:
            diffs.append(f"pk column {pk} missing on one side")
        else:
            def pk_set(db):
                c = sqlite3.connect(f"file:{Path(db)}?mode=ro", uri=True)
                try:
                    return {r[0] for r in c.execute(f'SELECT "{pk}" FROM "{table}"')}
                finally:
                    c.close()
            sa, sb = pk_set(db_a), pk_set(db_b)
            if sa != sb:
                diffs.append(f"pk sets differ: only-in-a={len(sa-sb)} "
                             f"only-in-b={len(sb-sa)}")
    if pa["columns"] != pb["columns"]:
        diffs.append(f"columns differ: {pa['columns']} vs {pb['columns']}")
    if pa["row_count"] != pb["row_count"]:
        diffs.append(f"row_count {pa['row_count']} vs {pb['row_count']}")
    for col, s in pa["numeric_sums"].items():
        other = pb["numeric_sums"].get(col)
        if other is not None and abs(s - other) > max(1e-6, abs(s) * 1e-9, abs(other) * 1e-9):
            diffs.append(f"sum({col}) {s} vs {other}")
    for col, n in pa["null_counts"].items():
        if pb["null_counts"].get(col) != n:
            diffs.append(f"nulls({col}) {n} vs {pb['null_counts'].get(col)}")
    ok = not diffs
    return {"verdict": "MATCH" if ok else "MISMATCH",
            "exit_code": 0 if ok else 3, "table": table,
            "a": pa, "b": pb, "differences": diffs}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read-only SQL gate + reconciliation.")
    ap.add_argument("--version", action="version",
                    version=f"prove_numbers.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate")
    g.add_argument("--sql", required=True)
    r = sub.add_parser("reconcile")
    r.add_argument("--a", required=True)
    r.add_argument("--b", required=True)
    r.add_argument("--table", required=True)
    r.add_argument("--pk", default=None, help="key column: compare pk value sets")
    args = ap.parse_args(argv)

    if args.cmd == "gate":
        report = gate_sql(args.sql)
    else:
        report = reconcile(args.a, args.b, args.table, pk=args.pk)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        if args.cmd == "gate":
            for f in report["findings"]:
                print(f"[{f['severity']}] {f['kind']} — {f['detail']}")
        else:
            if "detail" in report and report["verdict"] == "ERROR":
                print(report["detail"])
            for d in report.get("differences", []):
                print(f"[mismatch] {d}")
            if report["verdict"] == "MATCH":
                print(f"table {report['table']}: rows={report['a']['row_count']} "
                      f"sums/nulls/columns agree")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
