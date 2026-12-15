#!/usr/bin/env python3
"""SessionStart hook: inject the pack router (AGENTS.md) as context.

Fail-open by design: any error, missing file, or
TRUST_NOTHING_DISABLE=1 -> print nothing, exit 0. A hook must never
be able to brick a session.
"""
import os
import sys
from pathlib import Path


def router_text(root: Path) -> str:
    agents = root / "AGENTS.md"
    try:
        return agents.read_text(encoding="utf-8")
    except OSError:
        return ""


def main() -> int:
    try:
        if os.environ.get("TRUST_NOTHING_DISABLE"):
            return 0
        sys.stdin.read()  # drain payload; router does not depend on it
        root = Path(__file__).resolve().parent.parent
        text = router_text(root)
        if text:
            print(text)
    except Exception:
        pass  # fail open
    return 0


if __name__ == "__main__":
    sys.exit(main())
