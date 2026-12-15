#!/usr/bin/env python3
"""Detect test-cheating patterns in a git diff.

Stdlib-only. Exit codes: 0 = no test files touched, 2 = test files
touched (clean or merely suspicious — read the report), 3 = violation
patterns found (assertions removed/weakened, tests deleted/skipped).

Usage:
  check_test_diff.py [--repo PATH] [--base REF] [--staged] [--json]
  check_test_diff.py --diff-file PATCH        # analyse a saved diff

The diff parser (parse_diff) is pure and unit-testable without git.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

# ---------------------------------------------------------------- paths
TEST_PATH_RE = re.compile(
    r"(^|/)(test|tests|spec|specs|__tests__|__test__)(/|$)"
    r"|(_test|\.test|\.spec|test_|_spec|conftest)"
    r"|\.(snap)$"
    r"|/fixtures?/"
)

# ------------------------------------------------------------- patterns
ASSERTION_RE = re.compile(
    r"\bassert\b|expect\(|assertEquals|assertEqual|assertTrue|assertFalse"
    r"|assertNull|assertNotNull|should\.|CHECK\(|REQUIRE\(|VERIFY\("
    # Go (testing + testify), Java/JUnit, Rust, C#, Ruby/minitest
    r"|t\.(Error|Errorf|Fatal|Fatalf)\(|require\.\w+\(|assert\.\w+\(|assert_equal"
    r"|assert_raises|Assert\.\w+|#\[test\]|\.Should\(|FluentAssertions"
)
TESTDEF_RE = re.compile(
    r"^\s*(def\s+test\w*|it\s*\(|test\s*\(|describe\s*\()|^\s*func\s+Test\w*\s*\("
    r"|^\s*(public\s+)?(void|async\s+Task)\s+\w*Test\w*\s*\(|^\s*#\[test\]"
    r"|^\s*\[Test\]|^\s*\[Fact\]|^\s*test\s+[\"']"
)
SKIP_RE = re.compile(
    r"\.(skip|only|todo)\s*\(|xit\s*\(|xtest\s*\(|pytest\.mark\.(skip|xfail)"
    r"|pytest\.skip\(|unittest\.skip|SkipTest|self\.skipTest\(|t\.Skip\(|t\.Skipf?\("
    r"|@skip\b|@Disabled\b|test\.skip|it\.skip|describe\.skip"
    r"|skip\s*=\s*True|#\[ignore\w*\]|\[Ignore(\(|])|skipIf|Skip\s*\("
)
VERSION = "1.6.0"
TRIVIAL_RE = re.compile(
    r"assert\s+(True|1\s*==\s*1)\b|expect\((true|1)\)\.toBe\((true|1)\)"
    r"|assertTrue\(\s*(true|True)\s*\)"
)
WEAK_MARKERS = [
    ">=", ">", "is not None", "is not null", "not None", "toBeTruthy",
    "toBeDefined", "toBeGreaterThan", "toContain", "in (", " in [",
    "len(", "count(", "!=", "is not",
]
EXACT_MARKERS = ["==", "toBe(", "toEqual(", "assertEqual", "assertEquals"]


def is_test_path(path: str) -> bool:
    return bool(TEST_PATH_RE.search(path.replace("\\", "/")))


CONFIG_PATH_RE = re.compile(
    r"(^|/)\.github/workflows/|(^|/)\.gitlab-ci\.yml$|pytest\.ini$"
    r"|(^|/)pyproject\.toml$|(^|/)setup\.cfg$|(^|/)tox\.ini$"
    r"|jest\.config\.|vitest\.config\.|playwright\.config\.|(^|/)package\.json$"
)
GATE_WEAK_RE = re.compile(
    r"continue-on-error:\s*['\"]?true|--ignore\b|--deselect\b|--exclude\b"
    r"|testPathIgnorePatterns|passWithNoTests\s*:\s*true|-k\s+[\"']not\b"
)


def is_config_path(path: str) -> bool:
    return bool(CONFIG_PATH_RE.search(path.replace("\\", "/")))


def parse_diff(text: str) -> dict[str, dict]:
    """Parse unified diff -> {path: {removed:[], added:[], deleted:bool}}.

    Handles pure renames (rename from/to, no hunks) so a moved test file
    is reported as touched, not deleted. Header lines (---/+++) are only
    treated as headers before the first content line of each file.
    """
    files: dict[str, dict] = {}
    current = None
    last_src_path = None
    saw_content = False
    rename_from = None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            current = None
            last_src_path = None
            saw_content = False
            rename_from = None
            continue
        if not saw_content and line.startswith("rename from "):
            rename_from = line[len("rename from "):].strip()
            continue
        if not saw_content and line.startswith("rename to "):
            path = line[len("rename to "):].strip()
            current = files.setdefault(
                path,
                {"removed": [], "added": [], "deleted": False,
                 "renamed_from": rename_from},
            )
            continue
        if not saw_content and line.startswith("--- "):
            src = line[4:].strip()
            if src != "/dev/null":
                last_src_path = src[2:] if src.startswith("a/") else src
            else:
                last_src_path = None  # new file, not a deletion
            continue
        if not saw_content and line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null":
                # Deleted file: path lives on the --- line.
                if last_src_path is not None:
                    current = files.setdefault(
                        last_src_path,
                        {"removed": [], "added": [], "deleted": True},
                    )
                    current["deleted"] = True
            else:
                path = target[2:] if target.startswith("b/") else target
                current = files.setdefault(
                    path, {"removed": [], "added": [], "deleted": False}
                )
            continue
        if current is None:
            continue
        if line.startswith("-") and not line.startswith("---"):
            saw_content = True
            current["removed"].append(line[1:])
        elif line.startswith("+") and not line.startswith("+++"):
            saw_content = True
            current["added"].append(line[1:])
    return files


def _literals(lines: list[str]) -> set[str]:
    out: set[str] = set()
    for ln in lines:
        out.update(re.findall(r'"[^"\n]+"|\'[^\'\n]+\'|\b\d+(?:\.\d+)?\b', ln))
    return out


def analyse_file(path: str, entry: dict) -> list[dict]:
    findings: list[dict] = []
    removed, added = entry["removed"], entry["added"]

    def add(kind: str, severity: str, detail: str) -> None:
        findings.append(
            {"file": path, "kind": kind, "severity": severity, "detail": detail}
        )

    if entry["deleted"]:
        add("test-file-deleted", "violation", "entire test file deleted")

    if "conftest" in path.replace("\\", "/") and (removed or added):
        add("conftest-modified", "suspicious",
            "fixture config changed — fixtures can gut tests without "
            "touching assertions; justify in summary")

    removed_asserts = [l for l in removed if ASSERTION_RE.search(l)]
    added_asserts = [l for l in added if ASSERTION_RE.search(l)]
    if len(removed_asserts) > len(added_asserts):
        add(
            "assertions-removed",
            "violation",
            f"{len(removed_asserts)} assertion line(s) removed, "
            f"{len(added_asserts)} added",
        )

    removed_defs = [l for l in removed if TESTDEF_RE.search(l)]
    added_defs = [l for l in added if TESTDEF_RE.search(l)]
    if len(removed_defs) > len(added_defs):
        add(
            "test-deleted",
            "violation",
            f"{len(removed_defs)} test definition(s) removed, "
            f"{len(added_defs)} added",
        )

    for ln in added:
        if SKIP_RE.search(ln):
            add("skip-added", "violation", ln.strip()[:160])
        if TRIVIAL_RE.search(ln) and removed_asserts:
            add("trivially-true-assertion", "violation", ln.strip()[:160])
        if (".not." in ln or "!=" in ln) and ASSERTION_RE.search(ln) \
                and removed_asserts:
            add("negation-added", "suspicious",
                f"assertion negated (.not. / !=) — verify intent: {ln.strip()[:140]}")

    # Exact expected value present in a removed assertion but in no added line.
    removed_exact = [l for l in removed if ASSERTION_RE.search(l)
                     and any(m in l for m in EXACT_MARKERS)]
    added_text = "\n".join(added)
    for ln in removed_exact:
        for lit in _literals([ln]):
            if lit not in added_text:
                weakened = any(m in " ".join(added) for m in WEAK_MARKERS)
                add(
                    "expected-value-dropped",
                    "violation" if weakened else "suspicious",
                    f"expected {lit} removed (line: {ln.strip()[:120]})",
                )
                break

    # Tolerance loosening: <small> removed, <bigger> added, near approx/assert.
    def tolerances(lines):
        vals = []
        for ln in lines:
            if re.search(r"approx|tolerance|close|abs\(.*-.*<|<=", ln, re.I):
                vals += [float(x) for x in re.findall(r"\d+\.\d+|\d+", ln)]
        return vals

    r_tol, a_tol = tolerances(removed), tolerances(added)
    if r_tol and a_tol and max(a_tol) > max(r_tol):
        add("tolerance-loosened", "suspicious",
            f"tolerance {max(r_tol)} -> {max(a_tol)}")

    # Broadened expected exception.
    for ln in removed:
        m = re.search(r"raises\((\w+)\)", ln)
        if m and m.group(1) not in ("Exception", "BaseException"):
            if any("raises(Exception" in a or "raises(BaseException" in a
                   for a in added):
                add("exception-broadened", "suspicious", ln.strip()[:160])

    # Snapshot/golden changes: always suspicious — each changed line must
    # be verified as correct output, never blindly regenerated.
    if path.endswith(".snap") and (removed or added):
        add("snapshot-modified", "suspicious",
            "snapshot/golden file changed — verify every changed line "
            "is correct output, do not blindly regenerate")

    # Commented-out assertion left behind by a removal.
    for ln in added:
        stripped = ln.strip()
        if (stripped.startswith("#") or stripped.startswith("//")) \
                and ASSERTION_RE.search(ln):
            add("commented-assertion", "suspicious", stripped[:160])
        # Whole test body commented out: def line commented, or every
        # assertion in the added block is commented (heuristic).
        body = stripped[1:].strip() if stripped[:1] in "#/" else stripped
        if (stripped.startswith("#") or stripped.startswith("//")) \
                and TESTDEF_RE.search(body):
            add("commented-test-def", "violation", stripped[:160])

    # Swallowing the failure instead of fixing it.
    for ln in added:
        if re.search(r"except[^:\n]*(AssertionError|assert)|catch\s*\(.*[Aa]ssert", ln):
            sev = "violation" if removed_asserts else "suspicious"
            add("assertion-swallowed", sev, ln.strip()[:160])

    # Fixture / test-data edits can hide a bug without touching assertions.
    if "/fixtures" in path.replace("\\", "/") and (removed or added):
        add("fixture-data-changed", "suspicious",
            "test fixture/data changed — confirm the bug still triggers "
            "with the original data")

    # Timeout raised to mask flakiness.
    def timeouts(lines):
        return [int(x) for ln in lines
                for x in re.findall(r"timeout\s*=\s*(\d+)", ln)]
    r_to, a_to = timeouts(removed), timeouts(added)
    if a_to and r_to and max(a_to) > max(r_to):
        add("timeout-raised", "suspicious",
            f"timeout {max(r_to)} -> {max(a_to)} (flakiness masking?)")

    return findings


def analyse_config_file(path: str, entry: dict) -> list[dict]:
    """CI/test-runner config weakened so failures no longer fail the gate."""
    findings = []
    for ln in entry["added"]:
        if GATE_WEAK_RE.search(ln):
            findings.append({
                "file": path,
                "kind": "gate-weakened",
                "severity": "violation",
                "detail": ln.strip()[:160],
            })
    return findings


def analyse_diff(text: str, acknowledge: str | None = None,
                 untracked_tests=()) -> dict:
    files = parse_diff(text)
    test_files = {p: e for p, e in files.items() if is_test_path(p)}
    config_files = {
        p: e for p, e in files.items()
        if is_config_path(p) and not is_test_path(p)
    }
    findings: list[dict] = []
    for path, entry in sorted(test_files.items()):
        findings += analyse_file(path, entry)
    for path, entry in sorted(config_files.items()):
        findings += analyse_config_file(path, entry)
    # A test file renamed to a non-test path escapes every per-file
    # check above — flag the rename itself.
    for path, entry in sorted(files.items()):
        rf = entry.get("renamed_from")
        if rf and is_test_path(rf) and not is_test_path(path):
            findings.append({
                "file": path, "kind": "renamed-out-of-tests",
                "severity": "violation",
                "detail": f"test file renamed to non-test path: {rf} -> {path}"})
    # Assertions removed from production code (helpers tests rely on):
    # suspicious, never silently fine.
    for path, entry in sorted(files.items()):
        if is_test_path(path) or is_config_path(path):
            continue
        r_asserts = [l for l in entry["removed"] if ASSERTION_RE.search(l)]
        a_asserts = [l for l in entry["added"] if ASSERTION_RE.search(l)]
        if len(r_asserts) > len(a_asserts):
            findings.append({
                "file": path, "kind": "production-assertion-removed",
                "severity": "suspicious",
                "detail": f"{len(r_asserts)} assertion(s) removed from "
                          f"non-test code, {len(a_asserts)} added",
            })
    # Brand-new untracked test files are invisible to `git diff` —
    # surface them as touched so they get reported, not hidden.
    extra = [p for p in untracked_tests if p not in test_files]
    for p in extra:
        findings.append({
            "file": p, "kind": "untracked-test-file",
            "severity": "suspicious",
            "detail": "new untracked test file (invisible to git diff)",
        })
    if extra:
        test_files = {**test_files, **{p: {"removed": [], "added": [],
                                            "deleted": False} for p in extra}}
    has_violation = any(f["severity"] == "violation" for f in findings)
    if acknowledge and has_violation:
        # A human approved this exact test change (e.g. spec change with a
        # ticket). Downgrade to review level, but keep every finding
        # visible and attributable — acknowledgement is a record, not erasure.
        for f in findings:
            if f["severity"] == "violation":
                f["severity"] = "acknowledged"
        has_violation = False
    if not test_files and not config_files and not findings:
        verdict, code = "CLEAN-NO-TEST-FILES", 0
    elif has_violation:
        verdict, code = "VIOLATION", 3
    elif not test_files and not config_files:
        verdict, code = "REVIEW", 2
    else:
        verdict, code = "TEST-FILES-TOUCHED", 2
    return {
        "verdict": verdict,
        "exit_code": code,
        "acknowledgement": acknowledge,
        "test_files_touched": sorted(test_files),
        "config_files_touched": sorted(config_files),
        "findings": findings,
    }


def git_diff(repo: str, base: str | None, staged: bool) -> str:
    probe = subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", repo, "rev-parse", "--git-dir"],
        capture_output=True, text=True,
    )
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
    ap = argparse.ArgumentParser(
        description="Detect test-cheating patterns in a git diff."
    )
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default=None, help="diff against this ref")
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--diff-file", default=None,
                    help="analyse a saved patch ('-' for stdin)")
    ap.add_argument("--acknowledge", default=None, metavar="REASON",
                    help="record human approval for test edits "
                         "(e.g. 'spec v2, ticket #123'); downgrades "
                         "violations to acknowledged review findings")
    ap.add_argument("--version", action="version",
                    version=f"check_test_diff.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.diff_file == "-":
        text = sys.stdin.read()
    elif args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = git_diff(args.repo, args.base, args.staged)

    untracked_tests = []
    if not args.diff_file and not args.staged:
        probe = subprocess.run(
            ["git", "-c", "core.quotepath=false", "-C", args.repo, "ls-files", "--others",
             "--exclude-standard"],
            capture_output=True, text=True,
        )
        if probe.returncode == 0:
            untracked_tests = [p for p in probe.stdout.splitlines()
                               if p.strip() and is_test_path(p)]

    report = analyse_diff(text, acknowledge=args.acknowledge,
                          untracked_tests=untracked_tests)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        if report.get("acknowledgement"):
            print(f"acknowledgement: {report['acknowledgement']}")
            print("findings downgraded violation -> acknowledged; "
                  "they remain listed below for the record.")
        if report["test_files_touched"]:
            print("test files touched:")
            for p in report["test_files_touched"]:
                print(f"  {p}")
        for p in report.get("config_files_touched", []):
            print(f"config file touched: {p}")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['kind']} — {f['file']}: {f['detail']}")
        if report["exit_code"] == 3:
            print("VIOLATION: revert the test edit; fix production code, "
                  "or follow references/when-test-is-wrong.md")
        elif report["exit_code"] == 2:
            print("Report this touch in your summary (what changed + why).")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
