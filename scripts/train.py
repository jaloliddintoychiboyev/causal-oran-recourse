"""Training entry point.

Usage:
    python scripts/train.py --config configs/default.yaml --seed 1
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the causal O-RAN recourse framework.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    with args.config.open("r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)
    config["experiment"]["seed"] = args.seed

    # TODO: Instantiate ActuationGapModel, discover DSCM, fit counterfactual
    # outcome heads, and persist checkpoints under runs/<experiment_name>.
    print(f"Loaded config: {args.config}")
    print(f"Seed: {args.seed}")
    print("Training pipeline stub. Fill in during the experimental phase.")


if __name__ == "__main__":
    main()
