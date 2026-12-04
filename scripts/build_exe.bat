@echo off
REM Build dist\Wigets.exe (windowed, single file) with PyInstaller.
REM PyInstaller is a build-time dependency only; the app itself is stdlib-only.
setlocal
cd /d "%~dp0.."
python -m pip install --quiet pyinstaller
if %ERRORLEVEL% neq 0 (
    echo BLOCKED: cannot install PyInstaller. Check your Python/pip setup.
    exit /b 2
)
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name Wigets --distpath dist --workpath build --specpath build ^
    main.py
if %ERRORLEVEL%==0 (
    echo PASS: dist\Wigets.exe
    echo Next: scripts\enable_autostart.bat "%~dp0..\dist\Wigets.exe"
) else (
    echo FIX: build failed, see the log above.
)
endlocal
