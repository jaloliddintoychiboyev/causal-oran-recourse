"""Step 5 - SHAP explanations, computed out-of-fold.

Every sample is explained by a model that never saw its trace during training,
so the attributions describe genuine generalisation rather than memorisation.

Produces the paper's figures:
  figures/shap_groups_<tag>.png      which KPI families drive predictions
  figures/shap_beeswarm_<tag>.png    per-feature direction and spread
  figures/shap_dependence_radio.png  SNR and handover-recency effects

Usage:  python src/explain.py
"""
import argparse
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from xgboost import XGBClassifier

from config import (BLUE, FEATURES_FILE, FIGURES_DIR, GRID, INK, INK2, N_FOLDS,
                    RANDOM_STATE, RESULTS_DIR, THROUGHPUT_FEATURES, WINDOW_S,
                    apply_plot_style, feature_group)
from evaluation import prepare

warnings.filterwarnings("ignore")
apply_plot_style()


def tuned_model(pos_weight):
    """Settings selected by tune.py (stable across folds)."""
    return XGBClassifier(
        n_estimators=300, max_depth=3, learning_rate=0.02, min_child_weight=10,
        colsample_bytree=0.5, subsample=0.8, reg_lambda=10,
        scale_pos_weight=np.sqrt(pos_weight), n_jobs=2, random_state=RANDOM_STATE)


def out_of_fold_shap(X, y, groups, columns, pos_weight):
    shap_values = np.zeros((len(y), len(columns)))
    probabilities = np.zeros(len(y))
    for train, test in GroupKFold(N_FOLDS).split(X, y, groups):
        model = tuned_model(pos_weight).fit(X.iloc[train][columns], y[train])
        probabilities[test] = model.predict_proba(X.iloc[test][columns])[:, 1]
        shap_values[test] = shap.TreeExplainer(model).shap_values(X.iloc[test][columns])
    return shap_values, probabilities


def plot_group_shares(shares, path):
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    s = shares.sort_values()
    ax.barh(s.index, s.values, color=BLUE, height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + 0.8, i, f"{v:.0f}%", va="center", color=INK, fontsize=8)
    ax.set_xlabel("Share of total mean |SHAP| (%)")
    ax.set_xlim(0, s.max() * 1.2)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def plot_dependence(X, shap_values, columns, sample, path):
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.5))
    panels = [(f"SNR_mean{WINDOW_S}", f"Mean SNR, last {WINDOW_S} s (dB)", None),
              ("sec_since_ho", "Seconds since last handover", (-2, 120))]
    for ax, (feature, label, xlim) in zip(axes, panels):
        j = columns.index(feature)
        ax.scatter(X[feature].values[sample], shap_values[sample, j],
                   s=3, alpha=0.25, color=BLUE, lw=0)
        ax.axhline(0, color=INK2, lw=0.6)
        ax.set_xlabel(label)
        ax.set_ylabel("SHAP value")
        if xlim:
            ax.set_xlim(*xlim)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main(features_file):
    raw = pd.read_pickle(features_file)
    X, y, groups = prepare(raw)
    pos_weight = (y == 0).sum() / (y == 1).sum()
    FIGURES_DIR.mkdir(exist_ok=True)
    RESULTS_DIR.mkdir(exist_ok=True)

    feature_sets = [
        ("all", list(X.columns)),
        ("radio_only", [c for c in X.columns if c not in THROUGHPUT_FEATURES]),
    ]

    for tag, columns in feature_sets:
        shap_values, probabilities = out_of_fold_shap(X, y, groups, columns, pos_weight)
        print(f"\n### {tag}: out-of-fold ROC-AUC {roc_auc_score(y, probabilities):.3f}"
              f"   PR-AUC {average_precision_score(y, probabilities):.3f}")

        importance = pd.Series(np.abs(shap_values).mean(0), index=columns).sort_values(ascending=False)
        print("\nTop 12 features by mean |SHAP|:")
        print(importance.head(12).round(4).to_string())

        grouped = importance.groupby(importance.index.map(feature_group)).sum()
        shares = (100 * grouped / grouped.sum()).sort_values(ascending=False)
        print("\nShare of attribution by KPI family (%):")
        print(shares.round(1).to_string())
        shares.round(2).to_csv(RESULTS_DIR / f"shap_groups_{tag}.csv", header=["share_pct"])
        plot_group_shares(shares, FIGURES_DIR / f"shap_groups_{tag}.png")

        # Beeswarm on a class-balanced sample, so rare positives stay visible.
        rng = np.random.default_rng(RANDOM_STATE)
        negatives = rng.choice(np.where(y == 0)[0], min(6000, (y == 0).sum()), replace=False)
        sample = np.r_[np.where(y == 1)[0], negatives]
        plt.figure()
        shap.summary_plot(shap_values[sample], X.iloc[sample][columns],
                          max_display=12, show=False, plot_size=(5.5, 4.2))
        plt.xlabel("SHAP value (impact on log-odds of degradation)")
        plt.tight_layout()
        plt.savefig(FIGURES_DIR / f"shap_beeswarm_{tag}.png", dpi=300, bbox_inches="tight")
        plt.close("all")

        if tag == "radio_only":
            plot_dependence(X, shap_values, columns, sample,
                            FIGURES_DIR / "shap_dependence_radio.png")
            snr_bins = pd.cut(X[f"SNR_mean{WINDOW_S}"], [-30, -5, 0, 5, 10, 15, 35])
            print("\nMean SHAP by mean-SNR bin (positive = pushes towards degradation):")
            print(pd.Series(shap_values[:, columns.index(f"SNR_mean{WINDOW_S}")])
                  .groupby(snr_bins.values, observed=False).mean().round(3).to_string())

            ho_bins = pd.cut(X["sec_since_ho"], [-1, 2, 5, 10, 30, 1000])
            print("\nMean SHAP vs observed positive rate, by seconds since handover:")
            comparison = pd.DataFrame({
                "mean_SHAP": pd.Series(shap_values[:, columns.index("sec_since_ho")])
                               .groupby(ho_bins.values, observed=False).mean(),
                "actual_rate": pd.Series(y).groupby(ho_bins.values, observed=False).mean(),
            })
            print(comparison.round(3).to_string())
            print("\nNote: a flat actual rate with non-flat SHAP means the model is using "
                  "this feature in combination with others, not that handover recency "
                  "causes degradation on its own.")

    print(f"\nFigures written to {FIGURES_DIR}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--features", default=str(FEATURES_FILE))
    main(p.parse_args().features)
