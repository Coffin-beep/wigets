#!/usr/bin/env python3
"""Wigets entry point (Windows 11 desktop widgets with autostart).

Usage:
    python main.py [--tray] [--demo] [--config PATH]

Exit codes: 0 ok, 1 findings (already running), 2 unusable input.
"""

from wigets.app import main

if __name__ == "__main__":
    raise SystemExit(main())
