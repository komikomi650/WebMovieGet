@echo off
chcp 65001 > nul
cd /d "%~dp0"

if "%~1"=="" (
    python convert_for_tv.py
) else (
    python convert_for_tv.py "%~1"
)

echo.
pause
