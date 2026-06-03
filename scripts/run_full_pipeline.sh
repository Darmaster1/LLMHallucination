#!/usr/bin/env bash
# Run the complete pipeline: generate dataset -> compute metrics -> ablation
set -euo pipefail

echo "=== LLM Hallucination Detection - Full Pipeline ==="

echo "[1/3] Generating dataset..."
python evaluation/dataset_generator.py \
  --input data/prompts_ground_truth.csv \
  --model gpt-3.5-turbo \
  --output data/generated_dataset.json \
  --csv data/generated_flat.csv

echo "[2/3] Computing metrics..."
python evaluation/metrics.py data/evaluation_dataset.json

echo "[3/3] Running ablation study..."
python evaluation/ablation.py --dataset data/evaluation_dataset.json

echo "Done! Outputs in data/"
