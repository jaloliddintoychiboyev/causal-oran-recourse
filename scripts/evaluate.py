"""Evaluation entry point.

Usage:
    python scripts/evaluate.py --config configs/default.yaml --seed 1
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate the causal O-RAN recourse framework.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    with args.config.open("r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)
    config["experiment"]["seed"] = args.seed

    # TODO: Load the trained checkpoint, run the integer PRB recourse
    # solver over an interventional test corpus, and dump metrics to a
    # seeded JSON report under runs/<experiment_name>/seed_<N>/metrics.json.
    print(f"Loaded config: {args.config}")
    print(f"Seed: {args.seed}")
    print("Evaluation pipeline stub. Fill in during the experimental phase.")


if __name__ == "__main__":
    main()
