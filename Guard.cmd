@echo off
setlocal
cd /d "%~dp0"
set "out=reports\GuardDemo-%RANDOM%-%RANDOM%"
if exist "%out%" exit /b 2
python -B poll_guard.py examples\frequency.jsonl --expect 48 --max-age 180 --max-calls 28 --output "%out%"
if errorlevel 2 (
    pause
    exit /b 2
)
if not exist "%out%\Guard.html" exit /b 2
start "" "%out%\Guard.html"
