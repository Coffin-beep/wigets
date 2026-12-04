"""Notes / todo widget.

Module: widgets/notes.py
Description: A small checklist persisted to ``notes.json`` in the config
directory. Items are added, checked off and deleted from the widget.
Usage: NotesWidget(root, theme, config, on_close)
"""

from __future__ import annotations

import json
from typing import Any

from wigets.config import config_dir
from wigets.widgets.base import WidgetBase


class NotesWidget(WidgetBase):
    """Notes / todo widget."""

    widget_id = "notes"
    title_text = "Заметки"

    def __init__(self, root: Any, theme: Any, config: Any,
                 on_close: Any = None, **kwargs: Any) -> None:
        super().__init__(root, theme, config, on_close, **kwargs)
        import tkinter as tk

        self._items: list[dict[str, Any]] = self._load()
        self._list = tk.Listbox(self._body, bg=self.theme.bg, fg=self.theme.fg,
                                bd=0, highlightthickness=0, font=("Segoe UI", 10),
                                activestyle="none")
        self._list.pack(fill="both", expand=True, padx=12, pady=8)
        self._list.bind("<Double-Button-1>", self._toggle_selected)
        self._list.bind("<Button-3>", self._delete_selected)
        row = tk.Frame(self._body, bg=self.theme.bg)
        row.pack(fill="x", padx=12, pady=(0, 10))
        self._entry = tk.Entry(row, bg=self.theme.bg_alt, fg=self.theme.fg,
                               bd=0, font=("Segoe UI", 10))
        self._entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self._entry.bind("<Return>", self._add_item)
        tk.Button(row, text="+", bg=self.theme.bg_alt, fg=self.theme.fg, bd=0,
                  command=self._add_item).pack(side="right")
        self._repaint()

    # -- persistence ----------------------------------------------------
    def _path(self) -> Any:
        return config_dir() / "notes.json"

    def _load(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self._path().read_text(encoding="utf-8"))
            return [i for i in data if isinstance(i, dict) and "text" in i]
        except (OSError, json.JSONDecodeError, TypeError):
            return []

    def _save(self) -> None:
        try:
            path = self._path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(self._items, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        except OSError:
            pass

    # -- UI -------------------------------------------------------------
    def _repaint(self) -> None:
        self._list.delete(0, "end")
        for item in self._items:
            mark = "☑" if item.get("done") else "☐"
            self._list.insert("end", f"{mark} {item['text']}")

    def _add_item(self, _event: Any = None) -> None:
        text = self._entry.get().strip()
        if not text:
            return
        self._items.append({"text": text, "done": False})
        self._entry.delete(0, "end")
        self._save()
        self._repaint()

    def _toggle_selected(self, _event: Any = None) -> None:
        selection = self._list.curselection()
        if selection:
            item = self._items[selection[0]]
            item["done"] = not item.get("done", False)
            self._save()
            self._repaint()

    def _delete_selected(self, _event: Any = None) -> None:
        selection = self._list.curselection()
        if selection:
            del self._items[selection[0]]
            self._save()
            self._repaint()

    def refresh(self) -> None:
        """Reload from disk and repaint."""
        self._items = self._load()
        self._repaint()
