"""Loader for ns3-oran SQLite traces produced by the two-xApp conflict scenario."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

_HO_RE = re.compile(
    rb"TargetE2NodeId = (\d+); TargetCellId = (\d+); TargetRnti = (\d+)"
)
NS_PER_S = 1_000_000_000


def _parse_cmd(blob: bytes) -> tuple[int | None, int | None, int | None]:
    m = _HO_RE.search(blob if isinstance(blob, (bytes, bytearray)) else str(blob).encode())
    if not m:
        return None, None, None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def _decode_text(x) -> str:
    if isinstance(x, (bytes, bytearray)):
        return x.decode("ascii", "replace")
    return "" if x is None else str(x)


def load_run(db_path: str | Path) -> dict[str, pd.DataFrame]:
    """Load one ns3-oran SQLite trace into a dict of DataFrames.

    Columns in every returned DF:
      - all keep `simtime_s` (float seconds).
      - handover-bearing tables add `target_e2`, `target_cell`, `target_rnti`.
    """
    db_path = Path(db_path)
    con = sqlite3.connect(str(db_path))
    con.text_factory = bytes
    cur = con.cursor()

    def _q(sql):
        return cur.execute(sql).fetchall()

    # lmcommand: who issued what
    rows = _q("SELECT entryid, lmname, simulationtime, cmdname FROM lmcommand")
    lm = []
    for eid, lmname, t_ns, blob in rows:
        e2, cell, rnti = _parse_cmd(blob)
        lm.append({
            "entry": eid, "lm": _decode_text(lmname), "simtime_s": t_ns / NS_PER_S,
            "target_e2": e2, "target_cell": cell, "target_rnti": rnti,
        })
    df_lm = pd.DataFrame(lm)

    # terminatorcommand: delivered actuation
    rows = _q("SELECT entryid, targetid, simulationtime, cmdname FROM terminatorcommand")
    tm = []
    for eid, targetid, t_ns, blob in rows:
        e2, cell, rnti = _parse_cmd(blob)
        tm.append({
            "entry": eid, "target_node": targetid, "simtime_s": t_ns / NS_PER_S,
            "target_e2": e2, "target_cell": cell, "target_rnti": rnti,
        })
    df_tm = pd.DataFrame(tm)

    rows = _q("SELECT entryid, cmmname, simulationtime, description FROM cmmaction")
    df_cmm = pd.DataFrame([
        {"entry": eid, "cmm": _decode_text(nm), "simtime_s": t_ns / NS_PER_S,
         "description": _decode_text(desc)}
        for eid, nm, t_ns, desc in rows
    ])

    rows = _q("SELECT entryid, nodeid, x, y, z, simulationtime FROM nodelocation")
    df_loc = pd.DataFrame(rows, columns=["entry", "node", "x", "y", "z", "t_ns"])
    if not df_loc.empty:
        df_loc["simtime_s"] = df_loc["t_ns"] / NS_PER_S
        df_loc = df_loc.drop(columns=["t_ns"])

    rows = _q("SELECT entryid, nodeid, cellid, rnti, simulationtime FROM lteuecell")
    df_cell = pd.DataFrame(rows, columns=["entry", "node", "cell", "rnti", "t_ns"])
    if not df_cell.empty:
        df_cell["simtime_s"] = df_cell["t_ns"] / NS_PER_S
        df_cell = df_cell.drop(columns=["t_ns"])

    con.close()
    return {"lmcommand": df_lm, "terminatorcommand": df_tm,
            "cmmaction": df_cmm, "nodelocation": df_loc, "lteuecell": df_cell}


@dataclass
class RunMetrics:
    seed: int
    cmm: str
    n_lm_requests: int
    n_terminator_delivered: int
    delivery_fraction: float
    mean_actuation_latency_ms: float
    n_conflicts: int
    n_handover_events: int
    distance_lm_requests: int
    rsrp_lm_requests: int


def _detect_conflicts(df_lm: pd.DataFrame, window_s: float = 1.0) -> int:
    """Count time-windows in which both LMs request different (cell, UE) for
    the same target E2 node within `window_s` seconds."""
    if df_lm.empty:
        return 0
    df = df_lm.dropna(subset=["target_e2", "target_cell", "target_rnti"]).sort_values("simtime_s")
    n = 0
    rows = df.to_dict("records")
    for i, r in enumerate(rows):
        for r2 in rows[i + 1:]:
            if r2["simtime_s"] - r["simtime_s"] > window_s:
                break
            if r["lm"] != r2["lm"] and r["target_rnti"] == r2["target_rnti"] \
               and r["target_cell"] != r2["target_cell"]:
                n += 1
    return n


def _actuation_latency(df_lm: pd.DataFrame, df_tm: pd.DataFrame) -> tuple[int, float]:
    """For each lmcommand, find the earliest later terminatorcommand with
    matching (target_e2, target_cell, target_rnti). Return (count_matched,
    mean_latency_ms)."""
    if df_lm.empty or df_tm.empty:
        return 0, float("nan")
    matched, lat_ms = 0, []
    tm_sorted = df_tm.sort_values("simtime_s")
    for _, req in df_lm.iterrows():
        cand = tm_sorted[
            (tm_sorted["simtime_s"] >= req["simtime_s"])
            & (tm_sorted["target_e2"] == req["target_e2"])
            & (tm_sorted["target_cell"] == req["target_cell"])
            & (tm_sorted["target_rnti"] == req["target_rnti"])
        ]
        if not cand.empty:
            matched += 1
            lat_ms.append((cand.iloc[0]["simtime_s"] - req["simtime_s"]) * 1000.0)
    mean = sum(lat_ms) / len(lat_ms) if lat_ms else float("nan")
    return matched, mean


def summarize_run(dbs: dict[str, pd.DataFrame], seed: int, cmm: str) -> RunMetrics:
    lm, tm = dbs["lmcommand"], dbs["terminatorcommand"]
    matched, lat_ms = _actuation_latency(lm, tm)
    n_lm = len(lm)
    ho_events = len(dbs["lteuecell"]) - dbs["lteuecell"]["node"].nunique() if not dbs["lteuecell"].empty else 0
    dist_lm = int((lm["lm"] == "OranLmLte2LteDistanceHandover").sum()) if "lm" in lm else 0
    rsrp_lm = int((lm["lm"] == "OranLmLte2LteRsrpHandover").sum()) if "lm" in lm else 0
    return RunMetrics(
        seed=seed, cmm=cmm,
        n_lm_requests=n_lm,
        n_terminator_delivered=len(tm),
        delivery_fraction=(len(tm) / n_lm) if n_lm else float("nan"),
        mean_actuation_latency_ms=lat_ms,
        n_conflicts=_detect_conflicts(lm),
        n_handover_events=int(ho_events),
        distance_lm_requests=dist_lm,
        rsrp_lm_requests=rsrp_lm,
    )


def load_all(root: str | Path) -> pd.DataFrame:
    """Load every run under `root` and return a per-run metrics DataFrame."""
    root = Path(root)
    rows = []
    for p in sorted(root.glob("oran-run-s*-*.db")):
        m = re.match(r"oran-run-s(\d+)-(\w+)\.db", p.name)
        if not m:
            continue
        seed, cmm = int(m.group(1)), m.group(2)
        try:
            dbs = load_run(p)
            rows.append(summarize_run(dbs, seed, cmm).__dict__)
        except Exception as ex:
            print(f"  WARN: {p.name}: {ex}")
    return pd.DataFrame(rows)
