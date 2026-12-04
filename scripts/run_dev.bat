@echo off
REM Run Wigets from source with labelled demo data (no network/token needed).
cd /d "%~dp0.."
python main.py --demo
