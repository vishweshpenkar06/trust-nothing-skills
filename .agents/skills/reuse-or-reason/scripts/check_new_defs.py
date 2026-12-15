#!/usr/bin/env python3
"""Detect new definitions in a diff that duplicate existing ones.

Stdlib-only. Extracts added function/class definitions (Python, JS/TS,
Go) from a unified diff, then searches the repo (excluding changed
files) for same-name definitions. Exit 0 = no collisions,
2 = duplicate candidates (reuse one or justify each in the summary).

Usage: check_new_defs.py [--repo PATH] [--base REF] [--staged]
                          [--diff-file FILE|-] [--json]
Heuristic by design: same-name definitions are candidates to review,
not proof of duplication (behaviour may genuinely differ — that's
what the justification line is for).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

VERSION = "1.2.0"
DEF_RES = [
    re.compile(r"^\s*(?:async\s+)?def\s+(\w+)\s*\("),
    re.compile(r"^\s*class\s+(\w+)"),
    re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\("),
    re.compile(r"^\s*(?:export\s+)?const\s+(\w+)\s*=\s*(?:async\s*)?\("),
    re.compile(r"^\s*(?:export\s+)?class\s+(\w+)"),
    re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?(\w+)\s*\("),
]
SCAN_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rb", ".java"}
MAX_FILE_BYTES = 512 * 1024


def extract_added_defs(diff_text: str) -> list[str]:
    names: list[str] = []
    for line in diff_text.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:]
        for rx in DEF_RES:
            m = rx.match(body)
            if m and m.group(1) not in names:
                names.append(m.group(1))
                break
    return names


def changed_paths(diff_text: str) -> list[str]:
    out = []
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            t = line[4:].strip()
            if t != "/dev/null":
                out.append(t[2:] if t.startswith("b/") else t)
    return out


def find_existing_defs(root: Path, name: str, exclude: set[str]) -> list[str]:
    pat = re.compile(
        rf"(?:def|class|function|func)\s+{re.escape(name)}\b"
        rf"|(?:const|let|var)\s+{re.escape(name)}\s*="
    )
    hits = []
    for p in sorted(root.rglob("*")):
        if p.is_dir() or p.suffix not in SCAN_EXTS:
            continue
        if {".git", "node_modules", "__pycache__", "venv", ".venv"} & set(p.parts):
            continue
        rel = p.relative_to(root).as_posix()
        if rel in exclude:
            continue
        try:
            if p.stat().st_size > MAX_FILE_BYTES:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if pat.search(text):
            hits.append(rel)
    return hits


def _count_defs_in_file(p: Path, name: str) -> int:
    try:
        text = p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0
    pat = re.compile(
        rf"(?:def|class|function|func)\s+{re.escape(name)}\b"
        rf"|(?:const|let|var)\s+{re.escape(name)}\s*=")
    return len(pat.findall(text))


def analyse(diff_text: str, root: Path, report_text: str | None = None) -> dict:
    defs = extract_added_defs(diff_text)
    changed = set(changed_paths(diff_text))
    findings = []
    candidates = {}
    justified = set()
    for name in defs:
        hits = find_existing_defs(root, name, changed)
        candidates[name] = hits
        if hits and report_text and re.search(rf"\b{re.escape(name)}\b", report_text):
            justified.add(name)
            continue
        if hits:
            findings.append({
                "kind": "duplicate-candidate", "severity": "suspicious",
                "name": name,
                "detail": f"new `{name}` collides with existing "
                          f"definition(s): {', '.join(hits[:5])}"})
        # Same-file duplication: excluded from repo scan above, so
        # check changed files for a second definition of the new name.
        for rel in sorted(changed):
            if _count_defs_in_file(root / rel, name) >= 2:
                findings.append({
                    "kind": "same-file-duplicate", "severity": "suspicious",
                    "name": name,
                    "detail": f"`{name}` now defined multiple times in {rel}"})
                break
    code = 2 if findings else 0
    return {"verdict": "DUPLICATE-CANDIDATES" if findings else "NO-COLLISIONS",
            "exit_code": code, "new_definitions": defs,
            "justified": sorted(justified),
            "candidates": candidates, "findings": findings}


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
    ap = argparse.ArgumentParser(description="Detect new definitions duplicating existing ones.")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default=None)
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--diff-file", default=None)
    ap.add_argument("--report", default=None,
                    help="summary file; names mentioned there count as justified")
    ap.add_argument("--version", action="version",
                    version=f"check_new_defs.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.diff_file == "-":
        text = sys.stdin.read()
    elif args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = git_diff(args.repo, args.base, args.staged)

    report_text = None
    if args.report:
        report_text = Path(args.report).read_text(encoding="utf-8", errors="replace")
    report = analyse(text, Path(args.repo).resolve(), report_text=report_text)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        print(f"new definitions: {', '.join(report['new_definitions']) or '(none)'}")
        for f in report["findings"]:
            print(f"[suspicious] {f['kind']} — {f['detail']}")
        if report["exit_code"] == 2:
            print("Reuse a candidate, or justify each new definition "
                  "in one line (see SKILL.md).")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
