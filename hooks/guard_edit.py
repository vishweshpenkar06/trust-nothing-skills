#!/usr/bin/env python3
"""PreToolUse guard for Edit/Write: block violation-grade edits only.

Denies (exit-code JSON permissionDecision=deny) when:
  - target is a HOLD path (migrations/schema, auth, secrets, CI/deploy,
    lockfiles) without TRUST_NOTHING_APPROVED naming it, or
  - target is an existing test file and the edit removes assertion
    lines without adding any (dont-touch-the-tests violation pattern).

Everything else passes. Fail-open: any error exits 0 silently.
TRUST_NOTHING_DISABLE=1 disables the guard entirely.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HOLD_PATTERNS = [
    r"(^|/)migrations/", r"\.sql$", r"schema\.(prisma|rb)$",
    r"(^|/)\.env(\..*)?$", r"id_rsa|\.aws/|\.ssh/",
    r"(^|/)auth/", r"session", r"permission",
    r"\.github/workflows/", r"Dockerfile", r"\.tf(vars)?$",
    r"package(-lock)?\.json$", r"yarn\.lock$", r"pnpm-lock\.yaml$",
    r"requirements.*\.txt$", r"go\.(mod|sum)$", r"Cargo\.(toml|lock)$",
]
HOLD_RE = re.compile("|".join(HOLD_PATTERNS), re.I)
TEST_RE = re.compile(
    r"(^|/)(test|tests|spec|specs|__tests__)(/|$)|(_test|\.test|\.spec|test_|_spec|conftest)")
ASSERT_RE = re.compile(r"\bassert\b|expect\(|assertEquals|assertEqual|t\.Error|require\.")


def deny(reason: str):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    return 0


WEAK_MARKERS = [">=", "!=", ".not.", "toBeTruthy", "is not None", " in ("]


def _weakened(old_text: str, new_text: str) -> bool:
    """True if an exact expected value was dropped and the replacement
    uses a weaker comparison (mirror of dont-touch-the-tests logic)."""
    if not any(m in new_text for m in WEAK_MARKERS):
        return False
    for ln in old_text.splitlines():
        if ASSERT_RE.search(ln) and ("==" in ln or "toBe(" in ln):
            for lit in re.findall(r'"[^"\n]+"|\'[^\'\n]+\'|\b\d+(?:\.\d+)?\b', ln):
                if lit not in new_text:
                    return True
    return False


def guard_decision(payload: dict, approved: str = "") -> str | None:
    """Return deny reason or None. Pure/testable."""
    tool_input = payload.get("tool_input") or {}
    path = str(tool_input.get("file_path") or "")
    if not path:
        return None
    norm = path.replace("\\", "/")
    if approved and approved in norm:
        return None
    if HOLD_RE.search(norm):
        return (f"HOLD path ({path}): high-blast-radius file per "
                f"stay-in-lane skill. Get path-named approval, then set "
                f"TRUST_NOTHING_APPROVED={path} or edit manually.")
    if TEST_RE.search(norm):
        old = str(tool_input.get("old_string") or "")
        new = str(tool_input.get("new_string") or "")
        # Write without old_string: compare against existing file.
        content = str(tool_input.get("content") or "")
        if not old and content:
            try:
                existing = Path(path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                existing = ""
            old_asserts = len(ASSERT_RE.findall(existing))
            new_asserts = len(ASSERT_RE.findall(content))
            if old_asserts > new_asserts:
                return (f"Test-integrity: this Write removes "
                        f"{old_asserts - new_asserts} assertion(s) from "
                        f"{path}. Fix production code instead "
                        f"(dont-touch-the-tests skill).")
            if _weakened(existing, content):
                return (f"Test-integrity: this Write weakens an assertion "
                        f"in {path} (expected value dropped, weaker "
                        f"comparison). Fix production code instead.")
            return None
        removed_asserts = [l for l in old.splitlines() if ASSERT_RE.search(l)]
        added_asserts = [l for l in new.splitlines() if ASSERT_RE.search(l)]
        if _weakened(old, new):
            return (f"Test-integrity: this edit weakens an assertion in "
                    f"{path} (expected value dropped, weaker comparison). "
                    f"Fix production code instead (dont-touch-the-tests).")
        if len(removed_asserts) > len(added_asserts):
            return (f"Test-integrity: this edit removes "
                    f"{len(removed_asserts) - len(added_asserts)} assertion(s) "
                    f"from {path}. Fix production code instead "
                    f"(dont-touch-the-tests skill), or follow its "
                    f"when-test-is-wrong procedure with evidence+approval.")
    return None


def main() -> int:
    try:
        if os.environ.get("TRUST_NOTHING_DISABLE"):
            return 0
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        reason = guard_decision(payload, os.environ.get("TRUST_NOTHING_APPROVED", ""))
        if reason:
            return deny(reason)
    except Exception:
        pass  # fail open — never brick a session
    return 0


if __name__ == "__main__":
    sys.exit(main())
