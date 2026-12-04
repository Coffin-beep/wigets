"""Clock widget.

Module: widgets/clock.py
Description: Large clock + date, updated every second. Russian weekday
and month names are hardcoded so the widget works without OS locale
setup on Windows 11.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from wigets.widgets.base import WidgetBase

_WEEKDAYS_RU = ["понедельник", "вторник", "среда", "четверг",
                "пятница", "суббота", "воскресенье"]
_MONTHS_RU = ["января", "февраля", "марта", "апреля", "мая", "июня",
              "июля", "августа", "сентября", "октября", "ноября", "декабря"]


class ClockWidget(WidgetBase):
    """Clock widget."""

    widget_id = "clock"
    title_text = "Часы"

    def __init__(self, root: Any, theme: Any, config: Any,
                 on_close: Any = None, **kwargs: Any) -> None:
        super().__init__(root, theme, config, on_close, **kwargs)
        import tkinter as tk

        self._time = tk.Label(self._body, text="--:--:--", bg=self.theme.bg,
                              fg=self.theme.fg, font=("Segoe UI", 36, "bold"))
        self._time.pack(pady=(16, 0))
        self._date = tk.Label(self._body, text="", bg=self.theme.bg,
                              fg=self.theme.fg_dim, font=("Segoe UI", 11))
        self._date.pack()
        self._tick()

    def _tick(self) -> None:
        if not self.winfo_exists():
            return
        now = datetime.now()
        self._time.config(text=now.strftime("%H:%M:%S"))
        self._date.config(
            text=f"{_WEEKDAYS_RU[now.weekday()]}, {now.day} {_MONTHS_RU[now.month - 1]} {now.year}"
        )
        self.after(1000, self._tick)

    def refresh(self) -> None:
        """Repaint immediately (clock ticks on its own)."""
        self._tick()
