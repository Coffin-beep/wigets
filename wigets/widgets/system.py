"""System monitor widget (CPU / RAM / disk, stdlib only).

Module: widgets/system.py
Description: Shows CPU, RAM and disk usage with progress bars.
Usage: SystemWidget(root, theme, config, on_close)

[RECOMMENDED] Stdlib-only metrics: Windows via ``ctypes`` (Win32 API),
Linux via ``/proc``. No ``psutil`` dependency, so the app runs on a
stock Windows 11 Python install.
"""

from __future__ import annotations

import ctypes
import os
import shutil
import sys
import time
from typing import Any

from wigets.widgets.base import WidgetBase


def _cpu_percent() -> float:
    """Return CPU usage in [0, 100] (first call returns 0.0)."""
    if sys.platform.startswith("win"):
        class FileTime(ctypes.Structure):
            _fields_ = [("dwLowDateTime", ctypes.c_uint32),
                        ("dwHighDateTime", ctypes.c_uint32)]

        class Idle(ctypes.Structure):
            _fields_ = [("idle", FileTime), ("kernel", FileTime), ("user", FileTime)]

        kernel32 = ctypes.windll.kernel32
        current = Idle()
        kernel32.GetSystemTimes(ctypes.byref(current.idle), ctypes.byref(current.kernel),
                                ctypes.byref(current.user))
        idle = current.idle.dwLowDateTime + (current.idle.dwHighDateTime << 32)
        kernel = current.kernel.dwLowDateTime + (current.kernel.dwHighDateTime << 32)
        user = current.user.dwLowDateTime + (current.user.dwHighDateTime << 32)
        total = kernel + user
        now = time.monotonic()
        prev = getattr(_cpu_percent, "_prev", None)
        _cpu_percent._prev = (idle, total, now)  # type: ignore[attr-defined]
        if prev is None or now == prev[2]:
            return 0.0
        idle_delta = idle - prev[0]
        total_delta = total - prev[1]
        if total_delta <= 0:
            return 0.0
        return max(0.0, min(100.0, (1.0 - idle_delta / total_delta) * 100.0))
    # Linux: /proc/stat, first two samples.
    try:
        first = _read_proc_stat()
        time.sleep(0.1)
        second = _read_proc_stat()
        if first is None or second is None:
            return 0.0
        idle_delta = (second[0] - first[0])
        total_delta = (second[1] - first[1])
        if total_delta <= 0:
            return 0.0
        return max(0.0, min(100.0, (1.0 - idle_delta / total_delta) * 100.0))
    except OSError:
        return 0.0


def _read_proc_stat() -> tuple[int, int] | None:
    try:
        parts = Path_read("/proc/stat").split()
    except OSError:
        return None
    if len(parts) < 4:
        return None
    idle = int(parts[4]) + int(parts[5])
    total = sum(int(p) for p in parts[1:8])
    return idle, total


def Path_read(path: str) -> str:
    """Read a text file (small helper kept stdlib-only)."""
    with open(path, encoding="utf-8") as handle:
        return handle.readline()


def _ram_percent() -> tuple[float, str]:
    """Return (percent, "used / total GB") for RAM."""
    if sys.platform.startswith("win"):
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        used_gb = (status.ullTotalPhys - status.ullAvailPhys) / 1e9
        total_gb = status.ullTotalPhys / 1e9
        return float(status.dwMemoryLoad), f"{used_gb:.1f} / {total_gb:.1f} ГБ"
    try:
        info = {}
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
        total = info.get("MemTotal", 0)
        available = info.get("MemAvailable", 0)
        if total <= 0:
            return 0.0, "—"
        used = total - available
        return used / total * 100.0, f"{used / 1e6:.1f} / {total / 1e6:.1f} ГБ"
    except OSError:
        return 0.0, "—"


def _disk_percent() -> tuple[float, str]:
    """Return (percent, "used / total GB") for the system drive."""
    drive = os.path.abspath(os.sep)
    if sys.platform.startswith("win"):
        drive = os.environ.get("SystemDrive", "C:") + "\\"
    try:
        total, used, _free = shutil.disk_usage(drive)
    except OSError:
        return 0.0, "—"
    if total <= 0:
        return 0.0, "—"
    return used / total * 100.0, f"{used / 1e9:.0f} / {total / 1e9:.0f} ГБ"


class SystemWidget(WidgetBase):
    """System monitor widget."""

    widget_id = "system"
    title_text = "Система"

    def __init__(self, root: Any, theme: Any, config: Any,
                 on_close: Any = None, **kwargs: Any) -> None:
        super().__init__(root, theme, config, on_close, **kwargs)
        import tkinter as tk

        self._rows: list[tuple[Any, Any]] = []
        for label in ("CPU", "RAM", "Диск"):
            row = tk.Frame(self._body, bg=self.theme.bg)
            row.pack(fill="x", padx=12, pady=6)
            name = tk.Label(row, text=label, bg=self.theme.bg, fg=self.theme.fg,
                            font=("Segoe UI", 10, "bold"), width=6, anchor="w")
            name.pack(side="left")
            bar = tk.Canvas(row, height=14, bg=self.theme.bg_alt, bd=0,
                            highlightthickness=0)
            bar.pack(side="left", fill="x", expand=True, padx=6)
            value = tk.Label(row, text="—", bg=self.theme.bg, fg=self.theme.fg_dim,
                             font=("Segoe UI", 9), width=14, anchor="e")
            value.pack(side="right")
            self._rows.append((bar, value))
        self._tick()

    def _paint_bar(self, canvas: Any, percent: float) -> None:
        canvas.delete("all")
        width = max(1, canvas.winfo_width())
        filled = int(width * max(0.0, min(100.0, percent)) / 100.0)
        color = self.theme.danger if percent >= 90 else (
            "#ffb86b" if percent >= 70 else self.theme.accent)
        canvas.create_rectangle(0, 0, filled, 14, fill=color, outline="")

    def _tick(self) -> None:
        if not self.winfo_exists():
            return
        cpu = _cpu_percent()
        ram, ram_text = _ram_percent()
        disk, disk_text = _disk_percent()
        for (bar, value), percent, text in (
            (self._rows[0], cpu, f"{cpu:.0f}%"),
            (self._rows[1], ram, f"{ram:.0f}% · {ram_text}"),
            (self._rows[2], disk, f"{disk:.0f}% · {disk_text}"),
        ):
            self._paint_bar(bar, percent)
            value.config(text=text)
        self.after(2000, self._tick)

    def refresh(self) -> None:
        """Repaint immediately."""
        self._tick()
