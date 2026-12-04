"""Base class for all widgets.

Module: widgets/base.py
Description: Frameless, always-on-top, draggable widget window with a
header bar, context menu and position persistence.
Usage: class MyWidget(WidgetBase): ...

Tkinter is imported lazily at class-definition time only when a display
is available; importing this module on a headless machine must not crash
the CLI tools or the test suite.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wigets.theme import Theme

if TYPE_CHECKING:  # pragma: no cover - typing only
    import tkinter as tk


def _require_tk() -> Any:
    """Import tkinter or raise a clear, user-facing error."""
    try:
        import tkinter as tk  # noqa: F401
        return tk
    except ImportError as exc:  # pragma: no cover - depends on the machine
        raise RuntimeError(
            "tkinter is not available in this Python. On Windows 11, "
            "reinstall Python from python.org and keep 'tcl/tk and IDLE' "
            "checked in the installer."
        ) from exc


try:
    import tkinter as tk

    class WidgetBase(tk.Toplevel):  # type: ignore[valid-type,misc]
        """Common behaviour for every widget window."""

        widget_id = "base"
        title_text = "Widget"

        def __init__(self, root: Any, theme: Theme, config: Any,
                     on_close: Any = None, **kwargs: Any) -> None:
            super().__init__(root, **kwargs)
            self.theme = theme
            self.widget_config = config
            self._on_close = on_close
            self._drag_start: tuple[int, int] | None = None
            self._build_chrome()
            self._apply_geometry()
            self.protocol("WM_DELETE_WINDOW", self.hide)

        # -- chrome -----------------------------------------------------
        def _build_chrome(self) -> None:
            self.overrideredirect(True)
            self.attributes("-topmost", True)
            self.configure(bg=self.theme.border)
            self._header = tk.Frame(self, bg=self.theme.bg_alt, height=30)
            self._header.pack(fill="x", padx=1, pady=(1, 0))
            self._title_label = tk.Label(
                self._header, text=self.title_text, bg=self.theme.bg_alt,
                fg=self.theme.fg, font=("Segoe UI", 10, "bold"), anchor="w",
            )
            self._title_label.pack(side="left", padx=8)
            self._close_btn = tk.Button(
                self._header, text="✕", width=2, bg=self.theme.bg_alt,
                fg=self.theme.fg_dim, bd=0, activebackground=self.theme.danger,
                command=self.hide,
            )
            self._close_btn.pack(side="right", padx=4)
            self._body = tk.Frame(self, bg=self.theme.bg)
            self._body.pack(fill="both", expand=True, padx=1, pady=(0, 1))
            for widget in (self._header, self._title_label):
                widget.bind("<Button-1>", self._on_drag_start)
                widget.bind("<B1-Motion>", self._on_drag_move)
                widget.bind("<ButtonRelease-1>", self._on_drag_end)
                widget.bind("<Button-3>", self._on_context_menu)

        def _apply_geometry(self) -> None:
            cfg = self.widget_config
            self.geometry(f"{cfg.width}x{cfg.height}+{cfg.x}+{cfg.y}")

        # -- dragging ---------------------------------------------------
        def _on_drag_start(self, event: Any) -> None:
            self._drag_start = (event.x_root, event.y_root)

        def _on_drag_move(self, event: Any) -> None:
            if self._drag_start is None:
                return
            dx = event.x_root - self._drag_start[0]
            dy = event.y_root - self._drag_start[1]
            self._drag_start = (event.x_root, event.y_root)
            x, y = self.winfo_x() + dx, self.winfo_y() + dy
            self.geometry(f"+{x}+{y}")

        def _on_drag_end(self, _event: Any) -> None:
            self._drag_start = None
            self.save_position()

        def save_position(self) -> None:
            """Persist the current position/size into the widget config."""
            try:
                self.widget_config.x = self.winfo_x()
                self.widget_config.y = self.winfo_y()
                self.widget_config.width = self.winfo_width()
                self.widget_config.height = self.winfo_height()
            except Exception:  # window already destroyed; ignore
                pass

        # -- visibility -------------------------------------------------
        def hide(self) -> None:
            """Hide the widget (it stays in the tray / settings)."""
            self.save_position()
            self.withdraw()
            if self._on_close is not None:
                self._on_close(self.widget_id, False)

        def show(self) -> None:
            """Show a hidden widget."""
            self.deiconify()
            self.lift()
            if self._on_close is not None:
                self._on_close(self.widget_id, True)

        def _on_context_menu(self, event: Any) -> None:
            menu = tk.Menu(self, tearoff=0)
            menu.add_command(label="Обновить", command=self.refresh)
            menu.add_command(label="Скрыть", command=self.hide)
            menu.add_command(label="Настройки…", command=self.open_settings)
            menu.post(event.x_root, event.y_root)

        def open_settings(self) -> None:
            """Open the global settings window (overridden by the app)."""
            if self._on_close is not None and hasattr(self._on_close, "open_settings"):
                self._on_close.open_settings()  # type: ignore[attr-defined]

        # -- per-widget API ---------------------------------------------
        def refresh(self) -> None:
            """Refresh widget data (overridden by subclasses)."""

        def set_opacity(self, opacity: float) -> None:
            """Apply window opacity in [0.3, 1.0]."""
            try:
                self.attributes("-alpha", max(0.3, min(1.0, opacity)))
            except Exception:  # some window managers ignore -alpha
                pass

except ImportError:  # pragma: no cover - headless / no-tk machines

    class WidgetBase:  # type: ignore[no-redef]
        """Placeholder so ``import wigets.widgets.base`` never crashes."""

        widget_id = "base"
        title_text = "Widget"

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise RuntimeError(
                "tkinter is not available; widgets need a GUI Python "
                "(on Windows 11, reinstall Python with 'tcl/tk and IDLE' checked)."
            )
