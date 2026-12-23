@echo off
setlocal
cd /d "%~dp0"
python -B pencere.py
if errorlevel 1 pause
