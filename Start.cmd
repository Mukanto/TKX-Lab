@echo off
setlocal
cd /d "%~dp0"
python -B desktop.py
if errorlevel 1 pause
