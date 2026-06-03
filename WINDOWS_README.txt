# Windows Quick Start

## First time (full setup)
Double-click: run_windows.bat

This will automatically:
1. Check you have Python 3.11 (and tell you where to get it if not)
2. Create the virtual environment
3. Install all packages
4. Download the spaCy language model
5. Ask for your API key (paste it in)
6. Launch the app in your browser

## After first-time setup
Double-click: launch.bat
(Skips reinstalling everything, just starts the app)

## Need to reinstall packages?
Double-click: setup.bat

## Recommended free API key
Get a free Groq key at: https://console.groq.com
Select model "Llama 3 (8B) via Groq" in the app.

## Troubleshooting
- "Python 3.11 not found" -> install from https://www.python.org/downloads/release/python-3119/
  (tick "Add Python to PATH" during install)
- App won't start -> make sure you ran run_windows.bat at least once
- API errors -> check your key is correctly pasted in .env
