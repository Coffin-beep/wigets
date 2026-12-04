"""Configuration for Wigets.

Module: config.py
Description: Load, validate and save the per-user Wigets configuration.
Usage: from wigets.config import load_config, validate_config, default_config

Design (Claude-Skills standards):
- Security: no secrets are stored here. A GitHub token is read only from
  the ``GITHUB_TOKEN`` / ``GH_TOKEN`` environment variables and is never
  written to ``config.json``.
- Quality: type hints, docstrings, atomic writes, safe paths.
- Output standard: validation returns grounded findings (offending value
  quoted, rule named, fix given) instead of raising tracebacks.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

APP_NAME = "Wigets"
CONFIG_FILENAME = "config.json"
KNOWN_WIDGETS = ("github", "clock", "system", "weather", "notes")
_GITHUB_USERNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$")


class ConfigError(ValueError):
    """Raised when configuration cannot be read or is unusable."""


def config_dir() -> Path:
    """Return the per-user config directory for this OS.

    Windows: ``%APPDATA%\\Wigets``. Linux/macOS: ``~/.config/wigets``.
    Override with the ``WIGETS_CONFIG_DIR`` environment variable (tests).
    """
    override = os.environ.get("WIGETS_CONFIG_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if sys.platform.startswith("win"):
        appdata = os.environ.get("APPDATA", "").strip()
        if appdata:
            return Path(appdata) / APP_NAME
        return Path.home() / "AppData" / "Roaming" / APP_NAME
    return Path.home() / ".config" / "wigets"


def default_config_path() -> Path:
    """Return the default ``config.json`` path."""
    return config_dir() / CONFIG_FILENAME


def cache_dir() -> Path:
    """Return the per-user cache directory."""
    return config_dir() / "cache"


@dataclass
class WidgetConfig:
    """Position and settings of one widget."""

    id: str
    enabled: bool = True
    x: int = 40
    y: int = 40
    width: int = 340
    height: int = 220
    settings: dict[str, Any] = field(default_factory=dict)


@dataclass
class AppConfig:
    """Top-level application configuration."""

    version: int = 1
    theme: str = "dark"  # "dark" | "light"
    opacity: float = 0.96
    autostart: bool = False
    start_minimized: bool = True
    refresh_interval: int = 300  # seconds, GitHub / weather
    widgets: list[WidgetConfig] = field(default_factory=list)

    def widget(self, widget_id: str) -> WidgetConfig | None:
        """Return the config for ``widget_id`` or ``None``."""
        for item in self.widgets:
            if item.id == widget_id:
                return item
        return None

    def ensure_widget(self, widget_id: str, **defaults: Any) -> WidgetConfig:
        """Return the widget config, creating it with defaults if missing."""
        existing = self.widget(widget_id)
        if existing is not None:
            return existing
        created = WidgetConfig(id=widget_id, **defaults)  # type: ignore[arg-type]
        self.widgets.append(created)
        return created


def default_config() -> AppConfig:
    """Return the factory-default configuration.

    Defaults are opinionated (Claude-Skills: take a position): GitHub,
    clock, system and weather on; notes off until the user adds a note.
    GitHub username is empty -> the widget runs in labelled demo mode
    until the user sets a real username in Settings.
    """
    return AppConfig(
        widgets=[
            WidgetConfig(id="github", x=40, y=40, width=360, height=300,
                         settings={"username": "", "show_repos": 5}),
            WidgetConfig(id="clock", x=420, y=40, width=300, height=150),
            WidgetConfig(id="system", x=420, y=210, width=300, height=220),
            WidgetConfig(id="weather", x=40, y=360, width=360, height=200,
                         settings={"city": "Красноярск", "latitude": 56.0106,
                                   "longitude": 92.8526}),
            WidgetConfig(id="notes", enabled=False, x=740, y=40, width=320,
                         height=260),
        ]
    )


def _coerce_widget(raw: Any) -> WidgetConfig:
    if not isinstance(raw, dict):
        raise ConfigError(f"widget entry must be an object, got {type(raw).__name__}")
    widget_id = raw.get("id")
    if not isinstance(widget_id, str) or not widget_id:
        raise ConfigError("widget entry is missing a string 'id'")
    settings = raw.get("settings", {})
    if not isinstance(settings, dict):
        raise ConfigError(f"widget '{widget_id}': 'settings' must be an object")
    return WidgetConfig(
        id=widget_id,
        enabled=bool(raw.get("enabled", True)),
        x=int(raw.get("x", 40)),
        y=int(raw.get("y", 40)),
        width=int(raw.get("width", 340)),
        height=int(raw.get("height", 220)),
        settings=dict(settings),
    )


def parse_config(data: Any) -> AppConfig:
    """Parse already-decoded JSON data into an :class:`AppConfig`.

    Raises :class:`ConfigError` with a human-readable reason (never a
    traceback) when the shape is unusable.
    """
    if not isinstance(data, dict):
        raise ConfigError(f"config root must be a JSON object, got {type(data).__name__}")
    widgets_raw = data.get("widgets", [])
    if not isinstance(widgets_raw, list):
        raise ConfigError("'widgets' must be a list")
    widgets = [_coerce_widget(item) for item in widgets_raw]
    try:
        opacity = float(data.get("opacity", 0.96))
        refresh = int(data.get("refresh_interval", 300))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"numeric field is not a number: {exc}") from exc
    # Keep the raw theme value: validate_config reports unknown names and
    # get_theme() falls back to dark at render time.
    theme = data.get("theme", "dark")
    if not isinstance(theme, str):
        theme = str(theme)
    return AppConfig(
        version=int(data.get("version", 1)),
        theme=theme,
        opacity=opacity,
        autostart=bool(data.get("autostart", False)),
        start_minimized=bool(data.get("start_minimized", True)),
        refresh_interval=refresh,
        widgets=widgets,
    )


def load_config(path: Path | str | None = None) -> AppConfig:
    """Load configuration from ``path`` (default: per-user location).

    Missing file -> defaults (and the file is created on next save).
    Malformed file -> the original is backed up to ``config.json.bak``
    and defaults are returned; the caller can surface the backup path.
    """
    target = Path(path) if path else default_config_path()
    if not target.exists():
        return default_config()
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"cannot read config file '{target}': {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        backup = target.with_suffix(".json.bak")
        try:
            backup.write_text(text, encoding="utf-8")
        except OSError:
            pass
        raise ConfigError(
            f"config file '{target}' is not valid JSON ({exc}); "
            f"original backed up to '{backup}'"
        ) from exc
    return parse_config(data)


def save_config(config: AppConfig, path: Path | str | None = None) -> Path:
    """Atomically save ``config`` to ``path`` and return the path used."""
    target = Path(path) if path else default_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(config), ensure_ascii=False, indent=2)
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.write("\n")
        os.replace(tmp_name, target)
    except OSError:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return target


@dataclass
class Finding:
    """One grounded validation finding (output-standard rule 4+5)."""

    field: str
    value: str
    rule: str
    fix: str

    def to_dict(self) -> dict[str, str]:
        """Return a JSON-serialisable dict."""
        return asdict(self)


def validate_config(config: AppConfig) -> list[Finding]:
    """Validate ``config`` and return grounded findings (empty = PASS).

    Each finding quotes the offending value, names the rule and gives
    the exact fix, per the Claude-Skills output standard.
    """
    findings: list[Finding] = []
    if config.theme not in ("dark", "light"):
        findings.append(Finding(
            "theme", repr(config.theme),
            "theme must be 'dark' or 'light'",
            "Set \"theme\": \"dark\" (or \"light\") in config.json.",
        ))
    if not (0.3 <= config.opacity <= 1.0):
        findings.append(Finding(
            "opacity", repr(config.opacity),
            "opacity must be between 0.3 and 1.0",
            "Set \"opacity\" to a value in [0.3, 1.0], e.g. 0.96.",
        ))
    if not (30 <= config.refresh_interval <= 3600):
        findings.append(Finding(
            "refresh_interval", repr(config.refresh_interval),
            "refresh_interval must be between 30 and 3600 seconds",
            "Set \"refresh_interval\" to e.g. 300.",
        ))
    seen: set[str] = set()
    for item in config.widgets:
        if item.id in seen:
            findings.append(Finding(
                f"widgets[{item.id}]", item.id,
                "duplicate widget id",
                f"Remove the duplicate '{item.id}' entry from \"widgets\".",
            ))
        seen.add(item.id)
        if item.id not in KNOWN_WIDGETS:
            findings.append(Finding(
                f"widgets[{item.id}]", item.id,
                f"unknown widget id (known: {', '.join(KNOWN_WIDGETS)})",
                f"Use one of: {', '.join(KNOWN_WIDGETS)}.",
            ))
        if not (120 <= item.width <= 1200 and 80 <= item.height <= 900):
            findings.append(Finding(
                f"widgets[{item.id}].size", f"{item.width}x{item.height}",
                "widget size must be 120..1200 x 80..900 px",
                f"Set width/height for '{item.id}' inside the allowed range.",
            ))
        if item.id == "github":
            username = str(item.settings.get("username", "")).strip()
            if username and not _GITHUB_USERNAME_RE.match(username):
                findings.append(Finding(
                    "widgets[github].settings.username", repr(username),
                    "GitHub username must be 1-39 chars, letters/digits/hyphens, "
                    "not starting/ending with a hyphen",
                    "Fix the username or leave it empty for demo mode.",
                ))
        if item.id == "weather":
            for key in ("latitude", "longitude"):
                raw = item.settings.get(key)
                if raw is not None:
                    try:
                        float(raw)
                    except (TypeError, ValueError):
                        findings.append(Finding(
                            f"widgets[weather].settings.{key}", repr(raw),
                            f"{key} must be a number",
                            f"Set \"{key}\" to a decimal number, e.g. 56.01.",
                        ))
    return findings


def is_valid_github_username(username: str) -> bool:
    """Return True when ``username`` follows GitHub username rules."""
    return bool(_GITHUB_USERNAME_RE.match(username.strip()))
