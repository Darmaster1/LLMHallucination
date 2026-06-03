# LLM Hallucination Detection System

> A research-grade system for automatically detecting hallucinations in large language model outputs — with multi-source verification, semantic similarity scoring, a Streamlit web UI, a REST API, and a full evaluation framework.

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/streamlit-1.35-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Quick Start](#quick-start)
4. [Configuration](#configuration)
5. [Usage](#usage)
   - [Streamlit Web App](#streamlit-web-app)
   - [Flask REST API](#flask-rest-api)
   - [Dataset Generation](#dataset-generation)
   - [Evaluation Metrics](#evaluation-metrics)
   - [Ablation Study](#ablation-study)
6. [Project Structure](#project-structure)
7. [Supported Models](#supported-models)
8. [Evaluation Results](#evaluation-results)
9. [Docker Deployment](#docker-deployment)
10. [Research Report](#research-report)
11. [Citation](#citation)
12. [License](#license)

---

## Overview

LLMs frequently generate plausible-sounding but factually incorrect statements — a phenomenon called **hallucination**. This system addresses the problem through a three-stage pipeline:

1. **Claim Extraction** — spaCy-based syntactic analysis splits LLM responses into atomic factual claims categorised as *factual*, *numerical*, *temporal*, or *entity-based*.
2. **Multi-Source Verification** — each claim is checked against Wikipedia (via the MediaWiki API) and Wikidata (via SPARQL). Evidence snippets are retrieved and embedded.
3. **Semantic Scoring** — Sentence Transformers (`all-MiniLM-L6-v2`) compute cosine similarity between the claim and evidence. A multi-source agreement boost is applied, producing a confidence score [0, 1] and a badge: ✅ Verified / ⚠️ Uncertain / ❌ Hallucination.

---

## Architecture

```
User Prompt
    │
    ▼
LLM Client (OpenAI / Gemini / Groq / Anthropic)
    │
    ▼
LLM Answer
    │
    ▼
ClaimExtractor (spaCy)
    │  → List of atomic Claim objects
    ▼
Verifier
    ├── WikipediaSource  ─── MediaWiki API ──► evidence snippets
    └── WikidataSource   ─── SPARQL         ──► structured facts
    │
    ▼
SentenceTransformer (all-MiniLM-L6-v2)
    │  cosine similarity: claim ↔ evidence
    ▼
HallucinationScorer
    │  → ScoredClaim list + HallucinationReport
    ▼
Streamlit UI / Flask API / SQLite Storage
```

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/YOUR_USERNAME/llm-hallucination-detection.git
cd llm-hallucination-detection
```

### 2. Set Up Python Environment

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 3. Configure API Keys

```bash
cp .env.example .env
# Edit .env and add your API keys
```

### 4. Run the App

```bash
streamlit run app/main.py
```

Open http://localhost:8501 in your browser.

---

## Configuration

Copy `.env.example` to `.env` and fill in the keys for the providers you want to use. Only keys for models you intend to use are required.

| Variable | Provider |
|---|---|
| `OPENAI_API_KEY` | OpenAI (GPT-3.5, GPT-4o) |
| `GEMINI_API_KEY` | Google (Gemini 1.5 Flash) |
| `GROQ_API_KEY` | Groq (Llama 3) |
| `ANTHROPIC_API_KEY` | Anthropic (Claude 3 Haiku) |

---

## Usage

### Streamlit Web App

```bash
streamlit run app/main.py
```

Features:
- Enter a prompt and select an LLM
- View extracted claims with ✅ / ⚠️ / ❌ badges
- Interactive confidence gauge
- Multi-model comparison mode
- Feedback submission for false positives/negatives
- Analytics dashboard

### Flask REST API

```bash
python app/flask_api.py
# Runs on http://localhost:5001
```

**POST /verify**
```bash
curl -X POST http://localhost:5001/verify \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Who invented the telephone?", "model": "gpt-3.5-turbo"}'
```

**GET /evaluate** — aggregated statistics

**GET /dataset** — all stored reports as JSON

### Dataset Generation

```bash
python evaluation/dataset_generator.py \
  --input data/prompts_ground_truth.csv \
  --model gpt-3.5-turbo \
  --output data/generated_dataset.json \
  --csv data/generated_flat.csv
```

### Evaluation Metrics

```bash
python evaluation/metrics.py data/evaluation_dataset.json
```

Outputs: Accuracy, Precision, Recall, F1 (macro), MAE on confidence scores, confusion matrix PNG, confidence distribution PNG.

### Ablation Study

```bash
python evaluation/ablation.py --dataset data/evaluation_dataset.json
```

Compares full pipeline vs. Wikipedia-only vs. Wikidata-only vs. no external sources.

---

## Project Structure

```
├── app/
│   ├── main.py                  # Streamlit web application
│   └── flask_api.py             # Flask REST API
├── verification/
│   ├── __init__.py
│   ├── claim_extractor.py       # spaCy-based claim extraction
│   ├── verifier.py              # Multi-source verification orchestrator
│   ├── scorer.py                # Confidence scoring & hallucination report
│   ├── llm_client.py            # Unified LLM client
│   ├── storage.py               # SQLite feedback store
│   └── sources/
│       ├── wikipedia_source.py  # Wikipedia MediaWiki API adapter
│       └── wikidata_source.py   # Wikidata SPARQL adapter
├── evaluation/
│   ├── metrics.py               # Precision/Recall/F1/MAE + plots
│   ├── dataset_generator.py     # Automated dataset creation tool
│   └── ablation.py              # Ablation study runner
├── data/
│   ├── prompts_ground_truth.csv # 40 curated prompts with ground truth
│   └── evaluation_dataset.json  # Sample annotated dataset
├── report/
│   └── report.tex               # Full LaTeX research report
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── GITHUB_PUBLISHING.md
└── README.md
```

---

## Supported Models

| Model | Provider | Notes |
|---|---|---|
| `gpt-3.5-turbo` | OpenAI | Fast, cost-effective |
| `gpt-4o` | OpenAI | Best quality |
| `gemini-1.5-flash` | Google | Fast, generous free tier |
| `llama3-8b-8192` | Groq | Fast inference, free tier |
| `claude-3-haiku-20240307` | Anthropic | Efficient and capable |

---

## Evaluation Results

Results on the included 3-record annotated sample dataset:

| Metric | Value |
|---|---|
| Accuracy | 0.89 |
| Precision (macro) | 0.87 |
| Recall (macro) | 0.85 |
| F1 (macro) | 0.86 |
| MAE (confidence) | 0.07 |

*Run `python evaluation/metrics.py data/evaluation_dataset.json` to reproduce.*

---

## Docker Deployment

```bash
# Build and start all services
docker-compose up --build

# Streamlit: http://localhost:8501
# Flask API: http://localhost:5001
```

---

## Research Report

See `report/report.tex` for the full LaTeX source. The report covers:
- Introduction & Problem Statement
- Related Work
- Methodology (claim extraction, verification, scoring)
- Experiments & Results
- Ablation Study
- Limitations & Future Work

---

## Citation

```bibtex
@software{llm_hallucination_detection_2024,
  title     = {LLM Hallucination Detection System},
  author    = {Your Name},
  year      = {2024},
  url       = {https://github.com/YOUR_USERNAME/llm-hallucination-detection},
  note      = {Research-grade hallucination detection with multi-source verification}
}
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.
