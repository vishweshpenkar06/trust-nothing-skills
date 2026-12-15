#!/usr/bin/env python3
"""Validate every skill in this pack against the Agent Skills spec.

Checks per skill (.agents/skills/<name>/SKILL.md):
  - frontmatter parses; `name` present, regex ^[a-z0-9]+(-[a-z0-9]+)*$,
    and equal to the folder name
  - `description` present, 1..1024 chars
  - body under 500 lines (progressive-disclosure budget)
  - every scripts//references//evals//tests/ path mentioned in the
    body actually exists relative to the skill folder
  - LICENSE exists at repo root

--run-tests additionally executes each skill's tests/test_*.py.
Stdlib only. Exit 0 = all pass, 1 = any failure.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

VERSION = "1.3.0"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_RE = re.compile(
    r"\b(?:scripts|references|evals|tests)/[\w./-]+\.(?:py|md|sh|json|ya?ml|txt)"
)


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    block = text[3:end]
    out: dict[str, str] = {}
    current_key = None
    for line in block.splitlines():
        if re.match(r"^\s+\S", line) and current_key:
            out[current_key] += " " + line.strip()
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            current_key = m.group(1)
            out[current_key] = m.group(2).strip().lstrip(">-").strip()
    return {k: v.strip() for k, v in out.items()}


def find_skills(root: Path) -> list[Path]:
    return sorted((root / ".agents" / "skills").glob("*/SKILL.md"))


def validate_skill(skill_md: Path, repo_root: Path) -> list[str]:
    errors: list[str] = []
    folder = skill_md.parent.name
    text = skill_md.read_text(encoding="utf-8")
    fm = parse_frontmatter(text)
    name = fm.get("name", "")
    if not name:
        errors.append("missing frontmatter name")
    elif not NAME_RE.match(name):
        errors.append(f"name '{name}' fails ^[a-z0-9]+(-[a-z0-9]+)*$")
    elif name != folder:
        errors.append(f"name '{name}' != folder '{folder}'")
    desc = fm.get("description", "")
    if not (1 <= len(desc) <= 1024):
        errors.append(f"description length {len(desc)} outside 1..1024")
    lines = len(text.splitlines())
    if lines >= 500:
        errors.append(f"SKILL.md has {lines} lines (>= 500 budget)")
    for ref in sorted(set(REF_RE.findall(text))):
        ref = ref.rstrip(".")
        if not (skill_md.parent / ref).exists():
            errors.append(f"referenced path missing: {ref}")
    # Completeness gate: no half-baked skills ship in this pack.
    skill_dir = skill_md.parent
    if not (skill_dir / "scripts" / "demo.py").exists():
        errors.append("missing scripts/demo.py (runnable demo required)")
    if not list((skill_dir / "tests").glob("test_*.py")):
        errors.append("missing tests/test_*.py (detector tests required)")
    if not (skill_dir / "evals" / "README.md").exists():
        errors.append("missing evals/README.md (pressure scenarios required)")
    if not list((skill_dir / "references").glob("*.md")):
        errors.append("missing references/*.md (at least one reference doc required)")
    # Every Python file shipped in the skill must at least compile.
    for py in sorted(skill_md.parent.rglob("*.py")):
        if "__pycache__" in py.parts:
            continue
        try:
            compile(py.read_text(encoding="utf-8"), str(py), "exec")
        except SyntaxError as e:
            errors.append(f"syntax error in {py.relative_to(skill_md.parent)}: {e}")
    return errors


def run_skill_tests(skill_dir: Path) -> tuple[bool, str]:
    tests_dir = skill_dir / "tests"
    files = sorted(tests_dir.glob("test_*.py")) if tests_dir.exists() else []
    if not files:
        return True, "no tests"
    outputs = []
    ok = True
    for f in files:
        proc = subprocess.run([sys.executable, str(f)],
                              capture_output=True, text=True)
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-3:])
        outputs.append(f"{f.name}: exit {proc.returncode} ({tail})")
        ok = ok and proc.returncode == 0
    return ok, " | ".join(outputs)


def pack_checks(root: Path) -> list[str]:
    """Repo-level checks: manifests/hooks JSON validity + README links."""
    errors: list[str] = []
    json_files = [
        ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
        ".codex-plugin/plugin.json", ".agents/plugins/marketplace.json",
        "skills.sh.json", "hooks/hooks.json",
    ]
    parsed = {}
    for rel in json_files:
        p = root / rel
        if not p.exists():
            continue
        try:
            parsed[rel] = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            errors.append(f"{rel}: invalid JSON ({e})")
    plugin = parsed.get(".claude-plugin/plugin.json") or {}
    market = parsed.get(".claude-plugin/marketplace.json") or {}
    entries = market.get("plugins") or []
    if plugin and entries and entries[0].get("name") != plugin.get("name"):
        errors.append("marketplace entry name != plugin.json name "
                      f"({entries[0].get('name')} != {plugin.get('name')})")
    for s in plugin.get("skills", []) or []:
        rel = s[2:] if s.startswith("./") else s
        if not (root / rel).exists():
            errors.append(f"plugin.json skill path missing: {s}")
    readme = root / "README.md"
    if readme.exists():
        for target in re.findall(r"\]\(([^)]+)\)", readme.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            path_part = target.split("#")[0]
            if path_part and not (root / path_part).exists():
                errors.append(f"README link target missing: {target}")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate all pack skills.")
    ap.add_argument("--root", default=".")
    ap.add_argument("--run-tests", action="store_true")
    ap.add_argument("--version", action="version",
                    version=f"validate_skills.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()

    report: dict = {"root": str(root), "skills": {}, "ok": True}
    pack_errors = pack_checks(root)
    report["pack"] = pack_errors
    if pack_errors:
        report["ok"] = False
    if not (root / "LICENSE").exists():
        report["skills"]["<repo>"] = {"errors": ["LICENSE missing at repo root"]}
        report["ok"] = False

    skills = find_skills(root)
    if not skills:
        report["skills"]["<repo>"] = {"errors": [".agents/skills/*/SKILL.md not found"]}
        report["ok"] = False

    for skill_md in skills:
        errors = validate_skill(skill_md, root)
        entry: dict = {"errors": errors}
        if args.run_tests and not errors:
            ok, detail = run_skill_tests(skill_md.parent)
            entry["tests_ok"] = ok
            entry["tests"] = detail
            if not ok:
                errors.append(f"tests failed: {detail}")
        report["skills"][skill_md.parent.name] = entry
        if errors:
            report["ok"] = False

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for name, entry in report["skills"].items():
            errors = entry["errors"]
            if errors:
                print(f"FAIL {name}")
                for e in errors:
                    print(f"  - {e}")
            else:
                extra = ""
                if args.run_tests:
                    extra = f" [tests: {entry.get('tests', '')}]"
                print(f"PASS {name}{extra}")
        if pack_errors:
            print("FAIL pack-level checks:")
            for e in pack_errors:
                print(f"  - {e}")
        else:
            print("PASS pack-level checks (manifests, hooks, README links)")
        print("ALL PASS" if report["ok"] else "FAILURES PRESENT")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
