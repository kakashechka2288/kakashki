@echo off
cd /d "%~dp0"
echo Running automated tests with pytest...
python -m pip install -r requirements.txt
python -m pytest -v
echo.
pause
