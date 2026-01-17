@echo off
echo Starting MRPortrait...

cd /d "%~dp0"

if not exist venv (
    echo Virtual environment not found. Please run setup.bat first.
    pause
    exit /b
)

call venv\Scripts\activate.bat
python app.py
pause
