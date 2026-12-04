@echo off
REM Disable Wigets autostart on Windows 11.
python "%~dp0..\tools\autostart_manager.py" disable
if %ERRORLEVEL%==0 (echo PASS: autostart disabled.) else (echo FIX: see message above.)
