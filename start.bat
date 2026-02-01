@echo off
REM Wedding Photo Selector - Windows Startup Script
REM Simple batch file to start both servers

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

echo [1/3] Starting backend server...
start "Wedding Photo Selector - Backend" /D backend cmd /k "venv\Scripts\activate && python app.py"

echo [2/3] Waiting for backend to initialize...
timeout /t 3 /nobreak >nul

echo [3/3] Starting frontend server...
start "Wedding Photo Selector - Frontend" /D frontend cmd /k "npm run dev"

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

timeout /t 5 /nobreak >nul
start http://localhost:5173

echo Opening browser...
echo.
echo You can close this window now.
pause
