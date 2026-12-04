"""Autostart registration for Windows 11 (and a Linux fallback).

Module: autostart.py
Description: Enable, disable and inspect "start with Windows" for Wigets.
Usage: from wigets.autostart import enable_autostart, disable_autostart, get_status

Recommendation [PROVEN]: use the per-user registry Run key
``HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run``. It needs no
administrator rights, survives Windows updates, and is what Windows 11
Settings -> Apps -> Startup reads back. The Startup-folder shortcut and
Task Scheduler are offered as fallbacks only.

Security: the registered command is built from the resolved executable
path with proper quoting; no shell string is ever interpolated from
user input. Registry access is per-user (HKCU) only.
"""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

APP_NAME = "Wigets"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
TASK_NAME = "Wigets"


@dataclass
class AutostartStatus:
    """Result of an autostart inspection."""

    enabled: bool
    method: str
    command: str = ""
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict."""
        return {
            "enabled": self.enabled,
            "method": self.method,
            "command": self.command,
            "detail": self.detail,
        }


class RegistryBackend(Protocol):
    """Minimal registry interface (injectable for tests)."""

    def get(self, key: str, value_name: str) -> str | None: ...
    def set(self, key: str, value_name: str, value: str) -> None: ...
    def delete(self, key: str, value_name: str) -> bool: ...


class WinRegistryBackend:
    """Real ``winreg`` backend (Windows only)."""

    def get(self, key: str, value_name: str) -> str | None:
        import winreg  # Windows-only stdlib module

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                value, _ = winreg.QueryValueEx(handle, value_name)
                return str(value)
        except FileNotFoundError:
            return None

    def set(self, key: str, value_name: str, value: str) -> None:
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as handle:
            winreg.SetValueEx(handle, value_name, 0, winreg.REG_SZ, value)

    def delete(self, key: str, value_name: str) -> bool:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
                winreg.DeleteValue(handle, value_name)
                return True
        except FileNotFoundError:
            return False


def _quote(path: str) -> str:
    """Quote a path for a Windows command line."""
    return f'"{path}"' if " " in path else path


def build_command(executable: str | Path, args: tuple[str, ...] = ("--tray",)) -> str:
    """Build the autostart command line for ``executable``."""
    exe = str(Path(executable).resolve())
    parts = [_quote(exe), *args]
    return " ".join(parts)


def _startup_folder() -> Path:
    appdata = os.environ.get("APPDATA", "").strip()
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _linux_autostart_file() -> Path:
    return Path.home() / ".config" / "autostart" / "wigets.desktop"


def enable_autostart(executable: str | Path, args: tuple[str, ...] = ("--tray",),
                     method: str = "registry",
                     backend: RegistryBackend | None = None) -> AutostartStatus:
    """Register Wigets to start at logon. Returns the resulting status."""
    command = build_command(executable, args)
    if sys.platform.startswith("win"):
        if method == "startup-folder":
            folder = _startup_folder()
            folder.mkdir(parents=True, exist_ok=True)
            link = folder / "Wigets.lnk"
            script = (
                "$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
                f"'{link}');$s.TargetPath='{Path(executable).resolve()}';"
                f"$s.Arguments='{' '.join(args)}';$s.Save()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", script],
                           check=True, capture_output=True, timeout=30)
            return AutostartStatus(True, "startup-folder", command, f"Shortcut: {link}")
        if method == "task-scheduler":
            subprocess.run(
                ["schtasks", "/Create", "/TN", TASK_NAME, "/TR", command,
                 "/SC", "ONLOGON", "/F"],
                check=True, capture_output=True, timeout=30,
            )
            return AutostartStatus(True, "task-scheduler", command, f"Task: {TASK_NAME}")
        reg = backend or WinRegistryBackend()
        reg.set(RUN_KEY, APP_NAME, command)
        return AutostartStatus(True, "registry", command, f"HKCU\\{RUN_KEY}\\{APP_NAME}")
    # Linux fallback: XDG autostart .desktop file.
    desktop = _linux_autostart_file()
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(
        "[Desktop Entry]\nType=Application\nName=Wigets\n"
        f"Exec={command}\nX-GNOME-Autostart-enabled=true\n",
        encoding="utf-8",
    )
    return AutostartStatus(True, "desktop-file", command, str(desktop))


def disable_autostart(backend: RegistryBackend | None = None) -> AutostartStatus:
    """Remove every autostart registration for Wigets."""
    removed: list[str] = []
    if sys.platform.startswith("win"):
        reg = backend or WinRegistryBackend()
        if reg.delete(RUN_KEY, APP_NAME):
            removed.append("registry")
        link = _startup_folder() / "Wigets.lnk"
        if link.exists():
            link.unlink()
            removed.append("startup-folder")
        result = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
                                capture_output=True, timeout=30)
        if result.returncode == 0:
            removed.append("task-scheduler")
        detail = ", ".join(removed) if removed else "nothing was registered"
        return AutostartStatus(False, "registry", "", f"Removed: {detail}")
    desktop = _linux_autostart_file()
    if desktop.exists():
        desktop.unlink()
        removed.append("desktop-file")
    return AutostartStatus(False, "desktop-file", "",
                           f"Removed: {', '.join(removed) if removed else 'nothing was registered'}")


def get_status(backend: RegistryBackend | None = None) -> AutostartStatus:
    """Inspect the current autostart registration."""
    if sys.platform.startswith("win"):
        reg = backend or WinRegistryBackend()
        value = reg.get(RUN_KEY, APP_NAME)
        if value:
            return AutostartStatus(True, "registry", value, f"HKCU\\{RUN_KEY}\\{APP_NAME}")
        link = _startup_folder() / "Wigets.lnk"
        if link.exists():
            return AutostartStatus(True, "startup-folder", "", str(link))
        try:
            result = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME],
                                    capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            result = None
        if result is not None and result.returncode == 0:
            return AutostartStatus(True, "task-scheduler", "", f"Task: {TASK_NAME}")
        return AutostartStatus(False, "registry", "", "not registered")
    desktop = _linux_autostart_file()
    if desktop.exists():
        return AutostartStatus(True, "desktop-file", "", str(desktop))
    return AutostartStatus(False, "desktop-file", "", "not registered")
