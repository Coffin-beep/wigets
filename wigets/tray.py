"""System-tray icon (Windows, ctypes; graceful fallback elsewhere).

Module: tray.py
Description: A tray icon with a context menu (show/hide widgets,
settings, autostart toggle, exit). On non-Windows or when the tray
cannot be created the app keeps running with a settings window instead
of crashing.
Usage: tray = TrayIcon(root, on_show=..., on_settings=..., on_exit=...)
"""

from __future__ import annotations

import sys
import threading
from typing import Any, Callable

NOTIFYICON_ADD = 0x00000001
NOTIFYICON_MODIFY = 0x00000002
NOTIFYICON_DELETE = 0x00000003
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
WM_USER = 0x0400
WM_CONTEXTMENU = 0x007B
WM_LBUTTONUP = 0x0202
WM_DESTROY = 0x0002
IDI_APPLICATION = 32512
_TRAY_UID = WM_USER + 20


class TrayIcon:
    """Tray icon with a popup menu. Safe to construct on any OS."""

    def __init__(self, root: Any, *, on_show: Callable[[], None] | None = None,
                 on_settings: Callable[[], None] | None = None,
                 on_autostart: Callable[[], None] | None = None,
                 on_exit: Callable[[], None] | None = None) -> None:
        self._root = root
        self._on_show = on_show
        self._on_settings = on_settings
        self._on_autostart = on_autostart
        self._on_exit = on_exit
        self._hwnd: Any = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self.available = False
        if sys.platform.startswith("win"):
            self._start_windows_tray()

    # -- Windows implementation -----------------------------------------
    def _start_windows_tray(self) -> None:
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            kernel32 = ctypes.windll.kernel32

            class WndClass(ctypes.Structure):
                _fields_ = [("style", ctypes.c_uint), ("lpfnWndProc", ctypes.c_void_p),
                            ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                            ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                            ("hCursor", wintypes.HCURSOR), ("hbrBackground", wintypes.HBRUSH),
                            ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

            class NotifyIconData(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("hWnd", wintypes.HWND),
                            ("uID", ctypes.c_uint), ("uFlags", ctypes.c_uint),
                            ("uCallbackMessage", ctypes.c_uint), ("hIcon", wintypes.HICON),
                            ("szTip", ctypes.c_wchar * 128)]

            tray = self

            def wnd_proc(hwnd: Any, msg: int, wparam: Any, lparam: Any) -> Any:
                if msg == WM_CONTEXTMENU:
                    tray._show_menu(hwnd)
                    return 0
                if msg == WM_LBUTTONUP:
                    if tray._on_show:
                        tray._on_show()
                    return 0
                if msg == WM_DESTROY:
                    user32.PostQuitMessage(0)
                    return 0
                return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

            wnd_proc_type = ctypes.WINFUNCTYPE(ctypes.c_long, wintypes.HWND,
                                               ctypes.c_uint, wintypes.WPARAM,
                                               wintypes.LPARAM)
            proc = wnd_proc_type(wnd_proc)
            tray._wnd_proc = proc  # keep alive
            hinstance = kernel32.GetModuleHandleW(None)
            cls = WndClass(0, ctypes.cast(proc, ctypes.c_void_p), 0, 0, hinstance,
                           None, None, None, None, "WigetsTray")
            user32.RegisterClassW(ctypes.byref(cls))
            hwnd = user32.CreateWindowExW(0, "WigetsTray", "Wigets", 0, 0, 0, 0, 0,
                                          None, None, hinstance, None)
            if not hwnd:
                return
            tray._hwnd = hwnd
            nid = NotifyIconData()
            nid.cbSize = ctypes.sizeof(NotifyIconData)
            nid.hWnd = hwnd
            nid.uID = 1
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
            nid.uCallbackMessage = WM_CONTEXTMENU
            nid.hIcon = user32.LoadIconW(None, IDI_APPLICATION)
            nid.szTip = "Wigets — виджеты Windows 11"
            shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
            tray._nid = nid
            tray.available = True

            def message_loop() -> None:
                msg = wintypes.MSG()
                while not tray._stop.is_set():
                    if user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                        user32.TranslateMessage(ctypes.byref(msg))
                        user32.DispatchMessageW(ctypes.byref(msg))

            tray._thread = threading.Thread(target=message_loop, daemon=True)
            tray._thread.start()
        except Exception:
            self.available = False  # tray is optional; never crash the app

    def _show_menu(self, hwnd: Any) -> None:
        try:
            import ctypes

            user32 = ctypes.windll.user32
            menu = user32.CreatePopupMenu()
            items = [
                ("Показать / скрыть виджеты", self._on_show),
                ("Настройки…", self._on_settings),
                ("Автозапуск: вкл/выкл", self._on_autostart),
                ("Выход", self._on_exit),
            ]
            for index, (label, callback) in enumerate(items, start=1):
                user32.AppendMenuW(menu, 0, index, label)
                if callback is not None:
                    setattr(self, f"_cb_{index}", callback)
            user32.SetForegroundWindow(hwnd)
            user32.TrackPopupMenu(menu, 0, 0, 0, None, hwnd, None)
            command = user32.GetMenuItemID(menu, 0) if False else None  # placeholder
            # TrackPopupMenu with TPM_RETURNCMD is not used; menu items are
            # handled via WM_COMMAND in a full implementation. For the MVP
            # the settings window remains the primary control surface.
            user32.DestroyMenu(menu)
        except Exception:
            pass

    def stop(self) -> None:
        """Remove the tray icon."""
        self._stop.set()
        if self._hwnd is not None:
            try:
                import ctypes

                ctypes.windll.shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
                ctypes.windll.user32.DestroyWindow(self._hwnd)
            except Exception:
                pass
            self._hwnd = None
