# wigets

Desktop widgets with autostart for **Windows 11**: frameless, always-on-top
widgets that start with the OS, live in the system tray, and show GitHub
activity, clock, system stats, weather and notes.

Pure Python 3.10+ standard library (tkinter included with Windows Python) —
**no pip installs needed to run from source**. Inspired by the
[Claude-Skills](https://github.com/borghei/Claude-Skills) standards:
stdlib-only tools, `--format text|json`, exit codes `0 / 1 / 2`, verdict lines
(`PASS` / `FIX n issues` / `BLOCKED: reason`), and no secrets in code.

## Quick start (Windows 11)

```bat
:: run from source with demo data (no token, no network needed)
scripts\run_dev.bat

:: build Wigets.exe and register it to start with Windows
scripts\build_exe.bat
scripts\enable_autostart.bat "%CD%\dist\Wigets.exe"
```

Or from Python directly:

```bash
python main.py --demo      # labelled demo data
python main.py --tray      # start minimized to the tray
python main.py --help
```

## Autostart

Autostart uses the **per-user registry Run key**
(`HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Wigets`) — no admin
rights needed on Windows 11. The Startup folder and Task Scheduler are
available as fallbacks. The app is single-instance: a second launch exits
with code 1 instead of duplicating widgets.

```bash
python tools/autostart_manager.py enable --exe "C:\path\to\Wigets.exe"
python tools/autostart_manager.py status
python tools/autostart_manager.py disable
```

Verify in **Task Manager → Startup apps → Wigets**.

## Widgets

| Widget  | What it shows | Data source |
|---------|---------------|-------------|
| GitHub  | profile, repos with stars, latest events | GitHub REST API (token from `GITHUB_TOKEN` env var only, never stored) |
| Clock   | time, date (Russian weekday/month names) | local clock |
| System  | CPU / RAM / disk | OS APIs |
| Weather | temperature, conditions for a city | Open-Meteo (keyless) |
| Notes   | todo list persisted to `notes.json` | local file |

All network widgets fetch in a background thread, cache the last good
result, and fall back to labelled demo data when offline — the UI never
freezes or shows a traceback.

## Configuration

Config lives in `%LOCALAPPDATA%\Wigets\config.json` (atomic writes, automatic
`.bak` backup on corruption). Edit it in the settings window (tray → Settings)
or by hand, then validate:

```bash
python tools/config_validator.py "%LOCALAPPDATA%\Wigets\config.json"
```

## CLI tools (Claude-Skills output standard)

Every tool supports `--help` (exit 0) and `--format text|json`; exit codes are
`0` clean, `1` findings to fix, `2` unusable input — never a traceback.

| Tool | Purpose |
|------|---------|
| `tools/config_validator.py` | validate a config file or stdin, one fix per finding |
| `tools/github_activity.py` | GitHub activity summary CLI (`--demo` for offline) |
| `tools/autostart_manager.py` | enable / disable / status of autostart |
| `tools/widget_doctor.py` | installation diagnostics (`--no-network` for offline) |

`tools/assets/contract.json` lists sound/flawed/malformed runs that
`tests/test_tools_contract.py` executes end to end.

## Security

- The GitHub token is read **only** from the `GITHUB_TOKEN` / `GH_TOKEN`
  environment variables and is never written to config, logs, or disk.
- GitHub usernames are validated before being interpolated into URLs.
- Config writes are confined to the per-user config directory.

## Project layout

```
main.py                 entry point
wigets/                 app package (config, autostart, tray, widgets, settings)
tools/                  stdlib CLI tools + assets/contract.json
scripts/                Windows .bat helpers (run, build, autostart)
skills/windows-widgets/ skill package (SKILL.md + assets) per Claude-Skills layout
tests/                  unittest suite (runs headless, no display needed)
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Skill package

`skills/windows-widgets/SKILL.md` follows the Claude-Skills package format
(name, description, license, metadata) with workflows, confidence levels,
anti-patterns and exit codes for working on this project with Claude Code.
