"""Model explanation utilities - feature importance and prediction reasoning."""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional


def get_feature_importance(model, feature_names: List[str]) -> pd.DataFrame:
    """Extract feature importance from trained model.

    Supports XGBoost, Random Forest (feature_importances_),
    and Logistic Regression (coefficients).
    """
    if hasattr(model, "feature_importances_"):
        importance = model.feature_importances_
    elif hasattr(model, "coef_"):
        importance = np.abs(model.coef_[0])
    else:
        return pd.DataFrame({"feature": feature_names, "importance": 0.0})

    df = pd.DataFrame({"feature": feature_names, "importance": importance})
    df = df.sort_values("importance", ascending=False).reset_index(drop=True)
    df["importance_pct"] = df["importance"] / df["importance"].sum() * 100
    return df


def top_features_for_prediction(
    feature_values: Dict[str, float],
    feature_names: List[str],
    importance_df: pd.DataFrame,
    top_n: int = 5,
) -> List[Dict]:
    """Get top contributing features for a specific prediction."""
    top_feats = importance_df.head(top_n)
    result = []
    for _, row in top_feats.iterrows():
        feat_name = row["feature"]
        result.append({
            "feature": feat_name,
            "value": feature_values.get(feat_name, 0),
            "importance": row["importance"],
            "importance_pct": row["importance_pct"],
        })
    return result


def generate_prediction_rationale(
    probability: float,
    top_features: List[Dict],
    threshold: float = 0.70,
) -> str:
    """Generate a human-readable rationale for a prediction."""
    if probability >= threshold:
        verdict = "SAFE for premium selling"
    elif probability >= 0.50:
        verdict = "UNCERTAIN - proceed with caution"
    else:
        verdict = "RISKY - avoid selling premium"

    top_3 = ", ".join(
        [f"{f['feature']}={f['value']:.3f}" for f in top_features[:3]]
    )

    rationale = (
        f"Model confidence: {probability:.1%} ({verdict}). "
        f"Key drivers: {top_3}."
    )
    return rationale
