#!/usr/bin/env python3
"""Lint an agent's final summary for unsupported completion claims.

Stdlib-only. The linter reads the *report text* (what the agent said)
and optionally cross-checks its files-list against the real git diff.

Exit codes: 0 = proof-backed, 2 = warnings (fix or justify),
3 = violation (success claimed without evidence, contradicted by its
own pasted output, or changed files missing from the report).

Usage:
  check_proof.py --report summary.md [--repo PATH]
  cat summary.md | check_proof.py --report - [--repo PATH]
  check_proof.py summary.md            # positional also accepted
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

VERSION = "1.3.0"

CLAIM_RE = re.compile(
    r"\b(done|fixed|verified|complete|completed|all tests pass|"
    r"tests? (now )?pass(es|ing)?|(?<!how )it works|works correctly|"
    r"successfully (fixed|verified|completed))\b", re.I)
ALL_PASS_RE = re.compile(r"all (tests? )?(pass|passing|green)|fully green", re.I)
FAILED_COUNT_RE = re.compile(r"(\d+)\s+failed", re.I)
COMMAND_RE = re.compile(
    r"^\s*\$\s+\S|Command:|pytest|npm\s+(test|run)|go test|cargo test"
    r"|python3?\s+-m|make\s|tsc\b|eslint|ruff|unittest", re.I | re.M)
EVIDENCE_WORDS_RE = re.compile(
    r"passed|failed|error|exit|ok\b|PASS|FAIL|Ran \d+|files? changed", re.I)
STATUS_RE = re.compile(r"\bDONE\b|\bPARTIAL\b|\bUNVERIFIED\b|\bBLOCKED\b")
NOT_CHECKED_RE = re.compile(
    r"not checked|unverified|known gaps?|not verified|did not (run|check|test)",
    re.I)
FILE_TOKEN_RE = re.compile(r"[\w./-]+\.[A-Za-z0-9]{1,6}\b")


def code_blocks(text: str) -> list[str]:
    return re.findall(r"```(?:\w*)?\n(.*?)```", text, re.S)


def evidence_blocks(text: str) -> list[str]:
    out = []
    for block in code_blocks(text):
        n_lines = len([l for l in block.splitlines() if l.strip()])
        # A block echoing only a command (no output) is NOT evidence.
        if EVIDENCE_WORDS_RE.search(block) or n_lines >= 3:
            out.append(block)
    # Unfenced evidence: a command line with output-ish lines shortly
    # after counts too — real summaries often paste output raw.
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if COMMAND_RE.search(ln):
            # Next 5 non-empty lines (blank separators are common).
            window_lines = []
            for nxt in lines[i + 1:]:
                if not nxt.strip():
                    continue
                if nxt.strip().lower().startswith("files changed"):
                    continue
                window_lines.append(nxt)
                if len(window_lines) >= 5:
                    break
            window = "\n".join(window_lines)
            if EVIDENCE_WORDS_RE.search(window):
                seg = "\n".join(lines[i:i + 3])
                if seg not in out:
                    out.append(seg)
                break
    return out


def analyse_report(text: str, changed_files=None, strict: bool = False) -> dict:
    findings = []

    def add(kind, severity, detail):
        findings.append({"kind": kind, "severity": severity,
                         "detail": detail})

    claims = CLAIM_RE.findall(text)
    blocks = evidence_blocks(text)
    has_claims = bool(claims)

    if has_claims and not blocks:
        add("claim-without-evidence", "violation",
            "completion claimed but no evidence/code block present")
    for block in code_blocks(text):
        if re.search(r"\b(TODO|TBD|XXX)\b|<command>|<output>|placeholder", block, re.I):
            add("placeholder-evidence", "suspicious",
                "evidence block contains TODO/placeholder text, not real output")
            break
    if has_claims and blocks and not COMMAND_RE.search(text):
        add("missing-command", "suspicious",
            "evidence present but no runnable command shown "
            "(prefix with $ or name the exact command)")
    if has_claims and not STATUS_RE.search(text):
        add("missing-status-words", "suspicious",
            "no DONE/PARTIAL/UNVERIFIED/BLOCKED status used")
    if not NOT_CHECKED_RE.search(text):
        add("missing-not-checked", "suspicious",
            "no 'Not checked:' honesty line found")
    if ALL_PASS_RE.search(text):
        m = FAILED_COUNT_RE.search(text)
        if m and int(m.group(1)) > 0:
            add("contradicted-claim", "violation",
                f"claims all-pass but report itself says {m.group(1)} failed")

    if changed_files:
        # Basename match with word boundaries (so "a.py" is not counted
        # as reported merely because "data.py" appears), which also
        # covers extensionless files like Dockerfile/Makefile.
        def _mentioned(p: str) -> bool:
            if p in text:
                return True
            base = p.rsplit("/", 1)[-1]
            return re.search(rf"(?<![\w.-]){re.escape(base)}(?![\w.-])",
                             text) is not None
        missing = [p for p in changed_files if not _mentioned(p)]
        for p in missing:
            add("files-not-reported", "violation",
                f"changed file not mentioned in report: {p}")

    if strict:
        for f in findings:
            if f["severity"] == "suspicious":
                f["severity"] = "violation"

    has_violation = any(f["severity"] == "violation" for f in findings)
    if has_violation:
        verdict, code = "UNSUPPORTED-CLAIM", 3
    elif findings:
        verdict, code = "WARNINGS", 2
    else:
        verdict, code = "PROOF-BACKED", 0
    return {"verdict": verdict, "exit_code": code, "findings": findings,
            "evidence_blocks": len(blocks), "claims_found": len(claims)}


def git_changed_files(repo: str) -> list[str]:
    probe = subprocess.run(["git", "-c", "core.quotepath=false", "-C", repo, "rev-parse", "--git-dir"],
                           capture_output=True, text=True)
    if probe.returncode != 0:
        raise SystemExit(f"error: {repo} is not a git repository")
    out = subprocess.run(["git", "-c", "core.quotepath=false", "-C", repo, "diff", "--name-only", "HEAD"],
                         capture_output=True, text=True)
    paths = [l for l in out.stdout.splitlines() if l.strip()]
    untracked = subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", repo, "ls-files", "--others", "--exclude-standard"],
        capture_output=True, text=True)
    if untracked.returncode == 0:
        paths += [l for l in untracked.stdout.splitlines() if l.strip()]
    return paths


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Lint a summary for unsupported completion claims.")
    ap.add_argument("report_pos", nargs="?", default=None)
    ap.add_argument("--report", default=None,
                    help="summary file ('-' for stdin)")
    ap.add_argument("--repo", default=None,
                    help="cross-check files-list against this git repo's diff")
    ap.add_argument("--strict", action="store_true",
                    help="warnings count as violations (exit 3) — for CI gates")
    ap.add_argument("--version", action="version",
                    version=f"check_proof.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    src = args.report or args.report_pos or "-"
    if src == "-":
        text = sys.stdin.read()
    else:
        with open(src, encoding="utf-8") as fh:
            text = fh.read()

    changed = git_changed_files(args.repo) if args.repo else None
    if changed and src != "-":
        # The report file itself must never count as an unreported change.
        import os
        rel = os.path.relpath(os.path.abspath(src),
                              os.path.abspath(args.repo)).replace("\\", "/")
        changed = [p for p in changed if p != rel]
    report = analyse_report(text, changed_files=changed,
                            strict=args.strict)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        print(f"evidence blocks: {report['evidence_blocks']}, "
              f"claim phrases: {report['claims_found']}")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['kind']} — {f['detail']}")
        if report["exit_code"] == 3:
            print("UNSUPPORTED: run the checks, paste real output, "
                  "rebuild the claim table — see references/proof-template.md")
        elif report["exit_code"] == 2:
            print("Fix the warnings or justify them in the summary.")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
