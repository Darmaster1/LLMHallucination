"""
Evaluation Metrics
------------------
Computes Precision, Recall, Accuracy, F1, Confusion Matrix,
Mean Absolute Error on confidence scores, and generates plots.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    accuracy_score, confusion_matrix, classification_report,
    mean_absolute_error,
)


LABEL_MAP = {"VERIFIED": 0, "UNCERTAIN": 1, "HALLUCINATION": 2}
LABEL_NAMES = ["VERIFIED", "UNCERTAIN", "HALLUCINATION"]


def load_annotated_dataset(path: str | Path) -> pd.DataFrame:
    """Load a JSON evaluation dataset.
    Expected schema per record:
      { prompt, llm_answer, claims: [{text, human_label, predicted_label, confidence}] }
    """
    with open(path) as f:
        data = json.load(f)

    rows = []
    for record in data:
        for claim in record.get("claims", []):
            rows.append(
                {
                    "prompt": record.get("prompt", ""),
                    "model": record.get("model", ""),
                    "claim_text": claim.get("text", ""),
                    "human_label": claim.get("human_label", "UNCERTAIN"),
                    "predicted_label": claim.get("predicted_label", "UNCERTAIN"),
                    "confidence": float(claim.get("confidence", 0.5)),
                    "true_confidence": float(claim.get("true_confidence", 0.5)),
                }
            )
    return pd.DataFrame(rows)


def compute_classification_metrics(df: pd.DataFrame) -> dict:
    """Return a metrics dict from a DataFrame with human_label + predicted_label columns."""
    y_true = [LABEL_MAP.get(l, 1) for l in df["human_label"]]
    y_pred = [LABEL_MAP.get(l, 1) for l in df["predicted_label"]]

    report = classification_report(
        y_true, y_pred, target_names=LABEL_NAMES, output_dict=True, zero_division=0
    )

    return {
        "accuracy":      round(accuracy_score(y_true, y_pred), 4),
        "precision_macro": round(precision_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "recall_macro":  round(recall_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "f1_macro":      round(f1_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "mae_confidence": round(mean_absolute_error(df["true_confidence"], df["confidence"]), 4),
        "per_class": report,
    }


def plot_confusion_matrix(df: pd.DataFrame, save_path: str | Path | None = None):
    y_true = [LABEL_MAP.get(l, 1) for l in df["human_label"]]
    y_pred = [LABEL_MAP.get(l, 1) for l in df["predicted_label"]]
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2])

    fig, ax = plt.subplots(figsize=(7, 5))
    sns.heatmap(
        cm, annot=True, fmt="d", cmap="Blues",
        xticklabels=LABEL_NAMES, yticklabels=LABEL_NAMES, ax=ax
    )
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title("Claim Verification Confusion Matrix")
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"Saved confusion matrix → {save_path}")
    else:
        plt.show()
    plt.close()


def plot_confidence_distribution(df: pd.DataFrame, save_path: str | Path | None = None):
    fig, ax = plt.subplots(figsize=(8, 4))
    for label, color in zip(LABEL_NAMES, ["#2ecc71", "#f39c12", "#e74c3c"]):
        subset = df[df["predicted_label"] == label]["confidence"]
        if len(subset):
            ax.hist(subset, bins=20, alpha=0.6, label=label, color=color)
    ax.set_xlabel("Confidence Score")
    ax.set_ylabel("Count")
    ax.set_title("Confidence Score Distribution by Verdict")
    ax.legend()
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150)
    else:
        plt.show()
    plt.close()


if __name__ == "__main__":
    import sys
    dataset_path = sys.argv[1] if len(sys.argv) > 1 else "data/evaluation_dataset.json"
    df = load_annotated_dataset(dataset_path)
    metrics = compute_classification_metrics(df)
    print(json.dumps(metrics, indent=2))
    plot_confusion_matrix(df, save_path="data/confusion_matrix.png")
    plot_confidence_distribution(df, save_path="data/confidence_dist.png")
