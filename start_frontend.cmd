@echo off
REM Helper script that activates fnm (if installed) and starts the Vite dev server.
REM Lives next to start.bat and is invoked from a spawned cmd window, so PATH
REM tweaks here don't pollute the parent shell.

setlocal enabledelayedexpansion
cd /d "%~dp0frontend"

REM If npm is already on PATH, use it directly.
where npm >nul 2>nul
if not errorlevel 1 goto :run

REM Otherwise activate fnm (Fast Node Manager) if available.
where fnm >nul 2>nul
if errorlevel 1 (
    echo ERROR: neither 'npm' nor 'fnm' is on PATH.
    echo Install Node.js from https://nodejs.org/ or add npm to your PATH.
    pause
    exit /b 1
)

for /f "usebackq tokens=*" %%a in (`fnm env --shell cmd`) do (
    %%a
)

where npm >nul 2>nul
if errorlevel 1 (
    echo ERROR: fnm did not provide an active Node version.
    echo Run 'fnm use default' once, or set a default with 'fnm default ^<version^>'.
    pause
    exit /b 1
)

:run
echo Using Node from:
where node
echo.
npm run dev
