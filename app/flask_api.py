"""
Flask REST API
--------------
Exposes /verify, /evaluate, /dataset endpoints for programmatic access.
Run with: python app/flask_api.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from flask import Flask, request, jsonify
from flask_cors import CORS

from verification.claim_extractor import ClaimExtractor
from verification.verifier import Verifier
from verification.scorer import HallucinationScorer
from verification.llm_client import LLMClient
from verification.storage import get_all_reports, get_feedback_stats, init_db, save_report

app = Flask(__name__)
CORS(app)

_extractor = ClaimExtractor()
_verifier  = Verifier()
_scorer    = HallucinationScorer()
_llm       = LLMClient()


@app.route("/healthz")
def health():
    return jsonify({"status": "ok"})


@app.route("/verify", methods=["POST"])
def verify():
    """
    POST /verify
    Body: { "prompt": "...", "model": "gpt-3.5-turbo" }
    Returns full hallucination report as JSON.
    """
    data = request.get_json(force=True)
    prompt = data.get("prompt", "").strip()
    model  = data.get("model", "gpt-3.5-turbo")

    if not prompt:
        return jsonify({"error": "prompt is required"}), 400

    answer  = _llm.generate(prompt, model)
    claims  = _extractor.extract(answer)
    results = _verifier.verify_claims(claims)
    report  = _scorer.score(prompt, answer, model, results)
    rid     = save_report(report)

    return jsonify({
        "report_id": rid,
        "model": model,
        "overall_score": report.overall_score,
        "risk_level": report.risk_level,
        "num_claims": report.num_claims,
        "num_verified": report.num_verified,
        "num_uncertain": report.num_uncertain,
        "num_hallucinated": report.num_hallucinated,
        "llm_answer": report.llm_answer,
        "claims": [
            {
                "text": c.text,
                "badge": c.badge,
                "confidence": c.confidence,
                "claim_type": c.claim_type,
                "explanation": c.explanation,
                "evidence_snippets": c.evidence_snippets,
                "evidence_urls": c.evidence_urls,
            }
            for c in report.scored_claims
        ],
    })


@app.route("/evaluate", methods=["GET"])
def evaluate():
    """GET /evaluate — return aggregated statistics."""
    return jsonify(get_feedback_stats())


@app.route("/dataset", methods=["GET"])
def dataset():
    """GET /dataset — return stored reports as a JSON dataset."""
    limit = int(request.args.get("limit", 100))
    reports = get_all_reports(limit)
    return jsonify({"count": len(reports), "reports": reports})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5001, debug=False)
