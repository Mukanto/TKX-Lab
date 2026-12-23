@echo off
setlocal
cd /d "%~dp0"
set "out=reports\SharedDemo-%RANDOM%-%RANDOM%"
if exist "%out%" exit /b 2
python -B shared_feed.py examples\shared.jsonl --expect 12 --max-age 120 --max-calls 7 --output "%out%"
if errorlevel 2 (
    pause
    exit /b 2
)
if not exist "%out%\Shared.html" exit /b 2
start "" "%out%\Shared.html"
