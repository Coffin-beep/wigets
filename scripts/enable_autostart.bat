@echo off
REM Enable Wigets autostart on Windows 11 (registry Run key, no admin needed).
REM Usage: scripts\enable_autostart.bat [path\to\Wigets.exe]
setlocal
set "EXE=%~1"
if "%EXE%"=="" set "EXE=%~dp0..\dist\Wigets.exe"
if not exist "%EXE%" (
    echo BLOCKED: executable not found: %EXE%
    echo Build it first: scripts\build_exe.bat
    echo Or pass the path: scripts\enable_autostart.bat C:\path\to\Wigets.exe
    exit /b 2
)
python "%~dp0..\tools\autostart_manager.py" enable --exe "%EXE%"
if %ERRORLEVEL%==0 (
    echo PASS: Wigets will start with Windows 11.
    echo Verify: Task Manager ^> Startup apps ^> Wigets
) else (
    echo FIX: autostart was not registered, see the message above.
)
endlocal
