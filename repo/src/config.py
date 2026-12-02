"""Shared paths and experiment constants.

Every design decision that defines the prediction task lives here, so a reader
can see the whole problem definition in one place and change it in one place.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = ROOT / "figures"
FEATURES_FILE = RESULTS_DIR / "features.pkl"

# --- Prediction task definition -------------------------------------------
THRESHOLD_KBPS = 1000   # downlink below this counts as "degraded"
HORIZON_S = 10          # look this many seconds into the future
WINDOW_S = 5            # look-back window for rolling features
MIN_RUN_S = 2           # degraded seconds must be consecutive for this long

# --- Data filtering --------------------------------------------------------
OPERATORS = ["A", "B"]          # the two commercial networks in the dataset
RSRP_VALID_RANGE = (-140, -40)  # dBm; outside this is a logging error

# --- Evaluation ------------------------------------------------------------
N_FOLDS = 5         # outer cross-validation folds, split by trace
N_SEARCH_ITER = 6   # hyperparameter samples per model (equal budget)
RANDOM_STATE = 0

# --- Feature groups (used for grouped SHAP attribution) --------------------
THROUGHPUT_FEATURES = ["DL", "DL_mean5", "DL_min5", "UL_mean5"]
MOBILITY_FEATURES = ["speed", "ho_last10", "sec_since_ho"]

# --- Plotting (colourblind-safe, from a validated palette) -----------------
BLUE, INK, INK2, GRID = "#2a78d6", "#0b0b0b", "#52514e", "#e6e5e0"


def feature_group(name: str) -> str:
    """Map a feature column to the KPI family it belongs to."""
    for kpi in ("SNR", "RSRQ", "RSRP", "CQI"):
        if name.startswith(kpi):
            return kpi
    if name in THROUGHPUT_FEATURES:
        return "Throughput history"
    if name in MOBILITY_FEATURES:
        return "Mobility & handover"
    return "Context (mobility type, operator)"


def apply_plot_style():
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
    })
