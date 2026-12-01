@echo off
title BRUSH-MONITOR Dashboard Launcher
color 0B

echo.
echo  ================================================
echo    BRUSH-MONITOR - DC Motor Monitoring System
echo    SECTOR-7 -- ESP32 Motor Monitoring Unit
echo  ================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Python not found!
    echo.
    echo  Please install Python 3.11 from:
    echo  https://www.python.org/downloads/
    echo.
    echo  Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)

REM Check if streamlit is installed
python -m streamlit --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [INFO] Installing required packages...
    echo.
    pip install -r requirements.txt
    echo.
)

echo  [OK] Starting BRUSH-MONITOR Dashboard...
echo  [OK] Opening browser at http://localhost:8501
echo.
echo  Press Ctrl+C to stop the dashboard.
echo.

python -m streamlit run app.py --server.port 8501 --browser.gatherUsageStats false

pause
