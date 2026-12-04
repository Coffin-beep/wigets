"""Settings window.

Module: settings_window.py
Description: Enable/disable widgets, set the GitHub username, theme,
opacity, refresh interval, weather location and the autostart toggle.
Usage: open_settings(root, config, on_save, on_autostart_toggle)
"""

from __future__ import annotations

from typing import Any, Callable

from wigets.config import AppConfig, KNOWN_WIDGETS
from wigets.widgets import WIDGET_TITLES


def open_settings(root: Any, config: AppConfig, *,
                  on_save: Callable[[AppConfig], None] | None = None,
                  on_autostart_toggle: Callable[[bool], None] | None = None) -> Any:
    """Open the settings window and return the ``Toplevel``."""
    import tkinter as tk
    from tkinter import messagebox

    from wigets.theme import get_theme

    theme = get_theme(config.theme)
    window = tk.Toplevel(root)
    window.title("Wigets — Настройки")
    window.geometry("460x620")
    window.configure(bg=theme.bg)
    window.attributes("-topmost", True)

    tk.Label(window, text="Виджеты", bg=theme.bg, fg=theme.fg,
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(12, 4))
    widget_vars: dict[str, Any] = {}
    for widget_id in KNOWN_WIDGETS:
        item = config.widget(widget_id)
        var = tk.BooleanVar(value=bool(item.enabled) if item else False)
        widget_vars[widget_id] = var
        tk.Checkbutton(window, text=WIDGET_TITLES.get(widget_id, widget_id),
                       variable=var, bg=theme.bg, fg=theme.fg,
                       activebackground=theme.bg).pack(anchor="w", padx=16)

    tk.Label(window, text="GitHub", bg=theme.bg, fg=theme.fg,
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(12, 4))
    github_item = config.widget("github")
    username_var = tk.StringVar(
        value=str(github_item.settings.get("username", "")) if github_item else "")
    tk.Entry(window, textvariable=username_var, bg=theme.bg_alt, fg=theme.fg,
             bd=0).pack(fill="x", padx=16)
    tk.Label(window, text="Пусто = демо-режим. Токен — только через переменную GITHUB_TOKEN.",
             bg=theme.bg, fg=theme.fg_dim, font=("Segoe UI", 8)).pack(anchor="w", padx=16)

    tk.Label(window, text="Оформление", bg=theme.bg, fg=theme.fg,
             font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(12, 4))
    theme_var = tk.StringVar(value=config.theme)
    tk.OptionMenu(window, theme_var, "dark", "light").pack(anchor="w", padx=16)
    opacity_var = tk.DoubleVar(value=config.opacity)
    tk.Scale(window, from_=0.3, to=1.0, resolution=0.01, variable=opacity_var,
             bg=theme.bg, fg=theme.fg, label="Непрозрачность").pack(fill="x", padx=16)
    refresh_var = tk.IntVar(value=config.refresh_interval)
    tk.Spinbox(window, from_=30, to=3600, increment=30, textvariable=refresh_var,
               bg=theme.bg_alt, fg=theme.fg).pack(anchor="w", padx=16)
    tk.Label(window, text="Интервал обновления GitHub/погоды (сек)", bg=theme.bg,
             fg=theme.fg_dim, font=("Segoe UI", 8)).pack(anchor="w", padx=16)

    autostart_var = tk.BooleanVar(value=config.autostart)
    tk.Checkbutton(window, text="Запускать с Windows 11 (автозапуск)",
                   variable=autostart_var, bg=theme.bg, fg=theme.fg,
                   activebackground=theme.bg).pack(anchor="w", padx=16, pady=(12, 0))

    def save() -> None:
        for widget_id, var in widget_vars.items():
            config.ensure_widget(widget_id).enabled = bool(var.get())
        config.ensure_widget("github").settings["username"] = username_var.get().strip()
        config.theme = theme_var.get()
        config.opacity = float(opacity_var.get())
        config.refresh_interval = int(refresh_var.get())
        config.autostart = bool(autostart_var.get())
        if on_autostart_toggle is not None:
            on_autostart_toggle(config.autostart)
        if on_save is not None:
            on_save(config)
        messagebox.showinfo("Wigets", "Настройки сохранены. Перезапустите приложение, "
                                      "чтобы применить изменения виджетов.")
        window.destroy()

    tk.Button(window, text="Сохранить", bg=theme.accent, fg="white", bd=0,
              command=save).pack(pady=16)
    return window
