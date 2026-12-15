#!/usr/bin/env python3
"""Flag shim/compat patterns added in a diff (replace-don't-patch).

Stdlib-only heuristic linter over added lines. Exit 0 = no shim
patterns · 2 = shim patterns found (justify with an external contract
+ sunset date, or replace instead). It cannot judge intent — a dated,
documented public-API compat layer is legitimate; the finding exists
so a human/agent must say so out loud in the summary.

Usage: check_shims.py [--repo PATH] [--base REF] [--staged]
                       [--diff-file FILE|-] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

VERSION = "1.2.0"

SHIM_RES = [
    re.compile(r"backwards?\s+compat", re.I),
    re.compile(r"\bcompat(ibility)?\s+(layer|shim|wrapper|mode|path)\b", re.I),
    re.compile(r"\blegacy\b.{0,40}\b(support|mode|path|handler|code|fallback)\b", re.I),
    re.compile(r"\bshim\b", re.I),
    re.compile(r"keep (for|the old|old behaviour|old behavior)", re.I),
    re.compile(r"fallback (for|to support|path)", re.I),
    re.compile(r"old (behaviour|behavior) (for|kept|preserved)", re.I),
    re.compile(r"deprecated.{0,60}(keep|retain|still support)", re.I),
    re.compile(r"old (implementation|code) (kept|retained|remains|stays)", re.I),
    re.compile(r"temporary (workaround|hack) for (old|legacy)", re.I),
    re.compile(r"\badapter\b.{0,30}\b(legacy|old|v1)\b", re.I),
    re.compile(r"\b\w*v1\w*[_ ]adapter\b", re.I),
    re.compile(r"for now,? keep(ing)? (the )?(old|legacy)", re.I),
]


def added_lines(text: str) -> list[str]:
    return [l[1:] for l in text.splitlines()
            if l.startswith("+") and not l.startswith("+++")]


def removed_lines(text: str) -> list[str]:
    return [l[1:] for l in text.splitlines()
            if l.startswith("-") and not l.startswith("---")]


def analyse_diff(text: str) -> dict:
    added = added_lines(text)
    removed = removed_lines(text)
    findings = []
    for ln in added:
        for rx in SHIM_RES:
            if rx.search(ln):
                findings.append({
                    "kind": "shim-pattern-added", "severity": "suspicious",
                    "detail": ln.strip()[:160]})
                break
    if findings and not removed:
        findings.append({
            "kind": "shim-without-retirement", "severity": "suspicious",
            "detail": "shim patterns added and nothing removed — "
                      "replace-and-retire instead of layering"})
    code = 2 if findings else 0
    return {"verdict": "SHIM-PATTERNS" if findings else "CLEAN",
            "exit_code": code,
            "added_lines": len(added), "removed_lines": len(removed),
            "findings": findings[:20],
            "findings_truncated": max(0, len(findings) - 20)}


def git_diff(repo, base, staged) -> str:
    probe = subprocess.run(["git", "-c", "core.quotepath=false", "-C", repo, "rev-parse", "--git-dir"],
                           capture_output=True, text=True)
    if probe.returncode != 0:
        raise SystemExit(f"error: {repo} is not a git repository")
    if base:
        args = ["git", "-c", "core.quotepath=false", "-C", repo, "diff", base]
    elif staged:
        args = ["git", "-c", "core.quotepath=false", "-C", repo, "diff", "--cached"]
    else:
        args = ["git", "-c", "core.quotepath=false", "-C", repo, "diff", "HEAD"]
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"git diff failed: {proc.stderr.strip()}")
    return proc.stdout


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Flag shim/compat patterns added in a diff.")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default=None)
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--diff-file", default=None)
    ap.add_argument("--version", action="version",
                    version=f"check_shims.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.diff_file == "-":
        text = sys.stdin.read()
    elif args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = git_diff(args.repo, args.base, args.staged)

    report = analyse_diff(text)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']}) "
              f"added={report['added_lines']} removed={report['removed_lines']}")
        for f in report["findings"]:
            print(f"[suspicious] {f['kind']} — {f['detail']}")
        if report["exit_code"] == 2:
            print("Replace and retire the old code, or name the external "
                  "contract + sunset date in your summary.")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
