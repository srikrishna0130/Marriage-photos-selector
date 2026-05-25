@echo off
REM Wedding Photo Selector - Windows launcher.
REM
REM Goal: minimum surface area in the user's task bar.
REM   * If the app is already running, open the browser and exit. (0 new windows.)
REM   * Otherwise spawn exactly two persistent windows: Backend, Frontend.
REM   * Use a single PowerShell process to wait for readiness — older
REM     versions of this script spawned PowerShell 30 times in a polling
REM     loop, which flashed extra consoles.
REM   * The launcher window itself auto-closes once the browser opens
REM     (it pauses only on the error paths so the user can read messages).

setlocal enabledelayedexpansion
cd /d "%~dp0"

REM ----- Setup checks ---------------------------------------------------
if not exist "backend\venv\Scripts\python.exe" (
    echo ERROR: Backend virtual environment not found!
    echo Please run: cd backend ^&^& python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)
if not exist "frontend\node_modules" (
    echo ERROR: Frontend dependencies not installed!
    echo Please run: cd frontend ^&^& npm install
    pause
    exit /b 1
)

REM ----- Reuse an already-running instance ------------------------------
REM Don't open a new pair of consoles if the user double-clicks the
REM launcher while the app is already up — just open the browser.
powershell -NoProfile -Command ^
    "try { (Invoke-WebRequest -Uri 'http://localhost:5173/' -UseBasicParsing -TimeoutSec 1) | Out-Null; exit 0 } catch { exit 1 }" ^
    >nul 2>&1
if !errorlevel! equ 0 (
    echo Already running — opening browser.
    start "" "http://localhost:5173"
    exit /b 0
)

REM ----- Detect a half-broken state (one port up, the other down) -------
set "PORT_IN_USE="
for /f "tokens=2 delims=:" %%P in ('netstat -ano ^| findstr /R /C:":5000 .*LISTENING" /C:":5173 .*LISTENING" 2^>nul') do (
    for /f "tokens=1" %%Q in ("%%P") do set "PORT_IN_USE=!PORT_IN_USE! %%Q"
)
if defined PORT_IN_USE (
    echo.
    echo WARNING: One of the Wedding Photo Selector ports is in use,
    echo but the frontend is not responding on :5173.
    echo    Ports in use:!PORT_IN_USE!
    echo.
    echo    Close any leftover "Wedding Photo Selector - Backend/Frontend"
    echo    windows and re-run this launcher.
    echo.
    pause
    exit /b 1
)

REM ----- Spawn backend + frontend ---------------------------------------
echo Starting backend + frontend...
start "Wedding Photo Selector - Backend"  "%~dp0start_backend.cmd"
start "Wedding Photo Selector - Frontend" "%~dp0start_frontend.cmd"

REM ----- Wait for readiness in a SINGLE PowerShell process --------------
REM ``-WindowStyle Hidden`` keeps the polling process invisible (the
REM launcher console still shows progress because powershell inherits
REM the parent console anyway, but the flag suppresses any flicker on
REM machines configured otherwise).
echo Waiting for http://localhost:5173 ...
powershell -NoProfile -WindowStyle Hidden -Command ^
    "$ok = $false; for ($i = 0; $i -lt 60; $i++) { try { (Invoke-WebRequest -Uri 'http://localhost:5173/' -UseBasicParsing -TimeoutSec 1) | Out-Null; $ok = $true; break } catch { Start-Sleep -Milliseconds 500 } }; if ($ok) { exit 0 } else { exit 1 }" ^
    >nul 2>&1

if !errorlevel! neq 0 (
    echo.
    echo WARNING: Frontend did not become reachable within 30 seconds.
    echo    Check the "Wedding Photo Selector - Frontend" window for errors.
    pause
    exit /b 1
)

REM ----- Open the browser and exit immediately --------------------------
start "" "http://localhost:5173"
exit /b 0
