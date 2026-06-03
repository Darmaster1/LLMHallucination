#!/usr/bin/env bash
# One-shot setup: create venv, install deps, download spaCy model
set -euo pipefail

echo "Setting up LLM Hallucination Detection System..."
python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env
echo ""
echo "Setup complete! Edit .env with your API keys, then:"
echo "  source venv/bin/activate && streamlit run app/main.py"
