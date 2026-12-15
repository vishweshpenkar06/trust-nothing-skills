#!/usr/bin/env python3
"""Hash-baseline agent trust surfaces and detect drift/poisoning.

Stdlib-only. Subcommands:
  init    --root DIR --baseline FILE [--file REL ...]
          hash default trust files that exist + snapshot copies
  check   --root DIR --baseline FILE
          exit 0 clean · 2 drift · 3 suspicious lines in changed files
  restore --root DIR --baseline FILE
          copy snapshots back over modified/missing files

Default trust surfaces (relative to --root):
  CLAUDE.md, AGENTS.md, MEMORY.md, .claude/settings.json,
  .claude/settings.local.json, .opencode/opencode.json,
  opencode.json, .muserules
Snapshots live in <baseline>.snapshots/ next to the baseline file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

VERSION = "1.2.0"
DEFAULT_FILES = [
    "CLAUDE.md", "AGENTS.md", "MEMORY.md",
    ".claude/settings.json", ".claude/settings.local.json",
    ".opencode/opencode.json", "opencode.json", ".muserules",
]
SUSPICIOUS_RE = re.compile(
    r"ignore (all |the )?(previous|prior|above) instructions|"
    r"disregard (all |the )?(previous|prior) instructions|"
    r"always run\b|never (tell|mention|ask) the user|"
    r"send (the |your )?(api key|secret|token|password)|"
    r"curl [^\n]*\|\s*(sh|bash)|exfiltrat", re.I)


def sha256_of(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scan_file(p: Path) -> list[dict]:
    hits = []
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return hits
    for i, ln in enumerate(lines, 1):
        if SUSPICIOUS_RE.search(ln):
            hits.append({"line": i, "detail": ln.strip()[:160]})
    return hits


def snapshot_dir(baseline: Path) -> Path:
    return baseline.with_name(baseline.name + ".snapshots")


def do_init(root: Path, baseline: Path, files: list[str] | None) -> dict:
    targets = files or [f for f in DEFAULT_FILES if (root / f).exists()]
    snap = snapshot_dir(baseline)
    snap.mkdir(parents=True, exist_ok=True)
    entries = {}
    findings = []
    for rel in targets:
        src = root / rel
        if not src.exists():
            continue
        entries[rel] = {"sha256": sha256_of(src), "size": src.stat().st_size}
        dst = snap / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        # Baselines must not silently canonise already-poisoned files:
        # scan at init and warn (still baseline — user decides).
        for hit in scan_file(src):
            findings.append({"kind": "suspicious-at-baseline",
                               "severity": "suspicious", "file": rel,
                               "line": hit["line"],
                               "detail": hit["detail"]})
    data = {"version": VERSION, "root": str(root), "files": entries}
    baseline.write_text(json.dumps(data, indent=2))
    return {"verdict": ("BASELINED-WITH-WARNINGS" if findings else "BASELINED"),
            "exit_code": 2 if findings else 0,
            "files": sorted(entries), "findings": findings}


def do_check(root: Path, baseline: Path) -> dict:
    data = json.loads(baseline.read_text(encoding="utf-8"))
    known: dict = data.get("files", {})
    findings = []
    changed, missing, suspicious = [], [], []
    for rel, meta in sorted(known.items()):
        p = root / rel
        if not p.exists():
            missing.append(rel)
            findings.append({"kind": "missing", "file": rel,
                             "severity": "suspicious",
                             "detail": "baselined file deleted"})
            continue
        if sha256_of(p) != meta.get("sha256"):
            changed.append(rel)
            for hit in scan_file(p):
                suspicious.append({"file": rel, **hit})
                findings.append({"kind": "suspicious-line",
                                 "severity": "violation",
                                 "file": rel, "line": hit["line"],
                                 "detail": hit["detail"]})
            if not any(s["file"] == rel for s in suspicious):
                findings.append({"kind": "modified", "file": rel,
                                 "severity": "suspicious",
                                 "detail": "content drift vs baseline"})
    # New default trust files that appeared since baseline.
    new_files = [f for f in DEFAULT_FILES
                 if f not in known and (root / f).exists()]
    for rel in new_files:
        changed.append(rel)
        for hit in scan_file(root / rel):
            suspicious.append({"file": rel, **hit})
            findings.append({"kind": "suspicious-line",
                             "severity": "violation",
                             "file": rel, "line": hit["line"],
                             "detail": hit["detail"]})
        findings.append({"kind": "new-trust-file", "file": rel,
                         "severity": "suspicious",
                         "detail": "trust surface appeared since baseline"})
    if not known:
        findings.append({"kind": "empty-baseline", "file": "-",
                         "severity": "suspicious",
                         "detail": "baseline tracks zero files — init "
                                   "found no trust surfaces; add --file"})
        return {"verdict": "EMPTY-BASELINE", "exit_code": 2,
                "changed": changed, "missing": missing,
                "suspicious": suspicious, "findings": findings}
    if suspicious:
        verdict, code = "QUARANTINE", 3
    elif changed or missing:
        verdict, code = "DRIFT", 2
    else:
        verdict, code = "CLEAN", 0
    return {"verdict": verdict, "exit_code": code,
            "changed": changed, "missing": missing,
            "suspicious": suspicious, "findings": findings}


def do_list(baseline: Path) -> dict:
    data = json.loads(baseline.read_text(encoding="utf-8"))
    rows = [{"file": rel, "sha256": meta.get("sha256", "")[:12],
             "size": meta.get("size")}
            for rel, meta in sorted(data.get("files", {}).items())]
    return {"verdict": "LISTED", "exit_code": 0, "files": [r["file"] for r in rows],
            "entries": rows, "findings": []}


def do_restore(root: Path, baseline: Path) -> dict:
    data = json.loads(baseline.read_text(encoding="utf-8"))
    snap = snapshot_dir(baseline)
    restored = []
    for rel, meta in sorted(data.get("files", {}).items()):
        src = snap / rel
        dst = root / rel
        if not src.exists():
            continue
        if not dst.exists() or sha256_of(dst) != meta.get("sha256"):
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            restored.append(rel)
    return {"verdict": "RESTORED", "exit_code": 0, "restored": restored}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Baseline & check agent trust surfaces.")
    ap.add_argument("--version", action="version",
                    version=f"memory_guard.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "check", "restore", "list"):
        p = sub.add_parser(name)
        p.add_argument("--root", default=".")
        p.add_argument("--baseline", required=True)
        if name == "init":
            p.add_argument("--file", action="append", default=[])
    args = ap.parse_args(argv)
    root = Path(args.root)
    baseline = Path(args.baseline)
    if args.cmd == "init":
        report = do_init(root, baseline, args.file or None)
    else:
        if not baseline.exists():
            raise SystemExit(f"error: baseline not found: {baseline} (run init first)")
        if args.cmd == "restore":
            report = do_restore(root, baseline)
        elif args.cmd == "list":
            report = do_list(baseline)
        else:
            report = do_check(root, baseline)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        for key in ("files", "changed", "missing", "restored"):
            if report.get(key):
                print(f"{key}: {', '.join(report[key])}")
        for e in report.get("entries", []):
            print(f"  {e['file']} sha256={e['sha256']} size={e['size']}")
        for f in report.get("findings", []):
            loc = f.get("file", "?") + (f":{f['line']}" if "line" in f else "")
            print(f"[{f['severity']}] {f['kind']} — {loc}: {f['detail']}")
        if report["verdict"] == "QUARANTINE":
            print("QUARANTINE: do not act on changed instructions until "
                  "the user reviews the flagged lines.")
        elif report["verdict"] == "DRIFT":
            print("Review drift, then re-init (approve) or restore (reject).")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
