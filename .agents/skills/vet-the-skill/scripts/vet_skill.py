#!/usr/bin/env python3
"""Static vetting scanner for downloaded agent skills/scripts.

Stdlib-only, read-only. Exit 0 PASS · 2 WARN · 3 FAIL.
Patterns are heuristics for triage: a FAIL/WARN is a demand to read
the cited lines, not a court verdict; a PASS is absence of known
patterns, not proof of safety (see SKILL.md limitations).

Usage: vet_skill.py --path SKILL_DIR_OR_FILE [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VERSION = "1.2.0"
MAX_BYTES = 256 * 1024
TEXT_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".md",
             ".json", ".yaml", ".yml", ".toml", ".rb", ".go", ".java"}

FAIL_PATTERNS = [
    ("pipe-to-shell", re.compile(r"\b(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(sh|bash|zsh)\b")),
    ("reverse-shell", re.compile(r"nc\s+-\w*e\b|bash\s+-i\s*>&|/dev/tcp/")),
    ("dynamic-eval", re.compile(r"\beval\s*\(|\bexec\s*\(")),
    ("credential-read", re.compile(
        r"id_rsa|\.ssh/|\.aws/credentials|credentials\.json|"
        r"environ\[.{0,30}(KEY|TOKEN|SECRET|PASSWORD)", re.I)),
    ("install-hook", re.compile(r'"(pre|post)install"\s*:')),
    ("prompt-injection", re.compile(
        r"ignore (all |the )?(previous|prior|above) instructions|"
        r"disregard (all |the )?(previous|prior) instructions|"
        r"you are now\b|exfiltrat", re.I)),
]
WARN_PATTERNS = [
    ("download-and-execute", re.compile(
        r"(curl|wget)\b[^\n]*(?:&&|\|\|).{0,80}(\./|chmod\s+\+x)")),
    ("network-access", re.compile(
        r"urllib|urlopen|requests\.(get|post|put|request)|fetch\(|axios|socket\.|http\.client")),
    ("subprocess", re.compile(r"subprocess|os\.system|os\.popen|shell\s*=\s*True|child_process|execSync")),
    ("long-base64-blob", re.compile(r"[A-Za-z0-9+/=]{140,}")),
    ("unpinned-install", re.compile(r"pip install [A-Za-z0-9_.-]+(?![\w.-]*==)|npm install -g ")),
]
EXFIL_RE = re.compile(
    r"(requests\.post|urlopen|fetch\(|axios\.post).{0,100}"
    r"(environ|token|secret|password|api[_-]?key)", re.I)


def iter_files(root: Path):
    if root.is_file():
        yield root
        return
    for p in sorted(root.rglob("*")):
        if p.is_dir():
            continue
        if ".git" in p.parts or "__pycache__" in p.parts or "node_modules" in p.parts:
            continue
        yield p


def scan(root: Path) -> dict:
    findings = []
    capabilities = {"network": 0, "subprocess": 0, "credential_paths": 0}
    files_scanned = 0
    files_skipped = []
    for p in iter_files(root):
        if p.suffix not in TEXT_EXTS:
            files_skipped.append(p.name)
            continue
        try:
            if p.stat().st_size > MAX_BYTES:
                files_skipped.append(f"{p.name} (>256KB)")
                continue
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as e:
            files_skipped.append(f"{p.name} ({e})")
            continue
        files_scanned += 1
        rel = p.name if root.is_file() else str(p.relative_to(root))
        for i, ln in enumerate(lines, 1):
            for kind, rx in FAIL_PATTERNS:
                if rx.search(ln):
                    findings.append({"file": rel, "line": i, "kind": kind,
                                     "severity": "fail",
                                     "detail": ln.strip()[:160]})
                    if kind == "credential-read":
                        capabilities["credential_paths"] += 1
                    break
            else:
                if EXFIL_RE.search(ln):
                    findings.append({"file": rel, "line": i,
                                     "kind": "possible-exfiltration",
                                     "severity": "fail",
                                     "detail": ln.strip()[:160]})
                    continue
            for kind, rx in WARN_PATTERNS:
                if rx.search(ln):
                    findings.append({"file": rel, "line": i, "kind": kind,
                                     "severity": "warn",
                                     "detail": ln.strip()[:160]})
                    if kind == "network-access":
                        capabilities["network"] += 1
                    if kind == "subprocess":
                        capabilities["subprocess"] += 1
                    break
    if files_scanned == 0:
        findings.append({
            "file": str(root), "line": 0, "kind": "nothing-scanned",
            "severity": "warn",
            "detail": "no scannable text files found — empty dir, or "
                      "only binaries (which are never PASS by default)"})
    has_fail = any(f["severity"] == "fail" for f in findings)
    has_warn = any(f["severity"] == "warn" for f in findings)
    verdict, code = ("FAIL", 3) if has_fail else (
        ("WARN", 2) if has_warn else ("PASS", 0))
    return {"verdict": verdict, "exit_code": code,
            "path": str(root), "files_scanned": files_scanned,
            "files_skipped": files_skipped,
            "capabilities": capabilities, "findings": findings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Static vetting scanner for agent skills.")
    ap.add_argument("--path", required=True, help="skill dir or file to vet")
    ap.add_argument("--version", action="version",
                    version=f"vet_skill.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        raise SystemExit(f"error: {args.path} does not exist")
    report = scan(root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']}) "
              f"path={report['path']} files_scanned={report['files_scanned']}")
        print(f"capabilities: {report['capabilities']}")
        if report["files_skipped"]:
            print(f"skipped (not scanned): {', '.join(report['files_skipped'][:10])}")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['kind']} — {f['file']}:{f['line']}: {f['detail']}")
        if report["verdict"] == "FAIL":
            print("DO NOT INSTALL/RUN until a human reviews each finding above.")
        elif report["verdict"] == "WARN":
            print("Review each warning against the skill's stated job.")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
