#!/usr/bin/env python3
"""GitHub activity CLI (Claude-Skills output standard).

Module: tools/github_activity.py
Description: Fetch a GitHub user's activity and print a verdict plus a
paste-ready report (text or JSON).
Usage:
    python tools/github_activity.py --username <name> [--format text|json]
    python tools/github_activity.py --demo [--format json]

Exit codes: 0 clean/done, 1 findings (API failed, cache used),
2 unusable input (missing/invalid username, unreadable output path).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wigets.config import is_valid_github_username  # noqa: E402
from wigets.github_client import GitHubError, demo_activity, fetch_activity  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser (``--help`` exits 0)."""
    parser = argparse.ArgumentParser(
        prog="github_activity.py",
        description="Fetch GitHub activity for a user (stdlib only).",
    )
    parser.add_argument("--username", metavar="NAME",
                        help="GitHub username (required unless --demo)")
    parser.add_argument("--demo", action="store_true",
                        help="use labelled demo data, no network")
    parser.add_argument("--output", metavar="PATH",
                        help="write the report to PATH instead of stdout")
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="output format (default: text)")
    parser.add_argument("--json", action="store_true",
                        help="alias for --format json")
    return parser


def _render_text(activity: object, verdict: str) -> str:
    lines = [
        f"@{activity.username} — followers {activity.followers}, "
        f"repos {activity.public_repos}, total stars {activity.total_stars}",
    ]
    if activity.demo:
        lines.append("DEMO DATA — no network was used")
    if activity.from_cache:
        lines.append("Source: local cache (network unavailable or stale)")
    lines.append("Repositories:")
    for repo in activity.repos[:5]:
        lines.append(f"  ★{repo.stars} {repo.name} ({repo.language or '—'})")
    lines.append("Recent events:")
    for event in activity.events[:5]:
        lines.append(f"  • {event.type}: {event.repo}")
    lines.append(verdict)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns 0/1/2 per the output standard."""
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = "json" if args.json else args.format
    username = (args.username or "").strip()
    if not args.demo and not username:
        print("BLOCKED: --username is required (or pass --demo)", file=sys.stderr)
        return 2
    if username and not is_valid_github_username(username):
        print(f"BLOCKED: invalid GitHub username '{username}': use 1-39 letters, "
              "digits or hyphens, not starting/ending with a hyphen", file=sys.stderr)
        return 2
    exit_code = 0
    try:
        if args.demo or not username:
            activity = demo_activity(username or "demo-user")
        else:
            activity = fetch_activity(username)
    except GitHubError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    if activity.from_cache:
        exit_code = 1
        verdict = "FIX 1 issue: network unavailable, showing cached data"
    elif activity.demo:
        verdict = "PASS (demo data)"
    else:
        verdict = "PASS"
    if fmt == "json":
        payload = {"verdict": verdict, "exit_code": exit_code,
                   "activity": activity.to_dict()}
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        text = _render_text(activity, verdict)
    if args.output:
        try:
            Path(args.output).write_text(text + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"BLOCKED: cannot write output '{args.output}': {exc}", file=sys.stderr)
            return 2
    else:
        print(text)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
