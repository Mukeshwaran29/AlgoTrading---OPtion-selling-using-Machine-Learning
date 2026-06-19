"""ML model training with walk-forward validation.

Uses XGBoost and LightGBM (no scikit-learn dependency).
All metrics implemented with pure NumPy.
"""

import joblib
import numpy as np
import pandas as pd
import time
from pathlib import Path
from typing import Optional, Dict, Tuple
from xgboost.sklearn import XGBClassifier
import lightgbm as lgb
from app.config import settings
from app.features.feature_pipeline import FEATURE_COLUMNS


# ---------------------------------------------------------------------------
# Pure-Python / NumPy metric implementations (no sklearn dependency)
# ---------------------------------------------------------------------------

def _roc_auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Compute ROC AUC using the Mann-Whitney U statistic."""
    n_pos = int(y_true.sum())
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(y_score)
    rank_sum = np.sum(np.where(y_true[order] == 1)[0]) + n_pos
    return float((rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def _brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Compute Brier score (mean squared error of probabilities)."""
    return float(np.mean((y_prob - y_true) ** 2))


def _precision_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    tp = np.sum((y_pred == 1) & (y_true == 1))
    fp = np.sum((y_pred == 1) & (y_true == 0))
    return float(tp / max(tp + fp, 1))


def _recall_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    tp = np.sum((y_pred == 1) & (y_true == 1))
    fn = np.sum((y_pred == 0) & (y_true == 1))
    return float(tp / max(tp + fn, 1))


def _f1_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    p = _precision_score(y_true, y_pred)
    r = _recall_score(y_true, y_pred)
    return float(2 * p * r / max(p + r, 1e-10))


# ---------------------------------------------------------------------------
# Pure-Python TimeSeriesSplit (no sklearn dependency)
# ---------------------------------------------------------------------------

class _TimeSeriesSplit:
    """Time Series cross-validator with expanding window."""

    def __init__(self, n_splits: int = 5):
        self.n_splits = n_splits

    def split(self, X):
        n = len(X)
        test_size = n // (self.n_splits + 1)
        for i in range(self.n_splits):
            train_end = (i + 1) * test_size
            test_start = train_end
            test_end = test_start + test_size
            yield list(range(train_end)), list(range(test_start, min(test_end, n)))


# ---------------------------------------------------------------------------
# Main training function
# ---------------------------------------------------------------------------

def train_models(
    df: pd.DataFrame,
    feature_cols: Optional[list] = None,
    target_col: str = "expired_worthless",
    output_dir: Optional[Path] = None,
) -> Dict:
    """Train XGBoost + LightGBM with time-series cross-validation.

    Args:
        df: Training dataframe with features and target
        feature_cols: List of feature column names
        target_col: Target column name
        output_dir: Directory to save models

    Returns:
        dict with best model info, CV results, and trained model
    """
    if output_dir is None:
        output_dir = settings.models_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    feature_cols = feature_cols or [
        c for c in FEATURE_COLUMNS if c in df.columns
    ]

    df = df.dropna(subset=feature_cols + [target_col]).copy()
    X = df[feature_cols]
    y = df[target_col]

    print(f"[ML] Training on {len(df)} samples with {len(feature_cols)} features")
    print(f"[ML] Target distribution: {dict(zip(*np.unique(y, return_counts=True)))}")

    splitter = _TimeSeriesSplit(n_splits=settings.walk_forward_splits)

    models = {
        "xgboost": XGBClassifier(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            reg_alpha=0.1,
            reg_lambda=1.0,
            eval_metric="logloss",
            random_state=42,
            verbosity=0,
        ),
        "lightgbm": lgb.LGBMClassifier(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            reg_alpha=0.1,
            reg_lambda=1.0,
            class_weight="balanced",
            random_state=42,
            verbose=-1,
        ),
    }

    results = {}

    for model_name, model in models.items():
        print(f"\n[ML] Training {model_name}...")
        aucs = []
        briers = []
        start_time = time.time()

        for fold, (train_idx, test_idx) in enumerate(splitter.split(X), 1):
            X_train = X.iloc[train_idx]
            X_test = X.iloc[test_idx]
            y_train = y.iloc[train_idx]
            y_test = y.iloc[test_idx]

            model.fit(X_train, y_train)
            pred_proba = model.predict_proba(X_test)[:, 1]

            yt = y_test.values
            pp = pred_proba
            auc = _roc_auc_score(yt, pp)
            brier = _brier_score(yt, pp)
            aucs.append(auc)
            briers.append(brier)
            print(f"  Fold {fold}: AUC={auc:.4f}, Brier={brier:.4f}")

        train_time = time.time() - start_time
        avg_auc = float(np.mean(aucs))
        std_auc = float(np.std(aucs))
        avg_brier = float(np.mean(briers))

        print(f"  Avg AUC: {avg_auc:.4f} +/- {std_auc:.4f}")

        # Full dataset training
        model.fit(X, y)
        y_pred = model.predict(X)
        y_proba = model.predict_proba(X)[:, 1]
        yt, yp = y.values, y_pred

        results[model_name] = {
            "model": model,
            "cv_auc_mean": avg_auc,
            "cv_auc_std": std_auc,
            "cv_brier_mean": avg_brier,
            "train_auc": float(_roc_auc_score(yt, y_proba)),
            "precision": float(_precision_score(yt, yp)),
            "recall": float(_recall_score(yt, yp)),
            "f1": float(_f1_score(yt, yp)),
            "training_time_sec": round(train_time, 2),
        }

    # Select best model by CV AUC
    best_name = max(results, key=lambda k: results[k]["cv_auc_mean"])
    best_model = results[best_name]["model"]

    print(f"\n[ML] Best model: {best_name} (AUC: {results[best_name]['cv_auc_mean']:.4f})")

    # Save best model and feature list
    model_path = output_dir / "best_model.pkl"
    joblib.dump(best_model, model_path)

    feature_path = output_dir / "features.txt"
    with open(feature_path, "w") as f:
        f.write("\n".join(feature_cols))

    print(f"[ML] Model saved to {model_path}")

    return {
        "best_model_name": best_name,
        "best_model": best_model,
        "model_path": str(model_path),
        "feature_columns": feature_cols,
        "cv_results": {
            k: {
                "cv_auc_mean": v["cv_auc_mean"],
                "cv_auc_std": v["cv_auc_std"],
                "cv_brier_mean": v["cv_brier_mean"],
            }
            for k, v in results.items()
        },
        "num_samples": len(df),
        "num_features": len(feature_cols),
        "all_results": results,
    }
