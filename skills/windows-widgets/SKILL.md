---
name: windows-widgets
description: Desktop widgets with autostart for Windows 11. Use when building widgets, tray apps, or autostart.
license: MIT
metadata:
  version: 1.0.0
  author: Wigets contributors
  category: engineering
  domain: windows-desktop
  updated: 2026-12-04
  tags:
    - windows
    - widgets
    - autostart
    - tkinter
    - github
    - tray
---

# Windows Widgets — Desktop Widgets with Autostart

Build and maintain Wigets: frameless always-on-top desktop widgets for
Windows 11 that start with the OS, live in the tray, and show GitHub
activity, clock, system stats, weather and notes.

## Recommendation

**Use Python 3.10+ with tkinter and the standard library only; register
autostart through the per-user registry Run key.** It needs no admin
rights, no pip installs, and works on a stock Windows 11 Python install.
Alternative: PyQt/Electron only when you need web-grade rendering and
accept a 50 MB+ binary.

## When to Use

- Adding a new widget (clock, GitHub, weather, system, notes).
- Changing autostart (registry Run key, Startup folder, Task Scheduler).
- Debugging tray, single-instance, or config problems.
- Packaging Wigets.exe with PyInstaller for Windows 11.

## Workflows

### 1. Run the app (dev)

```bash
python main.py --demo          # labelled demo data, no network needed
python main.py --tray          # start minimized to the tray
python main.py --config PATH   # custom config file
```

### 2. Enable autostart on Windows 11

```bash
python tools/autostart_manager.py enable --exe "C:\path\to\Wigets.exe"
python tools/autostart_manager.py status
python tools/autostart_manager.py disable
```

The registry method writes `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Wigets`.
Verify in Task Manager → Startup apps. Fallbacks: `--method startup-folder`
or `--method task-scheduler`.

### 3. Validate config and diagnose

```bash
python tools/config_validator.py path\to\config.json
python tools/widget_doctor.py --no-network
python tools/github_activity.py --username <name> --format json
```

### 4. Build Wigets.exe

```bat
scripts\build_exe.bat
```

Output: `dist\Wigets.exe` (windowed, single file). Then enable autostart
pointing at that exe.

## Confidence

### [PROVEN] Registry Run key for per-user autostart

Battle-tested on Windows 10/11; no admin, survives updates, readable by
Settings → Apps → Startup. Use it by default.

### [RECOMMENDED] Stdlib-only Python + tkinter

Strong evidence: zero dependencies, `python main.py` works immediately.
Escape hatch: PyInstaller only at packaging time, never at runtime.

### [EXPERIMENTAL] ctypes tray icon

Works on Windows 11 but the Win32 message loop is fiddly. Risk: tray
fails silently on some builds — the app must keep running without it
(settings window stays available). Never let tray errors crash the app.

## Anti-Patterns

### Storing the GitHub token in config.json

**Mistake:** Saving `GITHUB_TOKEN` into the JSON config for convenience.
**Why it happens:** It feels like "just another setting".
**Instead:** Read the token only from the `GITHUB_TOKEN` / `GH_TOKEN`
environment variables. Never log it, never write it to disk.

### Blocking the UI thread on network calls

**Mistake:** Calling `urllib` directly in a widget's `refresh()`.
**Why it happens:** It works in the demo, then the window freezes.
**Instead:** Fetch in a daemon thread, repaint via `after(0, ...)`, fall
back to the on-disk cache when offline.

### Registering autostart with a relative path

**Mistake:** Writing `python main.py --tray` into the Run key.
**Why it happens:** It works when you launch from the repo folder.
**Instead:** Resolve the executable to an absolute path
(`Path(executable).resolve()`) and quote it when it contains spaces.

### Duplicating widgets on every logon

**Mistake:** No single-instance guard, so autostart spawns a new copy
each login.
**Why it happens:** The Run key fires even when the app is already up.
**Instead:** Hold a file lock in the config directory
(`wigets.lock`, `msvcrt.locking` on Windows) and exit with code 1 when
another instance owns it.

## Files

| File | Purpose |
|------|---------|
| `wigets/app.py` | Main loop, single instance, tray wiring |
| `wigets/config.py` | Load/validate/save `config.json` (atomic writes) |
| `wigets/autostart.py` | Registry / Startup folder / Task Scheduler |
| `wigets/github_client.py` | GitHub API, cache, demo mode (stdlib urllib) |
| `wigets/tray.py` | Windows tray icon via ctypes |
| `wigets/widgets/*.py` | One file per widget, shared `WidgetBase` |
| `tools/*.py` | CLIs with verdict + exit 0/1/2, `--format text\|json` |
| `tools/assets/contract.json` | Sound/flawed/malformed runs per output standard |

## Exit Codes (all tools)

| Code | Meaning |
|------|---------|
| 0 | Clean / done (`PASS`) |
| 1 | Findings the user must act on (`FIX n issues`) |
| 2 | Unusable input (`BLOCKED: <reason>`) — never a traceback |

## Security Notes

- No secrets in code or config; token via environment only.
- Validate the GitHub username before interpolating it into a URL.
- Safe paths: resolve and confine writes to the config directory.
- All network calls have a 10 s timeout and a cache fallback.
