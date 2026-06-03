@echo off
setlocal enabledelayedexpansion
title LLM Hallucination Detector - Setup and Run
color 0A

echo ============================================
echo  LLM Hallucination Detection System
echo  One-Click Setup and Launch (Windows)
echo ============================================
echo.

:: ---- Check Python 3.11 ----
echo [1/5] Checking for Python 3.11...
py -3.11 --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  ERROR: Python 3.11 not found!
    echo.
    echo  Please download and install it from:
    echo  https://www.python.org/downloads/release/python-3119/
    echo.
    echo  IMPORTANT during install:
    echo    Check "Add Python to PATH"
    echo    Check "Install for all users"
    echo.
    echo  Then double-click run_windows.bat again.
    echo.
    pause
    exit /b 1
)
echo  OK - Python 3.11 found.

:: ---- Create virtual environment ----
echo.
echo [2/5] Setting up virtual environment...
if not exist venv\ (
    py -3.11 -m venv venv
    echo  Created new virtual environment.
) else (
    echo  Virtual environment already exists, skipping.
)
call venv\Scripts\activate.bat

:: ---- Install packages ----
echo.
echo [3/5] Installing packages (5-10 mins on first run)...
pip install --upgrade pip -q
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo  ERROR: Installation failed. Check internet connection.
    pause
    exit /b 1
)
echo  All packages installed.

:: ---- spaCy model ----
echo.
echo [4/5] Downloading spaCy English language model...
python -m spacy download en_core_web_sm
echo  spaCy model ready.

:: ---- API key setup ----
echo.
echo [5/5] API Key Configuration
echo.
if not exist .env (
    copy .env.example .env >nul
    echo  Created .env from template.
)

echo  You need at least one API key to use the app.
echo  The easiest FREE option is Groq (Llama 3):
echo    Sign up at https://console.groq.com
echo    Takes about 1 minute.
echo.
set /p GROQ_KEY=  Paste your GROQ_API_KEY (or press Enter to skip): 
if not "!GROQ_KEY!"=="" (
    echo GROQ_API_KEY=!GROQ_KEY!> .env
    echo  Groq API key saved.
)

set /p GEMINI_KEY=  Paste your GEMINI_API_KEY (or press Enter to skip): 
if not "!GEMINI_KEY!"=="" (
    echo GEMINI_API_KEY=!GEMINI_KEY!>> .env
    echo  Gemini API key saved.
)

:: ---- Load .env ----
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
    if not "%%A"=="" set "%%A=%%B"
)

:: ---- Launch ----
echo.
echo ============================================
echo  Launching at http://localhost:8501
echo  Your browser will open automatically.
echo  Press Ctrl+C in this window to stop.
echo ============================================
echo.
streamlit run app/main.py
pause
