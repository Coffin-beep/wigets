"""Weather widget (Open-Meteo, no API key).

Module: widgets/weather.py
Description: Current temperature, condition and wind for a configurable
location. Uses the free Open-Meteo API with an on-disk cache and a
labelled demo fallback when offline.
Usage: WeatherWidget(root, theme, config, on_close)
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from typing import Any

from wigets.config import cache_dir
from wigets.widgets.base import WidgetBase

_CODE_RU = {
    0: "ясно", 1: "преимущественно ясно", 2: "переменная облачность",
    3: "пасмурно", 45: "туман", 48: "туман", 51: "морось", 53: "морось",
    55: "морось", 61: "дождь", 63: "дождь", 65: "сильный дождь",
    71: "снег", 73: "снег", 75: "сильный снег", 80: "ливень",
    81: "ливень", 82: "сильный ливень", 95: "гроза", 96: "гроза",
    99: "гроза",
}


def _fetch(lat: float, lon: float) -> dict[str, Any]:
    url = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&current=temperature_2m,weather_code,wind_speed_10m&timezone=auto")
    request = urllib.request.Request(
        url.format(lat=lat, lon=lon),
        headers={"User-Agent": "Wigets/1.0"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


class WeatherWidget(WidgetBase):
    """Weather widget."""

    widget_id = "weather"
    title_text = "Погода"

    def __init__(self, root: Any, theme: Any, config: Any,
                 on_close: Any = None, refresh_interval: int = 900,
                 demo: bool = False, **kwargs: Any) -> None:
        super().__init__(root, theme, config, on_close, **kwargs)
        self._refresh_interval = max(60, refresh_interval)
        self._demo = demo
        import tkinter as tk

        city = str(config.settings.get("city", "Красноярск"))
        self._city = tk.Label(self._body, text=city, bg=self.theme.bg,
                              fg=self.theme.fg_dim, font=("Segoe UI", 10))
        self._city.pack(pady=(10, 0))
        self._temp = tk.Label(self._body, text="—", bg=self.theme.bg,
                              fg=self.theme.fg, font=("Segoe UI", 32, "bold"))
        self._temp.pack()
        self._desc = tk.Label(self._body, text="", bg=self.theme.bg,
                              fg=self.theme.fg, font=("Segoe UI", 11))
        self._desc.pack()
        self._wind = tk.Label(self._body, text="", bg=self.theme.bg,
                              fg=self.theme.fg_dim, font=("Segoe UI", 9))
        self._wind.pack(pady=(4, 10))
        self.refresh()
        self._schedule()

    def refresh(self) -> None:
        """Fetch weather in a thread and repaint."""
        settings = self.widget_config.settings
        try:
            lat = float(settings.get("latitude", 56.0106))
            lon = float(settings.get("longitude", 92.8526))
        except (TypeError, ValueError):
            lat, lon = 56.0106, 92.8526

        def work() -> None:
            demo = self._demo
            try:
                if demo:
                    raise urllib.error.URLError("demo")
                data = _fetch(lat, lon)
                current = data.get("current", {})
                self._write_cache(current)
                self.after(0, lambda: self._paint(current, demo=False))
            except Exception:
                cached = self._read_cache()
                if cached is not None:
                    self.after(0, lambda: self._paint(cached, demo=False, cached=True))
                else:
                    self.after(0, lambda: self._paint(
                        {"temperature_2m": -12.0, "weather_code": 3,
                         "wind_speed_10m": 4.0}, demo=True))

        threading.Thread(target=work, daemon=True).start()

    def _paint(self, current: dict[str, Any], demo: bool = False,
               cached: bool = False) -> None:
        if not self.winfo_exists():
            return
        temp = current.get("temperature_2m")
        code = int(current.get("weather_code", 0) or 0)
        wind = current.get("wind_speed_10m")
        badge = " · DEMO" if demo else (" · кэш" if cached else "")
        self._temp.config(text=f"{temp:.0f}°C" if isinstance(temp, (int, float)) else "—")
        self._desc.config(text=f"{_CODE_RU.get(code, '—')}{badge}")
        self._wind.config(text=f"ветер {wind:.0f} м/с" if isinstance(wind, (int, float)) else "")

    def _cache_path(self) -> Any:
        return cache_dir() / "weather.json"

    def _write_cache(self, current: dict[str, Any]) -> None:
        try:
            path = self._cache_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"current": current, "at": time.time()},
                                       ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def _read_cache(self) -> dict[str, Any] | None:
        try:
            data = json.loads(self._cache_path().read_text(encoding="utf-8"))
            if time.time() - float(data.get("at", 0)) > 3600:
                return None
            return data.get("current")
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return None

    def _schedule(self) -> None:
        self.after(self._refresh_interval * 1000, self._tick)

    def _tick(self) -> None:
        if self.winfo_exists():
            self.refresh()
            self._schedule()
