@echo off
REM ==========================================================
REM  SieveLab - High-Performance Arithmetic Computing
REM  Double-click this file to install (first time) and launch.
REM ==========================================================
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found. Install Python 3.10+ from https://www.python.org/downloads/
    echo         and tick "Add python.exe to PATH" during installation.
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Could not create the virtual environment.
        pause
        exit /b 1
    )
)

call "venv\Scripts\activate.bat"

python -c "import streamlit, plotly, pandas, numpy" >nul 2>nul
if errorlevel 1 (
    echo [2/3] Installing dependencies - this happens only once...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Dependency installation failed. Check your internet connection.
        pause
        exit /b 1
    )
)

echo [3/3] Starting SieveLab at http://localhost:8501  (press Ctrl+C to stop)
REM Open the browser a few seconds after the server starts
start "" cmd /c "timeout /t 5 /nobreak >nul & start http://localhost:8501"
streamlit run app.py
pause
