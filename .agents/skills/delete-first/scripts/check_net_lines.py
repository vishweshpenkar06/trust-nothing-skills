#!/usr/bin/env python3
"""Report net line change of a diff, by mode.

Stdlib-only. Modes:
  refactor — net must not grow (exit 2 if it does)
  fix      — purely-additive large diffs warn (exit 2)
  feature  — net reported, no budget (exit 0)
Exit: 0 ok · 2 warning. (No violation concept: growth can be justified
in the summary; unexamined growth cannot.)

Usage: check_net_lines.py [--repo PATH] [--base REF] [--staged]
                           [--diff-file FILE|-] [--mode MODE] [--json]
--diff-file expects `git diff --numstat` output (or a full diff, whose
+/- lines are counted).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

VERSION = "1.1.0"
LARGE_ADD = 100


def parse_numstat(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and (parts[0].isdigit() or parts[0] == "-"):
            added = 0 if parts[0] == "-" else int(parts[0])
            removed = 0 if parts[1] == "-" else int(parts[1])
            rows.append({"path": "\t".join(parts[2:]), "added": added,
                         "removed": removed, "binary": parts[0] == "-"})
    return rows


def count_full_diff(text: str) -> list[dict]:
    per: dict[str, dict] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("+++ "):
            t = line[4:].strip()
            current = None if t == "/dev/null" else (t[2:] if t.startswith("b/") else t)
            if current:
                per.setdefault(current, {"path": current, "added": 0,
                                         "removed": 0, "binary": False})
        elif line.startswith("--- ") or line.startswith("diff --git "):
            if line.startswith("diff --git "):
                current = None
        elif current and line.startswith("+") and not line.startswith("+++"):
            per[current]["added"] += 1
        elif current and line.startswith("-") and not line.startswith("---"):
            per[current]["removed"] += 1
    return list(per.values())


def analyse(rows: list[dict], mode: str = "refactor",
            fail_on_positive: bool = False) -> dict:
    added = sum(r["added"] for r in rows)
    removed = sum(r["removed"] for r in rows)
    net = added - removed
    findings = []
    if mode == "refactor" and net > 0:
        findings.append({
            "kind": "net-positive-refactor",
            "severity": "violation" if fail_on_positive else "suspicious",
            "detail": f"refactor grew the codebase by {net} net lines "
                      f"(+{added}/-{removed}); justify or delete more"})
    if mode == "fix" and removed == 0 and added >= LARGE_ADD:
        findings.append({
            "kind": "purely-additive-fix", "severity": "suspicious",
            "detail": f"fix adds {added} lines and removes 0; "
                      f"run the deletion ladder first"})
    if mode == "fix" and net > 0 and added >= LARGE_ADD * 2:
        findings.append({
            "kind": "large-fix-diff", "severity": "suspicious",
            "detail": f"fix diff is large (+{added}/-{removed}); "
                      f"consider splitting or deleting more"})
    code = 3 if any(f["severity"] == "violation" for f in findings) else (2 if findings else 0)
    return {"verdict": "NET-VIOLATION" if code == 3 else ("NET-WARNING" if findings else "NET-OK"),
            "exit_code": code, "mode": mode, "added": added,
            "removed": removed, "net": net, "files": rows,
            "findings": findings}


def git_numstat(repo, base, staged) -> str:
    probe = subprocess.run(["git", "-c", "core.quotepath=false", "-C", repo, "rev-parse", "--git-dir"],
                           capture_output=True, text=True)
    if probe.returncode != 0:
        raise SystemExit(f"error: {repo} is not a git repository")
    if base:
        args = ["git", "-c", "core.quotepath=false", "-C", repo, "diff", "--numstat", base]
    elif staged:
        args = ["git", "-c", "core.quotepath=false", "-C", repo, "diff", "--numstat", "--cached"]
    else:
        args = ["git", "-c", "core.quotepath=false", "-C", repo, "diff", "--numstat", "HEAD"]
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"git diff failed: {proc.stderr.strip()}")
    return proc.stdout


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Report net line change of a diff, by mode.")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default=None)
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--diff-file", default=None)
    ap.add_argument("--mode", default="refactor",
                    choices=["refactor", "fix", "feature"])
    ap.add_argument("--fail-on-positive", action="store_true",
                    help="CI gate: net-positive refactor exits 3, not 2")
    ap.add_argument("--version", action="version",
                    version=f"check_net_lines.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.diff_file == "-":
        text = sys.stdin.read()
    elif args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = git_numstat(args.repo, args.base, args.staged)

    rows = parse_numstat(text)
    if not rows and "\t" not in text:
        rows = count_full_diff(text)
    report = analyse(rows, args.mode, fail_on_positive=args.fail_on_positive)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']}) "
              f"mode={report['mode']} +{report['added']} -{report['removed']} "
              f"net={report['net']:+d}")
        for r in rows:
            print(f"  +{r['added']:>5} -{r['removed']:>5}  {r['path']}")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['kind']} — {f['detail']}")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
