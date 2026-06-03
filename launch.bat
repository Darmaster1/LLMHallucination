@echo off
setlocal enabledelayedexpansion
title LLM Hallucination Detector
color 0A

if not exist venv\ (
    echo Virtual environment not found.
    echo Please run run_windows.bat first to set up.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

:: Load .env keys into environment
if exist .env (
    for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
        if not "%%A"=="" set "%%A=%%B"
    )
)

echo Launching LLM Hallucination Detector...
echo Open http://localhost:8501 in your browser.
echo Press Ctrl+C to stop.
echo.
streamlit run app/main.py
pause
