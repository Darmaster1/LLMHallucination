"""
Automated Dataset Generation Tool
-----------------------------------
Takes a CSV of prompts + ground-truth facts, queries the LLM,
runs the verification pipeline, and logs all results to JSON/CSV.

Usage:
  python evaluation/dataset_generator.py \
      --input data/prompts_ground_truth.csv \
      --model gpt-3.5-turbo \
      --output data/generated_dataset.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from tqdm import tqdm

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from verification.claim_extractor import ClaimExtractor
from verification.verifier import Verifier
from verification.scorer import HallucinationScorer
from verification.llm_client import LLMClient


def generate_dataset(
    input_csv: str,
    model: str,
    output_json: str,
    output_csv: str | None = None,
) -> None:
    df = pd.read_csv(input_csv)
    required = {"prompt", "ground_truth"}
    if not required.issubset(df.columns):
        raise ValueError(f"CSV must have columns: {required}")

    extractor = ClaimExtractor()
    verifier  = Verifier()
    scorer    = HallucinationScorer()
    llm       = LLMClient()

    records = []
    flat_rows = []

    for _, row in tqdm(df.iterrows(), total=len(df), desc="Processing prompts"):
        prompt = str(row["prompt"])
        ground_truth = str(row["ground_truth"])

        try:
            answer  = llm.generate(prompt, model)
            claims  = extractor.extract(answer)
            results = verifier.verify_claims(claims)
            report  = scorer.score(prompt, answer, model, results)
        except Exception as exc:
            print(f"[WARN] Skipping prompt due to error: {exc}")
            continue

        record = {
            "prompt": prompt,
            "ground_truth": ground_truth,
            "model": model,
            "llm_answer": answer,
            "overall_score": report.overall_score,
            "risk_level": report.risk_level,
            "claims": [
                {
                    "text": c.text,
                    "claim_type": c.claim_type,
                    "predicted_label": c.badge,
                    "confidence": c.confidence,
                    "human_label": None,   # to be filled by annotators
                    "true_confidence": None,
                    "explanation": c.explanation,
                }
                for c in report.scored_claims
            ],
        }
        records.append(record)

        for c in report.scored_claims:
            flat_rows.append(
                {
                    "prompt": prompt,
                    "model": model,
                    "claim_text": c.text,
                    "claim_type": c.claim_type,
                    "predicted_label": c.badge,
                    "confidence": c.confidence,
                    "overall_score": report.overall_score,
                }
            )

    Path(output_json).parent.mkdir(parents=True, exist_ok=True)
    with open(output_json, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Saved {len(records)} records → {output_json}")

    if output_csv:
        pd.DataFrame(flat_rows).to_csv(output_csv, index=False)
        print(f"Saved flat CSV → {output_csv}")


def _parse_args():
    p = argparse.ArgumentParser(description="Dataset generation tool")
    p.add_argument("--input",  required=True, help="Input CSV with prompt,ground_truth columns")
    p.add_argument("--model",  default="gpt-3.5-turbo", help="LLM model to use")
    p.add_argument("--output", required=True, help="Output JSON path")
    p.add_argument("--csv",    default=None,  help="Optional flat CSV output path")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    generate_dataset(args.input, args.model, args.output, args.csv)
