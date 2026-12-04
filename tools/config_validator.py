#!/usr/bin/env python3
"""Config validator CLI (Claude-Skills output standard).

Module: tools/config_validator.py
Description: Validate a Wigets config.json file (or stdin) and print
grounded findings with a fix for each.
Usage:
    python tools/config_validator.py [PATH] [--format text|json]
    cat config.json | python tools/config_validator.py -

Exit codes: 0 PASS, 1 findings, 2 unusable input (missing/unreadable/
malformed file).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wigets.config import ConfigError, parse_config, validate_config  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser (``--help`` exits 0)."""
    parser = argparse.ArgumentParser(
        prog="config_validator.py",
        description="Validate a Wigets config.json file.",
    )
    parser.add_argument("path", nargs="?", default="-",
                        help="config file path, or '-' for stdin (default: '-')")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--json", action="store_true",
                        help="alias for --format json")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns 0/1/2 per the output standard."""
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = "json" if args.json else args.format
    if args.path == "-":
        raw = sys.stdin.read()
        source = "stdin"
    else:
        source = args.path
        try:
            raw = Path(args.path).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"BLOCKED: cannot read '{args.path}': {exc}", file=sys.stderr)
            return 2
    if not raw.strip():
        print(f"BLOCKED: {source} is empty; provide a config.json file", file=sys.stderr)
        return 2
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"BLOCKED: {source} is not valid JSON ({exc})", file=sys.stderr)
        return 2
    try:
        config = parse_config(data)
    except ConfigError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    findings = validate_config(config)
    exit_code = 0 if not findings else 1
    verdict = "PASS" if not findings else f"FIX {len(findings)} issues"
    if fmt == "json":
        print(json.dumps({"verdict": verdict, "exit_code": exit_code,
                          "source": source, "widgets": len(config.widgets),
                          "findings": [f.to_dict() for f in findings]},
                         ensure_ascii=False, indent=2))
    else:
        print(f"Read {source}: {len(config.widgets)} widget(s), "
              f"theme={config.theme}, opacity={config.opacity}")
        for finding in findings:
            print(f"  [{finding.field}] value={finding.value} — {finding.rule}")
            print(f"    Fix: {finding.fix}")
        print(verdict)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
