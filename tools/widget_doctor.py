#!/usr/bin/env python3
"""Widget doctor CLI (Claude-Skills output standard).

Module: tools/widget_doctor.py
Description: Diagnose the Wigets installation: Python version, tkinter,
OS, config validity, autostart status and (optionally) network.
Usage:
    python tools/widget_doctor.py [--no-network] [--format text|json]

Exit codes: 0 PASS (all checks clean), 1 findings, 2 cannot run
(e.g. Python too old to even import the package).
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser (``--help`` exits 0)."""
    parser = argparse.ArgumentParser(
        prog="widget_doctor.py",
        description="Diagnose the Wigets installation.",
    )
    parser.add_argument("--no-network", action="store_true",
                        help="skip the GitHub API reachability check")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--json", action="store_true",
                        help="alias for --format json")
    return parser


def _check_tkinter() -> tuple[bool, str]:
    try:
        import tkinter  # noqa: F401
        return True, f"tkinter {tkinter.TkVersion}"
    except ImportError:
        return False, ("tkinter missing — reinstall Python from python.org "
                       "with 'tcl/tk and IDLE' checked")


def main(argv: list[str] | None = None) -> int:
    """Run the diagnosis. Returns 0/1/2 per the output standard."""
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = "json" if args.json else args.format
    if sys.version_info < (3, 10):
        print(f"BLOCKED: Python {platform.python_version()} is too old; "
              "Wigets needs Python >= 3.10", file=sys.stderr)
        return 2
    checks: list[dict[str, object]] = []
    findings: list[str] = []

    checks.append({"name": "python", "ok": True,
                   "detail": f"Python {platform.python_version()} on {platform.system()} "
                             f"{platform.release()}"})
    tk_ok, tk_detail = _check_tkinter()
    checks.append({"name": "tkinter", "ok": tk_ok, "detail": tk_detail})
    if not tk_ok:
        findings.append("tkinter is unavailable; the GUI cannot start")

    try:
        from wigets.config import ConfigError, load_config, validate_config

        config = load_config()
        config_findings = validate_config(config)
        checks.append({"name": "config", "ok": not config_findings,
                       "detail": f"{len(config.widgets)} widget(s), "
                                 f"theme={config.theme}"})
        for finding in config_findings:
            findings.append(f"config [{finding.field}]={finding.value}: {finding.fix}")
    except ConfigError as exc:
        checks.append({"name": "config", "ok": False, "detail": str(exc)})
        findings.append(f"config is unusable: {exc}")

    try:
        from wigets.autostart import get_status

        status = get_status()
        checks.append({"name": "autostart", "ok": True,
                       "detail": f"{'enabled' if status.enabled else 'disabled'} "
                                 f"({status.method})"})
        if not status.enabled:
            findings.append("autostart is off — run: python tools/autostart_manager.py enable")
    except Exception as exc:  # doctor must never traceback
        checks.append({"name": "autostart", "ok": False, "detail": str(exc)})
        findings.append(f"autostart check failed: {exc}")

    if not args.no_network:
        try:
            import urllib.request

            request = urllib.request.Request(
                "https://api.github.com/zen",
                headers={"User-Agent": "Wigets/1.0"})
            with urllib.request.urlopen(request, timeout=10) as response:
                ok = response.status == 200
            checks.append({"name": "network", "ok": ok,
                           "detail": "api.github.com reachable" if ok else "unexpected status"})
            if not ok:
                findings.append("GitHub API is unreachable; widgets will use cache/demo")
        except Exception as exc:
            checks.append({"name": "network", "ok": False, "detail": str(exc)})
            findings.append(f"network check failed ({exc}); widgets will use cache/demo")

    exit_code = 0 if not findings else 1
    verdict = "PASS" if not findings else f"FIX {len(findings)} issues"
    if fmt == "json":
        print(json.dumps({"verdict": verdict, "exit_code": exit_code,
                          "checks": checks, "findings": findings},
                         ensure_ascii=False, indent=2))
    else:
        for check in checks:
            mark = "OK " if check["ok"] else "FIX"
            print(f"[{mark}] {check['name']}: {check['detail']}")
        for finding in findings:
            print(f"  Finding: {finding}")
        print(verdict)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
