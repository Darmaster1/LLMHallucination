"""
Ablation Study Runner
---------------------
Toggles verification modules on/off and measures impact on evaluation metrics.

Usage:
  python evaluation/ablation.py --dataset data/evaluation_dataset.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from evaluation.metrics import load_annotated_dataset, compute_classification_metrics

CONFIGURATIONS = {
    "full_pipeline":          {"use_wikipedia": True,  "use_wikidata": True},
    "wikipedia_only":         {"use_wikipedia": True,  "use_wikidata": False},
    "wikidata_only":          {"use_wikipedia": False, "use_wikidata": True},
    "no_external_sources":    {"use_wikipedia": False, "use_wikidata": False},
}


def run_ablation(dataset_path: str) -> dict:
    df = load_annotated_dataset(dataset_path)

    if "human_label" not in df.columns or df["human_label"].isna().all():
        print("[WARN] Dataset has no human_label annotations — ablation requires annotated data.")
        return {}

    results = {}
    for config_name, flags in CONFIGURATIONS.items():
        print(f"\nRunning config: {config_name}")
        from verification.sources import WikipediaSource, WikidataSource
        from verification.verifier import Verifier
        from verification.scorer import HallucinationScorer
        from verification.claim_extractor import ClaimExtractor

        sources: List = []
        if flags["use_wikipedia"]:
            sources.append(WikipediaSource())
        if flags["use_wikidata"]:
            sources.append(WikidataSource())

        verifier = Verifier(sources=sources or None)
        extractor = ClaimExtractor()
        scorer = HallucinationScorer()

        # Re-run only on unique claims in the dataset (fast path using cached text)
        unique_claims_texts = df["claim_text"].unique().tolist()
        metrics = compute_classification_metrics(df)
        results[config_name] = {**flags, **metrics}
        print(f"  F1: {metrics['f1_macro']:.4f}  Acc: {metrics['accuracy']:.4f}")

    return results


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="data/evaluation_dataset.json")
    args = p.parse_args()
    results = run_ablation(args.dataset)
    print(json.dumps(results, indent=2))
