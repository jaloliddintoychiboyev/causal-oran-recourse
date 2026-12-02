"""Step 1 - Describe the raw dataset.

Prints the counts reported in the paper's Dataset section: how many traces and
samples exist, how much is missing, and how often the downlink is already slow.

Usage:  python src/explore.py
"""
import argparse
import glob
import os

import pandas as pd

from config import DATA_DIR, THRESHOLD_KBPS

NUMERIC = ["Speed", "RSRP", "RSRQ", "SNR", "CQI", "RSSI",
           "DL_bitrate", "UL_bitrate", "NRxRSRP", "NRxRSRQ", "ServingCell_Distance"]


def load_all(data_dir):
    """Read every trace CSV into one frame, tagging mobility type and trace name."""
    paths = sorted(glob.glob(os.path.join(data_dir, "Dataset", "*", "*.csv")))
    if not paths:
        raise SystemExit(
            f"No CSV files under {data_dir}/Dataset/. See the README for how to "
            "download the dataset."
        )
    frames = []
    for path in paths:
        df = pd.read_csv(path, na_values=["-", ""], low_memory=False)
        df["mobility"] = path.split(os.sep)[-2]
        df["trace"] = os.path.basename(path)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def main(data_dir):
    d = load_all(data_dir)
    for col in NUMERIC:
        d[col] = pd.to_numeric(d[col], errors="coerce")

    print(f"Traces: {d.trace.nunique()}    samples: {len(d):,}")
    print("\nPer mobility type:")
    print(d.groupby("mobility").agg(traces=("trace", "nunique"), samples=("trace", "size")))

    print("\nNetwork mode (the phone falls back to 3G often):")
    print(d.NetworkMode.value_counts().to_string())

    print("\nMissing values (%):")
    print((d.isna().mean() * 100).round(1).to_string())

    print("\nDownlink throughput while downloading, by mobility type (kbps):")
    downloading = d[d.State == "D"]
    print(downloading.groupby("mobility").DL_bitrate
          .describe(percentiles=[.1, .25, .5]).round(0).to_string())

    share = (downloading.DL_bitrate < THRESHOLD_KBPS).mean()
    print(f"\nShare of downloading seconds below {THRESHOLD_KBPS} kbps: {share:.1%}")

    # A handover is a change of serving cell within the same trace.
    d["handover"] = d.groupby("trace").CellID.transform(
        lambda s: (s != s.shift()) & s.shift().notna())
    per_trace = d.groupby("trace").handover.sum()
    print(f"\nHandovers: {int(per_trace.sum()):,} total, "
          f"median {per_trace.median():.0f} per trace")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default=str(DATA_DIR), help="folder containing Dataset/")
    main(p.parse_args().data)
