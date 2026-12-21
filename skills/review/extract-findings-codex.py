#!/usr/bin/env python3
"""Pull the structured findings out of the newest `codex review` session.

`codex review` prints a multi-thousand-line exec transcript to stdout, but it also
writes a session rollout whose final message is clean JSON. This reads that instead
of scraping the log, so nothing but the findings ever reaches the model's context.

Usage:
    extract-findings.py [--cwd DIR] [--after-file LOG] [--since ISO8601]
                        [--codex-home DIR] [--json]

Pass --after-file with the run's log so an *earlier* review of the same worktree
can never be mistaken for this one; the log is created when the run starts, so any
session older than it is stale.

Exit codes: 0 findings printed · 1 no usable session found · 2 session found but
the final message was not review JSON (an interrupted or still-running review).
"""

import argparse
import glob
import json
import os
import sys
from datetime import datetime, timezone


def session_meta(path):
    """First line of a rollout is the session_meta record."""
    with open(path, errors="ignore") as fh:
        try:
            return json.loads(fh.readline())["payload"]
        except Exception:
            return None


def is_review_session(meta):
    source = meta.get("source")
    subagent = source.get("subagent") if isinstance(source, dict) else source
    return subagent == "review"


def last_agent_message(path):
    message = None
    with open(path, errors="ignore") as fh:
        for line in fh:
            try:
                payload = json.loads(line)["payload"]
            except Exception:
                continue
            if payload.get("type") == "task_complete" and payload.get("last_agent_message"):
                message = payload["last_agent_message"]
    return message


def review_json(message):
    """A review's final message is a JSON object carrying `findings`."""
    if not message:
        return None
    try:
        data = json.loads(message)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) and "findings" in data else None


def parse_iso(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def started_at(path):
    """Creation time, so a run's own log can act as the staleness floor."""
    stat = os.stat(path)
    epoch = getattr(stat, "st_birthtime", None) or stat.st_ctime
    return datetime.fromtimestamp(epoch, tz=timezone.utc)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cwd", default=os.getcwd(), help="worktree the review ran in")
    parser.add_argument("--after-file", help="ignore sessions older than this file's creation time")
    parser.add_argument("--since", help="ignore sessions older than this ISO 8601 timestamp")
    parser.add_argument(
        "--codex-home",
        # Same store the `codex` CLI used
        default=os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"),
    )
    parser.add_argument("--json", action="store_true", help="emit the raw review JSON")
    args = parser.parse_args()

    floor = parse_iso(args.since)
    if args.after_file:
        from_file = started_at(args.after_file)
        floor = max(floor, from_file) if floor else from_file

    pattern = os.path.join(args.codex_home, "sessions", "**", "rollout-*.jsonl")
    candidates = []
    skipped_stale = 0
    for path in glob.glob(pattern, recursive=True):
        meta = session_meta(path)
        if not meta or meta.get("cwd") != args.cwd:
            continue
        timestamp = meta.get("timestamp", "")
        if floor:
            started = parse_iso(timestamp)
            # A session with no parseable timestamp can't be proven fresh.
            if started is None or started < floor:
                skipped_stale += 1
                continue
        # Prefer sessions tagged as reviews; keep the rest as a fallback in case the
        # CLI path ever tags itself differently from the TUI's review subagent.
        candidates.append((timestamp, is_review_session(meta), path))

    if not candidates:
        stale_note = f" ({skipped_stale} older session(s) skipped)" if skipped_stale else ""
        sys.exit(f"no codex session found for cwd {args.cwd}{stale_note}")

    # Newest first, review-tagged sessions winning ties.
    candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)

    for timestamp, tagged, path in candidates:
        data = review_json(last_agent_message(path))
        if data is None:
            continue
        if args.json:
            print(json.dumps(data, indent=2))
            return
        findings = data.get("findings") or []
        print(f"session: {timestamp}  {os.path.basename(path)}"
              f"{'' if tagged else '  (untagged session)'}")
        print(f"verdict: {data.get('overall_correctness', 'unknown')}")
        print(f"summary: {data.get('overall_explanation', '').strip()}")
        print(f"findings: {len(findings)}")
        for index, finding in enumerate(findings, 1):
            location = finding.get("code_location") or {}
            file_path = location.get("absolute_file_path", "?")
            try:
                file_path = os.path.relpath(file_path, args.cwd)
            except ValueError:
                pass
            line_range = location.get("line_range") or {}
            span = f"{line_range.get('start', '?')}-{line_range.get('end', '?')}"
            print(f"\n[{index}] {finding.get('title', '(untitled)')}")
            print(f"    {file_path}:{span}  ·  priority P{finding.get('priority', '?')}"
                  f"  ·  codex confidence {finding.get('confidence_score', '?')}")
            print(f"    {finding.get('body', '').strip()}")
        return

    sys.exit(2)


if __name__ == "__main__":
    main()
