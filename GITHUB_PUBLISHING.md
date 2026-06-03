# GitHub Publishing Steps

Follow these steps to publish the LLM Hallucination Detection System to GitHub.

---

## 1. Prerequisites

- Git installed: https://git-scm.com/downloads
- GitHub account: https://github.com
- GitHub CLI (optional but recommended): https://cli.github.com

---

## 2. Create a GitHub Repository

### Option A — via GitHub website
1. Go to https://github.com/new
2. Fill in:
   - **Repository name**: `llm-hallucination-detection`
   - **Description**: `Research-grade LLM hallucination detection system with multi-source verification and evaluation framework`
   - **Visibility**: Public (for research/portfolio) or Private
   - Do NOT initialize with README (you already have one)
3. Click **Create repository**
4. Copy the remote URL shown (e.g. `https://github.com/YOUR_USERNAME/llm-hallucination-detection.git`)

### Option B — via GitHub CLI
```
gh repo create llm-hallucination-detection \
  --public \
  --description "Research-grade LLM hallucination detection system" \
  --clone=false
```

---

## 3. Initialize Git and Push

Open a terminal in the project root directory, then run:

```
git init
git branch -M main
git add .
git commit -m "Initial commit: LLM Hallucination Detection System v1.0"
git remote add origin https://github.com/YOUR_USERNAME/llm-hallucination-detection.git
git push -u origin main
```

---

## 4. Create .gitignore Before Pushing

Save the following as `.gitignore` in the project root:

```
.env
*.env
__pycache__/
*.pyc
*.pyo
.Python
*.egg-info/
dist/
build/
venv/
.venv/
env/
data/feedback.db
data/generated_dataset.json
data/*.png
.vscode/
.idea/
.DS_Store
Thumbs.db
```

Then stage it before your first commit:
```
git add .gitignore
```

---

## 5. Add API Keys as GitHub Secrets (for CI/CD)

If you plan to use GitHub Actions:

1. Go to your repository on GitHub
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret** for each key:
   - `OPENAI_API_KEY`
   - `GEMINI_API_KEY`
   - `GROQ_API_KEY`
   - `ANTHROPIC_API_KEY`

---

## 6. Add Repository Metadata on GitHub

After pushing, visit your repository page and add:
- **Topics/Tags**: `nlp`, `llm`, `hallucination-detection`, `fact-checking`, `streamlit`, `openai`, `research`
- **Description**: already set from step 2
- **Website**: your deployed URL (if applicable)

---

## 7. Deploy for Live Demo (Optional)

### Option A — Hugging Face Spaces (free, recommended)
1. Go to https://huggingface.co/new-space
2. Choose **Streamlit** as the SDK
3. Connect your GitHub repository OR upload the files
4. Add secrets in Space Settings → Repository Secrets
5. Your app will be live at:
   `https://huggingface.co/spaces/YOUR_USERNAME/llm-hallucination-detection`

### Option B — Google Cloud Run
```
gcloud builds submit --tag gcr.io/YOUR_PROJECT/hallucination-detector
gcloud run deploy hallucination-detector \
  --image gcr.io/YOUR_PROJECT/hallucination-detector \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars OPENAI_API_KEY=your_key
```

### Option C — Railway.app (easiest)
1. Go to https://railway.app
2. Click **Deploy from GitHub Repo**
3. Select your repository
4. Add environment variables in the dashboard
5. Railway auto-detects the Dockerfile and deploys

---

## 8. Recommended Repository Structure

```
llm-hallucination-detection/
├── README.md
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── app/
│   ├── main.py            (Streamlit web app)
│   └── flask_api.py       (REST API)
├── verification/
│   ├── claim_extractor.py
│   ├── verifier.py
│   ├── scorer.py
│   ├── llm_client.py
│   ├── storage.py
│   └── sources/
│       ├── wikipedia_source.py
│       └── wikidata_source.py
├── evaluation/
│   ├── metrics.py
│   ├── dataset_generator.py
│   └── ablation.py
├── data/
│   ├── prompts_ground_truth.csv
│   └── evaluation_dataset.json
└── report/
    ├── report.tex
    └── report.pdf
```

---

## 9. BibTeX Citation

Add this BibTeX entry to any paper that uses this system:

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

## 10. Keeping the Repository Up to Date

```
git checkout -b feature/add-new-source
git add .
git commit -m "feat: add news API source for verification"
git push origin feature/add-new-source
```

Then open a Pull Request on GitHub, merge it, and sync main:

```
git checkout main
git pull origin main
```
