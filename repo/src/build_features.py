"""Step 2 - Turn raw per-second measurements into a labelled supervised dataset.

For every second the phone is downloading over LTE, this builds:
  * features  - what the last WINDOW_S seconds of radio KPIs looked like
  * label     - whether downlink drops below THRESHOLD_KBPS for at least
                MIN_RUN_S consecutive seconds within the next HORIZON_S seconds

Two rules keep the task honest:
  1. No feature ever looks into the future (otherwise the model cheats).
  2. Only moments that are currently healthy are kept, so the model predicts the
     *onset* of degradation rather than restating that a slow user is slow.

Usage:  python src/build_features.py
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

from config import (DATA_DIR, FEATURES_FILE, HORIZON_S, MIN_RUN_S, OPERATORS,
                    RSRP_VALID_RANGE, THRESHOLD_KBPS, WINDOW_S)

KPIS = ["RSRP", "RSRQ", "SNR", "CQI"]
NUMERIC = ["Speed", "RSRP", "RSRQ", "SNR", "CQI", "DL_bitrate", "UL_bitrate"]


def valid_rows(df):
    """LTE, actively downloading, on a known operator, with usable KPI readings."""
    lo, hi = RSRP_VALID_RANGE
    return (
        (df.NetworkMode == "LTE")
        & (df.State == "D")
        & df.Operatorname.isin(OPERATORS)
        & df.RSRP.between(lo, hi)
        & df[["RSRQ", "SNR", "CQI"]].notna().all(axis=1)
    )


def label_segment(dl, horizon, min_run, threshold):
    """1 if a run of >= min_run consecutive sub-threshold seconds starts within horizon."""
    low = (dl < threshold).astype(int)
    # length of the current run of low seconds, at each position
    run_len = low.groupby((low != low.shift()).cumsum()).cumsum() * low
    future = pd.concat([run_len.shift(-i) for i in range(1, horizon + 1)], axis=1)
    return (future.max(axis=1) >= min_run).astype(float)


def features_for_segment(seg):
    """Rolling features for one unbroken stretch of valid samples."""
    seg = seg.reset_index(drop=True)
    f = pd.DataFrame(index=seg.index)

    for kpi in KPIS:
        f[kpi] = seg[kpi]
        f[f"{kpi}_mean{WINDOW_S}"] = seg[kpi].rolling(WINDOW_S).mean()
        f[f"{kpi}_min{WINDOW_S}"] = seg[kpi].rolling(WINDOW_S).min()
        f[f"{kpi}_std{WINDOW_S}"] = seg[kpi].rolling(WINDOW_S).std()
        f[f"{kpi}_delta{WINDOW_S}"] = seg[kpi] - seg[kpi].shift(WINDOW_S - 1)

    f["speed"] = seg.Speed
    f["ho_last10"] = seg.ho.astype(int).rolling(10, min_periods=1).sum()
    last_ho = seg.index.to_series().where(seg.ho).ffill()
    f["sec_since_ho"] = (seg.index.to_series() - last_ho).fillna(999).clip(upper=999)

    f["DL"] = seg.DL_bitrate
    f[f"DL_mean{WINDOW_S}"] = seg.DL_bitrate.rolling(WINDOW_S).mean()
    f[f"DL_min{WINDOW_S}"] = seg.DL_bitrate.rolling(WINDOW_S).min()
    f[f"UL_mean{WINDOW_S}"] = seg.UL_bitrate.rolling(WINDOW_S).mean()

    f["y"] = label_segment(seg.DL_bitrate, HORIZON_S, MIN_RUN_S, THRESHOLD_KBPS)
    f.loc[seg.index[-HORIZON_S:], "y"] = np.nan   # no complete future -> unusable

    # "healthy right now": the whole look-back window was above threshold
    f["cur_ok"] = seg.DL_bitrate.rolling(WINDOW_S).min() >= THRESHOLD_KBPS

    f["mobility"], f["operator"], f["trace"] = seg.mobility, seg.Operatorname, seg.trace
    return f


def main(data_dir, out_file):
    paths = sorted(glob.glob(os.path.join(data_dir, "Dataset", "*", "*.csv")))
    if not paths:
        raise SystemExit(f"No CSV files under {data_dir}/Dataset/. See the README.")

    pieces = []
    for path in paths:
        df = pd.read_csv(path, na_values=["-", ""], low_memory=False)
        for col in NUMERIC:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df["mobility"] = path.split(os.sep)[-2]
        df["trace"] = os.path.basename(path)

        ok = valid_rows(df)
        # A segment is an unbroken run of valid samples. Any invalid row (3G,
        # idle, bad RSRP) ends the segment, so rolling windows never span a gap.
        df["segment"] = (~ok).cumsum()
        df = df[ok].copy()
        df["ho"] = (df.CellID != df.CellID.shift()) & (df.segment == df.segment.shift())

        for _, seg in df.groupby("segment"):
            if len(seg) >= WINDOW_S + HORIZON_S:
                pieces.append(features_for_segment(seg))

    all_rows = pd.concat(pieces, ignore_index=True).dropna(
        subset=["y", f"RSRP_mean{WINDOW_S}", f"DL_mean{WINDOW_S}"])
    all_rows["y"] = all_rows.y.astype(int)
    print(f"Labelled samples (all):   {len(all_rows):,}   positive rate {all_rows.y.mean():.3f}")

    onset = all_rows[all_rows.cur_ok].drop(columns="cur_ok").reset_index(drop=True)
    print(f"Onset samples (healthy):  {len(onset):,}   positive rate {onset.y.mean():.3f}"
          f"   traces {onset.trace.nunique()}")
    print("\nPositive rate by mobility type:")
    print(onset.groupby("mobility").y.agg(["size", "mean"]).round(3).to_string())

    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    onset.to_pickle(out_file)
    print(f"\nWrote {out_file}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default=str(DATA_DIR))
    p.add_argument("--out", default=str(FEATURES_FILE))
    a = p.parse_args()
    main(a.data, a.out)
