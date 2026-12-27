"""Aggregate metrics from the 8-run ns3-oran sweep into §5 tables."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.ns3_loader import load_all

RUNS = Path(__file__).resolve().parents[1] / "data" / "ns3_runs"
OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)


def main():
    df = load_all(RUNS)
    if df.empty:
        print("No runs found")
        return
    df.to_csv(OUT / "ns3_per_run.csv", index=False)
    print("=== Per run ===")
    print(df.to_string(index=False))

    agg = df.groupby("cmm").agg(
        n_runs=("seed", "count"),
        lm_req_mean=("n_lm_requests", "mean"),
        lm_req_std=("n_lm_requests", "std"),
        delivered_mean=("n_terminator_delivered", "mean"),
        delivered_std=("n_terminator_delivered", "std"),
        delivery_frac_mean=("delivery_fraction", "mean"),
        actuation_lat_ms_mean=("mean_actuation_latency_ms", "mean"),
        conflicts_mean=("n_conflicts", "mean"),
        conflicts_std=("n_conflicts", "std"),
        ho_events_mean=("n_handover_events", "mean"),
        distance_req_mean=("distance_lm_requests", "mean"),
        rsrp_req_mean=("rsrp_lm_requests", "mean"),
    ).reset_index()
    agg.to_csv(OUT / "ns3_summary.csv", index=False)
    print("\n=== By CMM policy (mean over 4 seeds) ===")
    print(agg.to_string(index=False))

    print(f"\nWrote {OUT/'ns3_per_run.csv'} and {OUT/'ns3_summary.csv'}")


if __name__ == "__main__":
    main()
