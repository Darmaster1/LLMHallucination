@echo off
title Setup Only - LLM Hallucination Detector
color 0B

echo Setting up environment (no launch)...
echo.

py -3.11 --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3.11 not found.
    echo Download from: https://www.python.org/downloads/release/python-3119/
    pause
    exit /b 1
)

if not exist venv\ (
    py -3.11 -m venv venv
)
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm

if not exist .env (
    copy .env.example .env
)

echo.
echo ============================================
echo  Setup complete!
echo  Edit .env with your API keys, then run
echo  launch.bat to start the app.
echo ============================================
pause
