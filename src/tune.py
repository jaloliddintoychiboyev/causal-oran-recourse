"""Step 4 - Hyperparameter search with an equal budget per model.

Each model gets the same number of random configurations, selected on an inner
validation split and scored on the untouched outer test fold. Equal budgets
matter: a model that looks worse only because it was tuned less is not evidence.

Usage:  python src/tune.py
"""
import argparse
import json
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import ParameterSampler
from sklearn.metrics import average_precision_score
from xgboost import XGBClassifier

from config import FEATURES_FILE, N_SEARCH_ITER, RANDOM_STATE, RESULTS_DIR
from evaluation import best_f1_threshold, outer_folds, prepare, score, summarise

warnings.filterwarnings("ignore")


def search_spaces(pos_weight):
    return {
        "Random Forest": (
            lambda p: RandomForestClassifier(
                n_estimators=250, class_weight="balanced_subsample",
                n_jobs=2, random_state=RANDOM_STATE, **p),
            {"min_samples_leaf": [10, 20, 50, 100, 200],
             "max_features": ["sqrt", 0.3, 0.5],
             "max_depth": [None, 12, 20]},
        ),
        "XGBoost": (
            lambda p: XGBClassifier(
                n_estimators=300, eval_metric="aucpr", n_jobs=2,
                subsample=0.8, random_state=RANDOM_STATE, **p),
            {"max_depth": [2, 3, 4, 6],
             "learning_rate": [0.02, 0.05, 0.1],
             "min_child_weight": [1, 10, 50],
             "colsample_bytree": [0.5, 0.8],
             "scale_pos_weight": [1, np.sqrt(pos_weight), pos_weight],
             "reg_lambda": [1, 10]},
        ),
    }


def main(features_file):
    X, y, groups = prepare(pd.read_pickle(features_file))
    pos_weight = (y == 0).sum() / (y == 1).sum()

    rows, chosen = [], {}
    for fold, train, val, test in outer_folds(X, y, groups):
        for name, (build, space) in search_spaces(pos_weight).items():
            best = None
            for params in ParameterSampler(space, N_SEARCH_ITER, random_state=fold):
                model = build(params).fit(X.iloc[train], y[train])
                pr_auc = average_precision_score(y[val], model.predict_proba(X.iloc[val])[:, 1])
                if best is None or pr_auc > best[0]:
                    best = (pr_auc, params, model)

            _, params, model = best
            chosen.setdefault(name, []).append({k: str(v) for k, v in params.items()})
            threshold = best_f1_threshold(y[val], model.predict_proba(X.iloc[val])[:, 1])
            metrics = score(y[test], model.predict_proba(X.iloc[test])[:, 1], threshold)
            rows.append(dict(model=name, fold=fold, **metrics))
            print(f"fold {fold}  {name:<15} PR-AUC {metrics['PR_AUC']:.3f}  {params}", flush=True)

    df, table = summarise(rows)
    print("\n" + table.to_string())
    RESULTS_DIR.mkdir(exist_ok=True)
    df.to_csv(RESULTS_DIR / "tuned.csv", index=False)
    (RESULTS_DIR / "chosen_params.json").write_text(json.dumps(chosen, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--features", default=str(FEATURES_FILE))
    main(p.parse_args().features)
