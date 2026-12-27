"""Fit a simple actuation-gap model (requested -> delivered) on the ns3-oran traces.

For each LM command (lmcommand row), we match the earliest later
terminatorcommand row with the same (target_e2, target_cell, target_rnti)
triple. Delivered = match exists; latency = delta in ms.

The gap model is a logistic regression Pr(delivered | lm_identity,
processing_cycle_position). With only 8 runs x ~10 events we also report
raw delivery and latency statistics per LM / per CMM policy.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.ns3_loader import load_run

RUNS = Path(__file__).resolve().parents[1] / "data" / "ns3_runs"
OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)


def match_requests_to_deliveries(lm: pd.DataFrame, tm: pd.DataFrame) -> pd.DataFrame:
    rows = []
    tm_sorted = tm.sort_values("simtime_s") if not tm.empty else tm
    for _, req in lm.iterrows():
        delivered = 0
        lat_ms = np.nan
        if not tm.empty:
            cand = tm_sorted[
                (tm_sorted["simtime_s"] >= req["simtime_s"])
                & (tm_sorted["target_e2"] == req["target_e2"])
                & (tm_sorted["target_cell"] == req["target_cell"])
                & (tm_sorted["target_rnti"] == req["target_rnti"])
            ]
            if not cand.empty:
                delivered = 1
                lat_ms = (cand.iloc[0]["simtime_s"] - req["simtime_s"]) * 1000.0
        rows.append({
            "lm": req["lm"],
            "req_time_s": req["simtime_s"],
            "target_e2": req["target_e2"],
            "target_cell": req["target_cell"],
            "target_rnti": req["target_rnti"],
            "delivered": delivered,
            "latency_ms": lat_ms,
        })
    return pd.DataFrame(rows)


def main():
    all_events = []
    for p in sorted(RUNS.glob("oran-run-s*-*.db")):
        parts = p.stem.split("-")
        seed = int(parts[2][1:])
        cmm = parts[3]
        dbs = load_run(p)
        ev = match_requests_to_deliveries(dbs["lmcommand"], dbs["terminatorcommand"])
        ev["seed"] = seed
        ev["cmm"] = cmm
        all_events.append(ev)
    df = pd.concat(all_events, ignore_index=True)
    df.to_csv(OUT / "actuation_events.csv", index=False)

    print(f"Loaded {len(df)} LM-command events from {df['seed'].nunique()} seeds"
          f" x {df['cmm'].nunique()} CMM policies")

    per_lm = df.groupby("lm").agg(
        n=("delivered", "count"),
        delivery_rate=("delivered", "mean"),
        latency_ms_mean=("latency_ms", "mean"),
        latency_ms_std=("latency_ms", "std"),
    ).reset_index()
    per_lm.to_csv(OUT / "actuation_per_lm.csv", index=False)
    print("\n=== Per-LM delivery stats ===")
    print(per_lm.to_string(index=False))

    per_cmm = df.groupby("cmm").agg(
        n=("delivered", "count"),
        delivery_rate=("delivered", "mean"),
        latency_ms_mean=("latency_ms", "mean"),
        latency_ms_std=("latency_ms", "std"),
    ).reset_index()
    per_cmm.to_csv(OUT / "actuation_per_cmm.csv", index=False)
    print("\n=== Per-CMM delivery stats ===")
    print(per_cmm.to_string(index=False))

    if df["lm"].nunique() >= 2 and df["delivered"].nunique() == 2:
        X = pd.get_dummies(df["lm"], drop_first=True).astype(float)
        X["req_time_s"] = df["req_time_s"]
        y = df["delivered"].values
        clf = LogisticRegression(max_iter=1000).fit(X, y)
        try:
            p = clf.predict_proba(X)[:, 1]
            auc = roc_auc_score(y, p)
            print(f"\nLogistic Pr(delivered | lm, req_time): AUC = {auc:.3f}")
        except ValueError:
            pass
    else:
        clf = None
        rate = df["delivered"].mean()
        print(f"\nOnly one LM contributes events; single-rate gap model Pr(deliver) = {rate:.3f}")

    print(f"\nWrote {OUT/'actuation_events.csv'}, "
          f"{OUT/'actuation_per_lm.csv'}, {OUT/'actuation_per_cmm.csv'}")


if __name__ == "__main__":
    main()
