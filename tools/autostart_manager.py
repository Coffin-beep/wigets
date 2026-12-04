#!/usr/bin/env python3
"""Autostart manager CLI (Claude-Skills output standard).

Module: tools/autostart_manager.py
Description: Enable, disable or inspect "start with Windows 11" for Wigets.
Usage:
    python tools/autostart_manager.py status [--format text|json]
    python tools/autostart_manager.py enable [--exe PATH] [--method registry]
    python tools/autostart_manager.py disable

Exit codes: 0 clean/done, 1 findings (not registered / partially removed),
2 unusable input (bad method, missing executable).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wigets.autostart import disable_autostart, enable_autostart, get_status  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser (``--help`` exits 0)."""
    parser = argparse.ArgumentParser(
        prog="autostart_manager.py",
        description="Manage Wigets autostart on Windows 11.",
    )
    parser.add_argument("command", choices=("enable", "disable", "status"),
                        help="what to do")
    parser.add_argument("--exe", metavar="PATH",
                        help="executable to register (default: current Python "
                             "or the frozen Wigets.exe)")
    parser.add_argument("--method", choices=("registry", "startup-folder",
                                             "task-scheduler"), default="registry",
                        help="registration method (default: registry)")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--json", action="store_true",
                        help="alias for --format json")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns 0/1/2 per the output standard."""
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = "json" if args.json else args.format
    try:
        if args.command == "status":
            status = get_status()
            exit_code = 0 if status.enabled else 1
            verdict = "PASS" if status.enabled else "FIX 1 issue: autostart is not registered"
        elif args.command == "enable":
            exe = args.exe or (sys.argv[0] if getattr(sys, "frozen", False) else sys.executable)
            if not exe or not Path(exe).exists():
                print(f"BLOCKED: executable '{exe}' does not exist; pass --exe PATH",
                      file=sys.stderr)
                return 2
            status = enable_autostart(exe, ("--tray",), method=args.method)
            exit_code = 0
            verdict = "PASS"
        else:
            status = disable_autostart()
            exit_code = 0 if not status.enabled else 1
            verdict = "PASS" if exit_code == 0 else "FIX 1 issue: could not fully remove autostart"
    except (OSError, RuntimeError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    if fmt == "json":
        print(json.dumps({"verdict": verdict, "exit_code": exit_code,
                          "status": status.to_dict()}, ensure_ascii=False, indent=2))
    else:
        state = "enabled" if status.enabled else "disabled"
        print(f"Autostart: {state} (method: {status.method})")
        if status.command:
            print(f"Command: {status.command}")
        if status.detail:
            print(f"Detail: {status.detail}")
        print(verdict)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
