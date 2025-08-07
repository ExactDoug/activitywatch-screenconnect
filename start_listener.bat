@echo off
REM ScreenConnect ActivityWatch Listener Launcher
REM This script starts the ScreenConnect ActivityWatch listener

cd /d "%~dp0"

echo Starting ScreenConnect ActivityWatch Listener...
echo ================================================
echo.
echo Press Ctrl+C to stop the listener
echo.

python activitywatch_screenconnect_listener.py

echo.
echo Listener stopped.
pause
