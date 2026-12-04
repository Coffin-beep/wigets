"""Widget registry.

Module: widgets/__init__.py
Description: Maps widget ids to their classes. GUI classes are imported
lazily so headless tools and tests never need tkinter.
Usage: from wigets.widgets import get_widget_class, WIDGET_CLASSES
"""

from __future__ import annotations

from typing import Any

WIDGET_CLASSES: dict[str, str] = {
    "github": "wigets.widgets.github:GitHubWidget",
    "clock": "wigets.widgets.clock:ClockWidget",
    "system": "wigets.widgets.system:SystemWidget",
    "weather": "wigets.widgets.weather:WeatherWidget",
    "notes": "wigets.widgets.notes:NotesWidget",
}

WIDGET_TITLES: dict[str, str] = {
    "github": "GitHub Activity",
    "clock": "Часы",
    "system": "Система",
    "weather": "Погода",
    "notes": "Заметки",
}


def get_widget_class(widget_id: str) -> Any:
    """Return the widget class for ``widget_id`` or raise ``KeyError``."""
    if widget_id not in WIDGET_CLASSES:
        raise KeyError(f"unknown widget '{widget_id}' (known: {', '.join(WIDGET_CLASSES)})")
    module_path, class_name = WIDGET_CLASSES[widget_id].split(":")
    import importlib

    module = importlib.import_module(module_path)
    return getattr(module, class_name)
