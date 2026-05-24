@echo off
REM Helper script that activates the backend venv and starts the Flask server.
REM Lives next to start.bat and is invoked from a spawned cmd window.

cd /d "%~dp0backend"

if not exist "venv\Scripts\python.exe" (
    echo ERROR: backend\venv not found.
    echo Run: cd backend ^&^& python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)

call venv\Scripts\activate
python app.py
