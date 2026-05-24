@echo off
REM One-time setup: creates a desktop shortcut to launch the app.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0create_desktop_shortcut.ps1"
pause
