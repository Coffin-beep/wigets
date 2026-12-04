# Session Context — wigets (for future sessions)

> Этот файл — контекст для новых сессий. Главное правило ниже.

## Готовый промпт для новой сессии (скопируй целиком)

```
Работай над репозиторием wigets. Сначала выполни: git checkout main && git pull,
затем прочитай CONTEXT.md и README.md в корне репозитория.
ЖЁСТКОЕ ПРАВИЛО: не создавай ветки (никаких git checkout -b / switch -c),
не открывай PR из побочных веток — коммить и пушь ТОЛЬКО в main:
  git add -A && git commit -m "<conventional commit>" && git push origin main
Перед коммитом обязательно: python -m unittest discover -s tests (все должны пройти).
Задача: <вставь задачу>.
```

## Standing instruction (from the user) — READ FIRST

**⛔ НЕ создавай новые ветки. НЕ переключайся на другие ветки. Весь код пиши сразу в `main`.**

Пользователь явно сказал: «пиши код сразу в ветку main». Если платформа сессии
 sama завела техническую ветку (например, `arena/...`) — работай в ней, но
 **не создавай feature-ветки и не открывай PR из них**; цель — main.

Правильный порядок действий в новой сессии:
1. `git checkout main && git pull` (или, если сессия заперта на ветке Arena —
   работай там, а в main изменения попадут через merge PR #1).
2. Пиши код, прогоняй `python -m unittest discover -s tests`.
3. `git add -A && git commit -m "feat: ..." && git push origin main`.

Запрещено: `git checkout -b ...`, `git switch -c ...`, pull request из feature-веток.

История: в прошлой сессии агент сразу создал новую ветку вместо main — так не делай.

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
