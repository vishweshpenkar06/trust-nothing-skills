#!/usr/bin/env python3
"""trust-nothing: one command to run every applicable guard detector.

Usage:
  trust_nothing.py check [--repo PATH] [--base REF] [--allow GLOB ...]
                         [--report SUMMARY.md] [--mode fix|refactor|feature]
                         [--json]
  trust_nothing.py doctor [--run-tests]
  trust_nothing.py list

check runs, per applicable detector: stay-in-lane (scope),
dont-touch-the-tests, delete-first, reuse-or-reason,
replace-dont-patch, and show-your-work when --report is given.
Overall exit = worst detector exit (3 > 2 > 0). Stdlib-only.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / ".agents" / "skills"


def summarise(results: list[dict]) -> int:
    """Overall exit = worst (max) detector exit."""
    return max((r["exit_code"] for r in results), default=0)


def run_detector(script: Path, args: list[str]) -> dict:
    proc = subprocess.run([sys.executable, str(script), *args] + ["--json"],
                          capture_output=True, text=True)
    try:
        data = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except json.JSONDecodeError:
        data = {"verdict": "ERROR", "detail": proc.stdout + proc.stderr}
    return {"script": script.name, "exit_code": proc.returncode,
            "verdict": data.get("verdict", "ERROR"),
            "data": data}


def load_validator():
    path = ROOT / "scripts" / "validate_skills.py"
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_loader(
        "validate_skills", SourceFileLoader("validate_skills", str(path)))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cmd_check(args) -> int:
    s = SKILLS_DIR
    jobs = [
        ("stay-in-lane", s / "stay-in-lane/scripts/check_scope.py",
         ["--repo", args.repo] + (["--base", args.base] if args.base else [])
         + [x for a in args.allow for x in ("--allow", a)]),
        ("dont-touch-the-tests", s / "dont-touch-the-tests/scripts/check_test_diff.py",
         ["--repo", args.repo] + (["--base", args.base] if args.base else [])),
        ("delete-first", s / "delete-first/scripts/check_net_lines.py",
         ["--repo", args.repo, "--mode", args.mode]
         + (["--base", args.base] if args.base else [])),
        ("reuse-or-reason", s / "reuse-or-reason/scripts/check_new_defs.py",
         ["--repo", args.repo] + (["--base", args.base] if args.base else [])
         + (["--report", args.report] if args.report else [])),
        ("replace-dont-patch", s / "replace-dont-patch/scripts/check_shims.py",
         ["--repo", args.repo] + (["--base", args.base] if args.base else [])),
    ]
    if args.report:
        jobs.append(("show-your-work",
                     s / "show-your-work/scripts/check_proof.py",
                     ["--report", args.report, "--repo", args.repo]))
    results = []
    for name, script, dargs in jobs:
        r = run_detector(script, dargs)
        r["skill"] = name
        results.append(r)
    overall = summarise(results)
    if args.json:
        print(json.dumps({"overall_exit": overall, "results": results}, indent=2))
    else:
        for r in results:
            mark = {0: "PASS", 2: "REVIEW", 3: "FAIL"}.get(r["exit_code"],
                                                           "ERROR")
            print(f"[{mark}] {r['skill']}: {r['verdict']} (exit {r['exit_code']})")
        print(f"overall: exit {overall}")
    return overall


def cmd_doctor(args) -> int:
    validator = load_validator()
    skills = validator.find_skills(ROOT)
    print(f"python {sys.version.split()[0]}")
    print(f"skills found: {len(skills)}")
    ok = True
    for md in skills:
        errors = validator.validate_skill(md, ROOT)
        status = "OK" if not errors else "FAIL"
        ok = ok and not errors
        print(f"  {status} {md.parent.name}" + (f" — {errors}" if errors else ""))
    if args.run_tests:
        for md in skills:
            passed, detail = validator.run_skill_tests(md.parent)
            ok = ok and passed
            print(f"  tests {md.parent.name}: {'OK' if passed else 'FAIL'}")
    print("doctor: OK" if ok else "doctor: PROBLEMS")
    return 0 if ok else 1


def cmd_list(args) -> int:
    validator = load_validator()
    for md in validator.find_skills(ROOT):
        fm = validator.parse_frontmatter(md.read_text(encoding="utf-8"))
        meta = fm.get("metadata", "")
        print(f"{md.parent.name:22s} {fm.get('description','')[:90]}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="trust-nothing",
                                 description="Run every trust-nothing guard detector in one pass.")
    ap.add_argument("--version", action="version",
                    version=f"trust-nothing {VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--repo", default=".")
    c.add_argument("--base", default=None)
    c.add_argument("--allow", action="append", default=[])
    c.add_argument("--report", default=None)
    c.add_argument("--mode", default="fix", choices=["fix", "refactor", "feature"])
    c.add_argument("--json", action="store_true")
    d = sub.add_parser("doctor")
    d.add_argument("--run-tests", action="store_true")
    sub.add_parser("list")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd == "doctor":
        return cmd_doctor(args)
    return cmd_list(args)


if __name__ == "__main__":
    sys.exit(main())
