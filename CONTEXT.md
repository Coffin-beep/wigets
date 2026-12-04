# Session Context — wigets (for future sessions)

> Этот файл — контекст для новых сессий. Главное правило ниже.

## Standing instruction (from the user)

**Писать код сразу в ветку `main`** (user: «пиши код сразу в ветку main»).
В этой сессии работа велась в ветке `arena/fb0554bc-wigets` (так требует Arena),
но цель — чтобы итоговый код оказался в `main`. Каналы: merge PR #1
(https://github.com/Coffin-beep/wigets/pull/1, base=main) или прямой push в main
в новой сессии, если правила сессии это позволяют.

## Task

Приложение с автозапуском для разных виджетов на **Windows 11**
(пример: виджет активности GitHub). Ориентир — стандарты
https://github.com/borghei/Claude-Skills (SKILL.md + scripts/ + assets/,
stdlib-only Python, CLI с `--format text|json`, exit-коды 0 clean / 1 findings /
2 unusable input, вердикт PASS/FIX/BLOCKED, без секретов в коде, conventional commits).

## What is built (all committed on arena/fb0554bc-wigets, PR #1 open)

- `main.py`, `wigets/` — приложение: frameless always-on-top виджеты
  (GitHub, clock, system, weather, notes), трей (ctypes), окно настроек,
  single-instance lock, автозапуск через per-user HKCU Run key
  (фолбэки: папка Startup, Task Scheduler).
- GitHub-токен только из env `GITHUB_TOKEN`/`GH_TOKEN`, никогда в конфиг;
  username валидируется перед подстановкой в URL; сеть — в daemon-потоке
  с кэшем и демо-фолбэком.
- `tools/` — CLI: `config_validator.py`, `github_activity.py`,
  `autostart_manager.py`, `widget_doctor.py` + `tools/assets/contract.json`
  и фикстуры sound/flawed/malformed.
- `skills/windows-widgets/SKILL.md` — skill-пакет по формату Claude-Skills.
- `scripts/*.bat` — run_dev / build_exe (PyInstaller) / enable_autostart / disable_autostart.
- `tests/` — 36 headless unittest-тестов, все проходят
  (`python -m unittest discover -s tests`).
- `README.md`, `pyproject.toml`, `.gitignore`.

## How to validate (headless; в Linux-сэндбоксе нет tkinter — это норма)

```bash
python3 -m py_compile main.py wigets/*.py wigets/widgets/*.py tools/*.py tests/*.py
python3 -m unittest discover -s tests
python3 tools/config_validator.py tools/assets/sound_config.json   # exit 0, PASS
python3 tools/config_validator.py tools/assets/flawed_config.json  # exit 1, FIX
python3 tools/github_activity.py --demo                            # exit 0
python3 tools/widget_doctor.py --no-network                        # exit 0/1
```

## Quick start on Windows 11

```bat
scripts\run_dev.bat
scripts\build_exe.bat
scripts\enable_autostart.bat "%CD%\dist\Wigets.exe"
```

## Known gotchas

- В песочнице нет tkinter и `schtasks` — GUI не тестируется здесь,
  автозапуск на Linux идёт через desktop-файл; на Windows 11 — реестр.
- argparse: значения, начинающиеся с `-`, передавай как `--username=-bad-`.
- Тема в конфиге: невалидное значение сохраняется как есть (валидатор ругнётся),
  `get_theme()` сам фолбэчит на dark.
