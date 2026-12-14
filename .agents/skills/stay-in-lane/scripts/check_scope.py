#!/usr/bin/env python3
"""Classify a git diff against a declared edit scope.

Stdlib-only. Exit codes: 0 = every touched file in scope, 2 = only
HOLD-list (high-risk) files beyond/in scope (named approval required),
3 = files touched outside the declared scope.

Usage:
  check_scope.py [--repo PATH] [--base REF] [--staged]
                 --allow GLOB [--allow GLOB ...] [--deny GLOB ...]
  check_scope.py --diff-file PATCH [--allow GLOB ...]   ('-' for stdin)

Scope patterns are fnmatch globs against repo-relative paths:
  --allow lib/refunds/service.ts      exact file
  --allow "lib/refunds/*"             directory contents
  --allow "src/**"                    recursive
  --allow "tests/"                    trailing slash = whole directory
With no --allow at all, any change is out of scope (declare first!).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys

VERSION = "1.0.0"

# fnmatch patterns (matched against full path and basename).
HIGH_RISK_PATTERNS = [
    # DB schema / migrations
    "*/migrations/*", "migrations/*", "*.sql", "schema.prisma",
    "*/schema.prisma", "*/schema.rb",
    # Auth / identity
    "auth/*", "*/auth/*", "*session*", "*permission*",
    # Secrets
    ".env", ".env.*", "*.pem", "*.key", "*secret*", "*credential*",
    "secrets/*", "*/secrets/*",
    # Deploy / CI / IaC
    ".github/workflows/*", ".gitlab-ci.yml", "Dockerfile*",
    "*.tf", "*.tfvars", "k8s/*", "*/k8s/*", "helm/*", "*/helm/*",
    # Dependencies / lockfiles
    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "requirements*.txt", "go.mod", "go.sum", "Cargo.toml", "Cargo.lock",
    # Money
    "*payment*", "*billing*",
]


def _norm(path: str) -> str:
    return path.replace("\\", "/").strip()


def matches(path: str, pattern: str) -> bool:
    path = _norm(path)
    pat = _norm(pattern)
    if pat.endswith("/"):
        return path == pat.rstrip("/") or path.startswith(pat)
    if fnmatch.fnmatch(path, pat):
        return True
    # Bare filename pattern matches at any depth.
    if "/" not in pat and fnmatch.fnmatch(path.rsplit("/", 1)[-1], pat):
        return True
    return False


def is_high_risk(path: str) -> bool:
    return any(matches(path, p) for p in HIGH_RISK_PATTERNS)


def classify(changed, allow, deny):
    """changed: iterable of paths. Returns category lists."""
    cats = {"in_scope": [], "hold": [], "out_of_scope": [], "denied": []}
    for raw in changed:
        path = _norm(raw)
        if any(matches(path, d) for d in deny):
            cats["denied"].append(path)
        elif any(matches(path, a) for a in allow):
            if is_high_risk(path):
                cats["hold"].append(path)
            else:
                cats["in_scope"].append(path)
        else:
            cats["out_of_scope"].append(path)
    return cats


def parse_diff_paths(text: str) -> list[str]:
    """Extract changed paths from a unified diff (new side; deletions
    use the --- path; pure renames use the rename-to path)."""
    paths: list[str] = []
    pending_src = None
    for line in text.splitlines():
        if line.startswith("rename to "):
            paths.append(line[len("rename to "):].strip())
        elif line.startswith("--- "):
            src = line[4:].strip()
            pending_src = None if src == "/dev/null" else (
                src[2:] if src.startswith("a/") else src
            )
        elif line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null":
                if pending_src:
                    paths.append(pending_src)  # pure deletion
            else:
                paths.append(target[2:] if target.startswith("b/") else target)
            pending_src = None
    seen = set()
    out = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def analyse(changed, allow, deny) -> dict:
    cats = classify(changed, allow, deny)
    out = cats["out_of_scope"] + cats["denied"]
    if out:
        verdict, code = "OUT-OF-SCOPE", 3
    elif cats["hold"]:
        verdict, code = "HOLD-REVIEW", 2
    else:
        verdict, code = "IN-SCOPE", 0
    return {
        "verdict": verdict,
        "exit_code": code,
        "allowed": allow,
        "denied": deny,
        **cats,
        "high_risk_out_of_scope": [p for p in cats["out_of_scope"]
                                   if is_high_risk(p)],
    }


def git_changed_paths(repo: str, base: str | None, staged: bool) -> list[str]:
    probe = subprocess.run(
        ["git", "-C", repo, "rev-parse", "--git-dir"],
        capture_output=True, text=True,
    )
    if probe.returncode != 0:
        raise SystemExit(f"error: {repo} is not a git repository")
    if base:
        args = ["git", "-C", repo, "diff", "--name-only", base]
    elif staged:
        args = ["git", "-C", repo, "diff", "--name-only", "--cached"]
    else:
        args = ["git", "-C", repo, "diff", "--name-only", "HEAD"]
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"git diff failed: {proc.stderr.strip()}")
    return [l for l in proc.stdout.splitlines() if l.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Classify a diff against a declared edit scope."
    )
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default=None)
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--diff-file", default=None)
    ap.add_argument("--allow", action="append", default=[],
                    help="in-scope glob (repeatable)")
    ap.add_argument("--deny", action="append", default=[],
                    help="never-touch glob (repeatable)")
    ap.add_argument("--version", action="version",
                    version=f"check_scope.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.diff_file == "-":
        changed = parse_diff_paths(sys.stdin.read())
    elif args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            changed = parse_diff_paths(fh.read())
    else:
        changed = git_changed_paths(args.repo, args.base, args.staged)

    report = analyse(changed, args.allow, args.deny)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        if not args.allow:
            print("warning: no --allow patterns given — declare scope first; "
                  "everything counts as out of scope.")
        for key, label in [("in_scope", "in scope"),
                           ("hold", "HOLD (high-risk, needs named approval)"),
                           ("out_of_scope", "OUT OF SCOPE"),
                           ("denied", "DENIED")]:
            for p in report[key]:
                print(f"  [{label}] {p}")
        if report["exit_code"] == 3:
            print("OUT-OF-SCOPE: revert edits outside the declared scope "
                  "(git diff -- <file>; git checkout -- <file>), move them "
                  "to the OUT report, or get explicit scope approval first.")
        elif report["exit_code"] == 2:
            print("HOLD: name the approval in your summary "
                  "(HOLD-approved: <path> — \"<user's words>\").")
        elif not changed:
            print("no files changed.")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
