"""Step 3 - Baseline models, with an ablation on feature groups.

Compares logistic regression, random forest and gradient boosting against a
hand-tuned engineering rule (alarm when mean SNR falls below a threshold). The
rule is the bar an ML model has to clear to be worth deploying.

Runs twice: with all features, and with the throughput-history features removed,
which isolates how much the radio KPIs alone can explain.

Usage:  python src/train_baselines.py
"""
import argparse
import warnings

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score,
                             precision_recall_fscore_support, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

import pandas as pd
from config import (FEATURES_FILE, RANDOM_STATE, RESULTS_DIR, THROUGHPUT_FEATURES,
                    WINDOW_S)
from evaluation import best_f1_threshold, outer_folds, prepare, score, summarise

warnings.filterwarnings("ignore")
SNR_MEAN = f"SNR_mean{WINDOW_S}"


def make_models(pos_weight):
    """Class weights handle the 96/4 imbalance without resampling."""
    return {
        "Logistic Regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(class_weight="balanced", max_iter=2000)),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=20,
            class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE),
        "XGBoost": XGBClassifier(
            n_estimators=400, max_depth=5, learning_rate=0.05, subsample=0.8,
            colsample_bytree=0.8, scale_pos_weight=pos_weight,
            eval_metric="aucpr", n_jobs=2, random_state=RANDOM_STATE),
    }


def snr_rule(X_train, y_train, X_test, y_test):
    """Engineering baseline: pick the SNR cut-off that maximises F1 on train."""
    candidates = np.arange(-10, 15, 0.5)
    best = max(candidates, key=lambda c: precision_recall_fscore_support(
        y_train, X_train[SNR_MEAN] < c, average="binary", zero_division=0)[2])
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, X_test[SNR_MEAN] < best, average="binary", zero_division=0)
    # Lower SNR means higher risk, so negate it to use as a ranking score.
    return {
        "ROC_AUC": roc_auc_score(y_test, -X_test[SNR_MEAN]),
        "PR_AUC": average_precision_score(y_test, -X_test[SNR_MEAN]),
        "precision": precision, "recall": recall, "F1": f1,
        "base_rate": float(np.mean(y_test)), "cutoff_dB": float(best),
    }


def run(X, y, groups, columns, tag):
    pos_weight = (y == 0).sum() / (y == 1).sum()
    rows = []
    for fold, train, val, test in outer_folds(X, y, groups):
        for name, model in make_models(pos_weight).items():
            model.fit(X.iloc[train][columns], y[train])
            threshold = best_f1_threshold(y[val], model.predict_proba(X.iloc[val][columns])[:, 1])
            probabilities = model.predict_proba(X.iloc[test][columns])[:, 1]
            rows.append(dict(model=name, fold=fold, **score(y[test], probabilities, threshold)))
        rows.append(dict(model="Rule: mean SNR cut-off", fold=fold,
                         **snr_rule(X.iloc[train], y[train], X.iloc[test], y[test])))

    df, table = summarise(rows)
    print(f"\n=== {tag} ({len(columns)} features) ===")
    print(table.to_string())
    RESULTS_DIR.mkdir(exist_ok=True)
    df.to_csv(RESULTS_DIR / f"baselines_{tag}.csv", index=False)
    return table


def main(features_file):
    X, y, groups = prepare(pd.read_pickle(features_file))
    print(f"Samples {len(y):,}   positives {y.sum():,}   rate {y.mean():.3f}")
    run(X, y, groups, list(X.columns), "all_features")
    run(X, y, groups, [c for c in X.columns if c not in THROUGHPUT_FEATURES], "radio_only")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--features", default=str(FEATURES_FILE))
    main(p.parse_args().features)
