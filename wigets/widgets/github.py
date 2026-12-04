"""GitHub activity widget.

Module: widgets/github.py
Description: Shows a GitHub user's profile stats, recent repositories
and recent public events. Refreshes on the configured interval.
Usage: GitHubWidget(root, theme, config, on_close)

Data comes from :mod:`wigets.github_client` (stdlib urllib, cached).
With no username configured the widget shows labelled demo data so the
layout is visible on first run.
"""

from __future__ import annotations

import threading
import webbrowser
from typing import Any

from wigets.github_client import GitHubError, demo_activity, fetch_activity
from wigets.widgets.base import WidgetBase

_EVENT_RU = {
    "PushEvent": "push",
    "PullRequestEvent": "pull request",
    "IssuesEvent": "issue",
    "WatchEvent": "star",
    "ForkEvent": "fork",
    "CreateEvent": "create",
    "DeleteEvent": "delete",
    "ReleaseEvent": "release",
    "MemberEvent": "member",
}


class GitHubWidget(WidgetBase):
    """GitHub activity widget."""

    widget_id = "github"
    title_text = "GitHub Activity"

    def __init__(self, root: Any, theme: Any, config: Any,
                 on_close: Any = None, refresh_interval: int = 300,
                 demo: bool = False, **kwargs: Any) -> None:
        super().__init__(root, theme, config, on_close, **kwargs)
        self._refresh_interval = max(30, refresh_interval)
        self._demo = demo
        self._build_body()
        self.refresh()
        self._schedule()

    def _build_body(self) -> None:
        import tkinter as tk

        body = self._body
        self._header_line = tk.Label(body, text="…", bg=self.theme.bg,
                                     fg=self.theme.fg, font=("Segoe UI", 12, "bold"),
                                     anchor="w")
        self._header_line.pack(fill="x", padx=12, pady=(10, 0))
        self._stats = tk.Label(body, text="", bg=self.theme.bg, fg=self.theme.fg_dim,
                               font=("Segoe UI", 9), anchor="w", justify="left")
        self._stats.pack(fill="x", padx=12)
        self._list = tk.Listbox(body, bg=self.theme.bg, fg=self.theme.fg,
                                bd=0, highlightthickness=0, font=("Segoe UI", 9),
                                activestyle="none")
        self._list.pack(fill="both", expand=True, padx=12, pady=8)
        self._list.bind("<Double-Button-1>", self._open_selected)
        footer = tk.Frame(body, bg=self.theme.bg)
        footer.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(footer, text="↻ Обновить", bg=self.theme.bg_alt, fg=self.theme.fg,
                  bd=0, command=self.refresh).pack(side="left")
        tk.Button(footer, text="Открыть профиль", bg=self.theme.bg_alt,
                  fg=self.theme.accent, bd=0,
                  command=self._open_profile).pack(side="left", padx=6)
        self._status = tk.Label(footer, text="", bg=self.theme.bg,
                                fg=self.theme.fg_dim, font=("Segoe UI", 8))
        self._status.pack(side="right")

    # -- data -----------------------------------------------------------
    def refresh(self) -> None:
        """Fetch (in a thread, so the UI never freezes) and repaint."""
        username = str(self.widget_config.settings.get("username", "")).strip()
        self._status.config(text="обновление…")

        def work() -> None:
            try:
                if self._demo or not username:
                    activity = demo_activity(username or "demo-user")
                else:
                    activity = fetch_activity(username)
                error = ""
            except GitHubError as exc:
                activity = demo_activity(username or "demo-user")
                error = str(exc)
            self.after(0, lambda: self._paint(activity, error))

        threading.Thread(target=work, daemon=True).start()

    def _paint(self, activity: Any, error: str = "") -> None:
        if not self.winfo_exists():
            return
        badge = " · DEMO" if activity.demo else (" · кэш" if activity.from_cache else "")
        self._header_line.config(text=f"@{activity.username}{badge}")
        self._stats.config(
            text=f"Подписчики: {activity.followers}   Репозитории: {activity.public_repos}"
            f"   ★ всего: {activity.total_stars}"
        )
        self._list.delete(0, "end")
        self._urls: list[str] = []
        for repo in activity.repos[:5]:
            line = f"★{repo.stars}  {repo.name}"
            if repo.language:
                line += f"  · {repo.language}"
            self._list.insert("end", line)
            self._urls.append(repo.url)
        for event in activity.events[:5]:
            label = _EVENT_RU.get(event.type, event.type)
            self._list.insert("end", f"• {label}: {event.repo}")
            self._urls.append(activity.profile_url)
        self._status.config(text=error[:60] if error else "обновлено")

    def _open_profile(self) -> None:
        username = str(self.widget_config.settings.get("username", "")).strip()
        webbrowser.open(f"https://github.com/{username}" if username else "https://github.com")

    def _open_selected(self, _event: Any) -> None:
        selection = self._list.curselection()
        if selection and hasattr(self, "_urls"):
            index = selection[0]
            if 0 <= index < len(self._urls) and self._urls[index]:
                webbrowser.open(self._urls[index])

    def _schedule(self) -> None:
        self.after(self._refresh_interval * 1000, self._tick)

    def _tick(self) -> None:
        if self.winfo_exists():
            self.refresh()
            self._schedule()
