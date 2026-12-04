"""Tests for the widget registry and system metrics (no display needed)."""

import unittest

from wigets.widgets import WIDGET_CLASSES, get_widget_class
from wigets.widgets.system import _disk_percent, _ram_percent


class TestWidgetRegistry(unittest.TestCase):
    def test_all_known_widgets_registered(self) -> None:
        for widget_id in ("github", "clock", "system", "weather", "notes"):
            self.assertIn(widget_id, WIDGET_CLASSES)

    def test_unknown_widget_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            get_widget_class("nope")

    def test_widget_classes_importable_without_display(self) -> None:
        # Importing the module must not require a display or tkinter.
        import wigets.widgets.github  # noqa: F401
        import wigets.widgets.clock  # noqa: F401
        import wigets.widgets.weather  # noqa: F401
        import wigets.widgets.notes  # noqa: F401


class TestSystemMetrics(unittest.TestCase):
    def test_ram_percent_in_range(self) -> None:
        percent, _text = _ram_percent()
        self.assertGreaterEqual(percent, 0.0)
        self.assertLessEqual(percent, 100.0)

    def test_disk_percent_in_range(self) -> None:
        percent, _text = _disk_percent()
        self.assertGreaterEqual(percent, 0.0)
        self.assertLessEqual(percent, 100.0)


if __name__ == "__main__":
    unittest.main()
