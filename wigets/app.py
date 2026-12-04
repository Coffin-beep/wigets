"""Main application: widget manager, tray, single instance.

Module: app.py
Description: Creates the hidden root window, instantiates enabled
widgets, wires the tray and settings, enforces a single instance and
registers autostart when the config asks for it.
Usage: from wigets.app import run; run()
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

from wigets import __version__
from wigets.autostart import disable_autostart, enable_autostart, get_status
from wigets.config import (AppConfig, ConfigError, load_config, save_config,
                           validate_config)
from wigets.theme import get_theme
from wigets.widgets import get_widget_class


class SingleInstance:
    """File-lock based single-instance guard (stdlib only)."""

    def __init__(self, lock_path: Path) -> None:
        self._lock_path = lock_path
        self._handle: Any = None

    def acquire(self) -> bool:
        """Return True when this process owns the lock."""
        try:
            self._lock_path.parent.mkdir(parents=True, exist_ok=True)
            self._handle = open(self._lock_path, "w", encoding="utf-8")
            if sys.platform.startswith("win"):
                import msvcrt

                msvcrt.locking(self._handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._handle.write(str(os.getpid()))
            self._handle.flush()
            return True
        except (OSError, ImportError):
            return False

    def release(self) -> None:
        """Release the lock."""
        if self._handle is not None:
            try:
                self._handle.close()
            except OSError:
                pass
            self._handle = None


class WigetsApp:
    """The running application."""

    def __init__(self, config: AppConfig, *, demo: bool = False,
                 start_minimized: bool = True) -> None:
        self.config = config
        self.demo = demo
        self.start_minimized = start_minimized
        self.theme = get_theme(config.theme)
        self._root: Any = None
        self._widgets: dict[str, Any] = {}
        self._tray: Any = None

    # -- lifecycle ------------------------------------------------------
    def run(self) -> int:
        """Create the GUI and run the main loop. Returns an exit code."""
        try:
            import tkinter as tk
        except ImportError:
            print("BLOCKED: tkinter is not available. On Windows 11, reinstall "
                  "Python from python.org with 'tcl/tk and IDLE' checked.",
                  file=sys.stderr)
            return 2
        self._root = tk.Tk()
        self._root.withdraw()
        self._root.title("Wigets")
        self._ensure_autostart()
        self._create_widgets()
        self._create_tray()
        if not self.start_minimized:
            self.show_all()
        self._root.protocol("WM_DELETE_WINDOW", self.exit)
        try:
            self._root.mainloop()
        except KeyboardInterrupt:
            pass
        return 0

    def _ensure_autostart(self) -> None:
        if not self.config.autostart:
            return
        status = get_status()
        if status.enabled:
            return
        executable = sys.executable if not getattr(sys, "frozen", False) else sys.argv[0]
        try:
            enable_autostart(executable, ("--tray",))
        except Exception:
            pass  # Autostart is best-effort; the app must still start.

    def _create_widgets(self) -> None:
        for item in self.config.widgets:
            if not item.enabled:
                continue
            try:
                cls = get_widget_class(item.id)
            except (KeyError, ImportError, RuntimeError):
                continue
            kwargs: dict[str, Any] = {}
            if item.id in ("github", "weather"):
                kwargs["refresh_interval"] = self.config.refresh_interval
                kwargs["demo"] = self.demo
            widget = cls(self._root, self.theme, item, self._on_widget_close, **kwargs)
            widget.set_opacity(self.config.opacity)
            self._widgets[item.id] = widget
            if self.start_minimized:
                widget.withdraw()

    def _create_tray(self) -> None:
        from wigets.tray import TrayIcon

        self._tray = TrayIcon(
            self._root,
            on_show=self.toggle_all,
            on_settings=self.open_settings,
            on_autostart=self.toggle_autostart,
            on_exit=self.exit,
        )

    # -- actions --------------------------------------------------------
    def _on_widget_close(self, widget_id: str, visible: bool) -> None:
        item = self.config.widget(widget_id)
        if item is not None:
            item.enabled = visible
        try:
            save_config(self.config)
        except OSError:
            pass

    def toggle_all(self) -> None:
        """Show all widgets when any is hidden, otherwise hide them all."""
        any_hidden = any(not w.winfo_ismapped() for w in self._widgets.values())
        for widget in self._widgets.values():
            if any_hidden:
                widget.show()
            else:
                widget.hide()

    def show_all(self) -> None:
        """Show every widget."""
        for widget in self._widgets.values():
            widget.show()

    def open_settings(self) -> None:
        """Open the settings window."""
        from wigets.settings_window import open_settings

        open_settings(self._root, self.config,
                      on_save=self._save_config,
                      on_autostart_toggle=self._apply_autostart)

    def _save_config(self, config: AppConfig) -> None:
        self.config = config
        try:
            save_config(config)
        except OSError as exc:
            print(f"Warning: cannot save config: {exc}", file=sys.stderr)

    def _apply_autostart(self, enabled: bool) -> None:
        if enabled:
            executable = sys.executable if not getattr(sys, "frozen", False) else sys.argv[0]
            try:
                enable_autostart(executable, ("--tray",))
            except Exception as exc:
                print(f"Warning: cannot enable autostart: {exc}", file=sys.stderr)
        else:
            try:
                disable_autostart()
            except Exception as exc:
                print(f"Warning: cannot disable autostart: {exc}", file=sys.stderr)

    def toggle_autostart(self) -> None:
        """Flip the autostart flag and persist it."""
        self.config.autostart = not self.config.autostart
        self._apply_autostart(self.config.autostart)
        self._save_config(self.config)

    def exit(self) -> None:
        """Save positions, stop the tray and quit."""
        for widget in self._widgets.values():
            widget.save_position()
        self._save_config(self.config)
        if self._tray is not None:
            self._tray.stop()
        if self._root is not None:
            self._root.destroy()


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser (``--help`` exits 0)."""
    parser = argparse.ArgumentParser(
        prog="wigets",
        description="Desktop widgets with autostart for Windows 11 "
                    "(GitHub activity, clock, system, weather, notes).",
    )
    parser.add_argument("--tray", action="store_true",
                        help="start minimized to the tray (used by autostart)")
    parser.add_argument("--minimized", action="store_true",
                        help="alias for --tray")
    parser.add_argument("--demo", action="store_true",
                        help="run GitHub/weather widgets with labelled demo data")
    parser.add_argument("--config", metavar="PATH",
                        help="use this config file instead of the per-user default")
    parser.add_argument("--no-single-instance", action="store_true",
                        help="allow multiple instances (debugging)")
    parser.add_argument("--version", action="version",
                        version=f"wigets {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point. Exit codes: 0 ok, 1 findings, 2 unusable input."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    findings = validate_config(config)
    if findings:
        for finding in findings:
            print(f"FIX: {finding.field}={finding.value} — {finding.rule}. "
                  f"{finding.fix}", file=sys.stderr)
        # Invalid config must not silently run with wrong values.
        return 2
    if not args.no_single_instance:
        from wigets.config import config_dir

        guard = SingleInstance(config_dir() / "wigets.lock")
        if not guard.acquire():
            print("Wigets is already running (single-instance lock held).",
                  file=sys.stderr)
            return 1
    else:
        guard = None
    app = WigetsApp(config, demo=args.demo,
                    start_minimized=args.tray or args.minimized or config.start_minimized)
    try:
        return app.run()
    finally:
        if guard is not None:
            guard.release()
