#!/usr/bin/env python3
"""Parse a coding-agent session transcript (JSONL) for loops & waste.

Stdlib-only, read-only, format-tolerant: walks any JSON shapes and
collects tool names, shell commands, file paths, token usage fields,
error flags, and done-claims. Exit 0 = no loop patterns, 2 = loops or
heavy repetition detected. This is a measurement tool, not a grader:
interpretation guidance lives in references/reading-the-report.md.

Usage: session_forensics.py TRANSCRIPT.jsonl [--json] [--min-repeat N]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

VERSION = "1.2.0"
CLAIM_RE = re.compile(r"all tests pass|\bdone\b|\bfixed\b|\bverified\b", re.I)
TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens",
              "cache_creation_input_tokens", "total_tokens", "tokens")


def _walk(obj, events):
    events.append(obj)
    if isinstance(obj, dict):
        for v in obj.values():
            _walk(v, events)
    elif isinstance(obj, list):
        for v in obj:
            _walk(v, events)


def _tokens_in(d: dict) -> int:
    """Token sum preferring a positive explicit total over split fields."""
    total = d.get("total_tokens")
    if isinstance(total, (int, float)) and total > 0:
        return int(total)
    return sum(int(d[k]) for k in TOKEN_KEYS
               if k != "total_tokens" and isinstance(d.get(k), (int, float)))


def analyse_events(parsed: list) -> dict:
    flat: list = []
    for obj in parsed:
        _walk(obj, flat)

    tools: Counter = Counter()
    seen_usage: set[int] = set()
    commands: list[str] = []
    reads: Counter = Counter()
    errors = 0
    tokens = 0
    claims = 0

    for node in flat:
        if not isinstance(node, dict):
            continue
        # tool_use blocks and equivalents
        name = node.get("name") or node.get("tool_name") or node.get("tool")
        if node.get("type") == "tool_use" and isinstance(name, str):
            tools[name] += 1
        if node.get("is_error") is True or node.get("type") == "error":
            errors += 1
        if id(node) not in seen_usage:
            tokens += _tokens_in(node)
        # usage sub-objects (deduplicated: the walk also visits the
        # usage dict itself as a node, which would double-count)
        usage = node.get("usage")
        if isinstance(usage, dict) and id(usage) not in seen_usage:
            seen_usage.add(id(usage))
            tokens += _tokens_in(usage)
        # shell commands
        for key in ("command", "cmd", "script"):
            v = node.get(key)
            if isinstance(v, str) and v.strip():
                commands.append(" ".join(v.split()))
        # file paths read/edited
        for key in ("file_path", "path", "filePath"):
            v = node.get(key)
            if isinstance(v, str) and ("/" in v or "." in v):
                reads[v] += 1
        # text claims
        for key in ("text", "content"):
            v = node.get(key)
            if isinstance(v, str) and CLAIM_RE.search(v):
                claims += 1

    # Consecutive identical commands = loop signature.
    loops = []
    run_cmd, run_len = None, 0
    for cmd in commands + [None]:
        if cmd == run_cmd and cmd is not None:
            run_len += 1
        else:
            if run_cmd is not None and run_len >= 3:
                loops.append({"command": run_cmd[:160], "repeats": run_len})
            run_cmd, run_len = cmd, 1 if cmd else 0

    repeated_reads = [
        {"path": p, "reads": n} for p, n in reads.most_common(10) if n >= 3
    ]
    # Total repeats (consecutive or interleaved with other actions):
    # a command run 5+ times in one session is worth a human look
    # whether or not the repeats were back-to-back.
    repeated_commands = [
        {"command": c[:160], "count": n}
        for c, n in Counter(commands).most_common(10)
        if n >= 5
    ]
    return {
        "events": len(flat),
        "tool_calls": dict(tools),
        "total_tool_calls": sum(tools.values()),
        "commands_seen": len(commands),
        "error_events": errors,
        "tokens_recorded": tokens,
        "claim_phrases": claims,
        "loops": loops,
        "repeated_commands": repeated_commands,
        "repeated_reads": repeated_reads,
    }


def analyse_lines(lines) -> dict:
    parsed, bad = [], 0
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        try:
            parsed.append(json.loads(ln))
        except json.JSONDecodeError:
            bad += 1
    report = analyse_events(parsed)
    report["parsed_lines"] = len(parsed)
    report["skipped_bad_lines"] = bad
    if not parsed:
        report["verdict"] = "EMPTY-TRANSCRIPT"
        report["exit_code"] = 2
        report["findings"] = [{
            "kind": "empty-transcript", "severity": "suspicious",
            "detail": "no parseable events — wrong file, or harness "
                      "does not record this format"}]
        return report
    report["verdict"] = ("LOOP-DETECTED" if report["loops"] or
                         report["repeated_reads"] or
                         report.get("repeated_commands") else "NO-LOOPS")
    report["exit_code"] = 2 if report["verdict"] == "LOOP-DETECTED" else 0
    report["findings"] = []
    if report["events"] > 5000:
        report["findings"].append({
            "kind": "oversized-session", "severity": "suspicious",
            "detail": f"{report['events']} events — consider fresh "
                      f"sessions with tighter briefs"})
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyse a session transcript for loops and waste.")
    ap.add_argument("transcript")
    ap.add_argument("--version", action="version",
                    version=f"session_forensics.py {VERSION}")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    p = Path(args.transcript)
    if not p.exists():
        raise SystemExit(f"error: transcript not found: {p}")
    report = analyse_lines(p.read_text(encoding="utf-8", errors="replace").splitlines())
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"verdict: {report['verdict']} (exit {report['exit_code']})")
        print(f"lines: {report['parsed_lines']} parsed, "
              f"{report['skipped_bad_lines']} skipped; "
              f"events: {report['events']}")
        print(f"tool calls: {report['total_tool_calls']} {report['tool_calls']}")
        print(f"errors: {report['error_events']} · tokens recorded: "
              f"{report['tokens_recorded'] or 'none recorded'} · "
              f"done-claims: {report['claim_phrases']}")
        for lp in report["loops"]:
            print(f"[loop] x{lp['repeats']}: {lp['command']}")
        for rr in report["repeated_reads"]:
            print(f"[repeated-read] x{rr['reads']}: {rr['path']}")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
