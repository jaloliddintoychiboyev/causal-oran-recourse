"""Shared evaluation helpers.

The critical rule: traces are never split across train and test. Seconds from
one recording are highly correlated, so mixing them would inflate every score.
GroupKFold on the trace name enforces this.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, precision_recall_curve,
                             precision_recall_fscore_support, roc_auc_score)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit

from config import N_FOLDS


def prepare(df):
    """One-hot encode categoricals; return X, y, groups."""
    d = pd.get_dummies(df, columns=["mobility", "operator"], dtype=float)
    y = d.y.values
    groups = d.trace.values
    X = d.drop(columns=["y", "trace"])
    return X, y, groups


def outer_folds(X, y, groups, n_folds=N_FOLDS):
    """Yield (train_idx, val_idx, test_idx) with no trace in more than one part."""
    for fold, (train_all, test) in enumerate(GroupKFold(n_folds).split(X, y, groups)):
        inner = GroupShuffleSplit(1, test_size=0.2, random_state=fold)
        tr, va = next(inner.split(train_all, groups=groups[train_all]))
        yield fold, train_all[tr], train_all[va], test


def best_f1_threshold(y_true, scores):
    """Decision threshold maximising F1 - chosen on validation data only."""
    precision, recall, thresholds = precision_recall_curve(y_true, scores)
    f1 = 2 * precision * recall / (precision + recall + 1e-12)
    return thresholds[np.argmax(f1[:-1])]


def score(y_true, probabilities, threshold):
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, probabilities >= threshold, average="binary", zero_division=0)
    return {
        "ROC_AUC": roc_auc_score(y_true, probabilities),
        "PR_AUC": average_precision_score(y_true, probabilities),
        "precision": precision, "recall": recall, "F1": f1,
        "base_rate": float(np.mean(y_true)),
    }


def summarise(rows):
    df = pd.DataFrame(rows)
    cols = ["ROC_AUC", "PR_AUC", "precision", "recall", "F1"]
    return df, df.groupby("model")[cols].agg(["mean", "std"]).round(3)
