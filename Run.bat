@echo off
cd /d "%~dp0"
echo Starting Polyclinic Information System...
python -m pip install -r requirements.txt
python main.py
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to launch application. Check Python installation.
    pause
)
