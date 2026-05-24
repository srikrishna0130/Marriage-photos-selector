@echo off
REM Wedding Photo Selector - Windows Startup Script
REM Simple batch file to start both servers

setlocal enabledelayedexpansion

REM Always work relative to the directory containing this script,
REM so the launcher behaves the same whether double-clicked, run from a
REM terminal, or invoked via a desktop shortcut.
cd /d "%~dp0"

echo.
echo ============================================================
echo    Wedding Photo Selector - Server Startup
echo ============================================================
echo.

REM Check if backend venv exists
if not exist "backend\venv\Scripts\python.exe" (
    echo ERROR: Backend virtual environment not found!
    echo Please run: cd backend ^&^& python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)

REM Check if frontend node_modules exists
if not exist "frontend\node_modules" (
    echo ERROR: Frontend dependencies not installed!
    echo Please run: cd frontend ^&^& npm install
    pause
    exit /b 1
)

REM Detect existing instances so the launcher does not silently fail
REM when a previous run left a server on 5000 or 5173.
set "PORT_IN_USE="
for /f "tokens=2 delims=:" %%P in ('netstat -ano ^| findstr /R /C:":5000 .*LISTENING" /C:":5173 .*LISTENING" 2^>nul') do (
    for /f "tokens=1" %%Q in ("%%P") do set "PORT_IN_USE=!PORT_IN_USE! %%Q"
)
if defined PORT_IN_USE (
    echo.
    echo WARNING: Wedding Photo Selector appears to already be running.
    echo    Ports in use:!PORT_IN_USE!
    echo.
    echo    If the existing instance is healthy, just open http://localhost:5173
    echo    Otherwise close any existing "Wedding Photo Selector - Backend/Frontend"
    echo    windows and re-run this launcher.
    echo.
    pause
    exit /b 1
)

echo [1/3] Starting backend server...
start "Wedding Photo Selector - Backend" "%~dp0start_backend.cmd"

echo [2/3] Waiting for backend to initialize...
timeout /t 3 /nobreak >nul

echo [3/3] Starting frontend server...
start "Wedding Photo Selector - Frontend" "%~dp0start_frontend.cmd"

echo.
echo ============================================================
echo    Servers Starting!
echo ============================================================
echo.
echo    Frontend: http://localhost:5173
echo    Backend:  http://localhost:5000
echo.
echo    Two terminal windows will open:
echo    - Backend (Flask)
echo    - Frontend (Vite)
echo.
echo    Close those windows to stop the servers.
echo ============================================================
echo.

REM Wait for the frontend to actually be reachable before opening a browser,
REM so the desktop-shortcut user does not land on a "connection refused" page.
echo Waiting for frontend on http://localhost:5173 ...
set /a TRIES=0
:waitloop
set /a TRIES+=1
powershell -NoProfile -Command "try { (Invoke-WebRequest -Uri 'http://localhost:5173/' -UseBasicParsing -TimeoutSec 2) | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if !errorlevel! equ 0 goto :ready
if !TRIES! geq 30 goto :timeout
timeout /t 1 /nobreak >nul
goto :waitloop

:timeout
echo.
echo WARNING: Frontend did not become reachable within 30 seconds.
echo    Check the "Wedding Photo Selector - Frontend" window for errors.
goto :open

:ready
echo Frontend is up.

:open
start http://localhost:5173

echo.
echo Opening browser...
echo You can close this window now.
pause

