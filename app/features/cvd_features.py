"""Cumulative Volume Delta (CVD) analysis.

CVD measures the net difference between buying and selling pressure
by tracking signed volume based on trade aggressor-side inference.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict


def compute_cvd(ticks: pd.DataFrame) -> pd.DataFrame:
    """Compute Cumulative Volume Delta from tick/minute data.

    Infers aggressor side: trades near ask are buyer-initiated (positive),
    trades near bid are seller-initiated (negative).

    Args:
        ticks: DataFrame with columns [price, volume, bid, ask] or [price, volume]

    Returns:
        DataFrame with CVD and derived features
    """
    df = ticks.copy()

    if "bid" in df.columns and "ask" in df.columns:
        df["mid"] = (df["bid"] + df["ask"]) / 2
        df["signed_volume"] = np.where(
            df["price"] >= df["mid"], df["volume"], -df["volume"]
        )
    else:
        # Without bid/ask, use price direction heuristic
        df["price_change"] = df["price"].diff()
        df["signed_volume"] = np.where(
            df["price_change"] >= 0, df["volume"], -df["volume"]
        )

    df["cvd"] = df["signed_volume"].cumsum()
    return df


def compute_session_cvd(df: pd.DataFrame) -> pd.DataFrame:
    """Compute CVD for each trading session."""
    if "date" not in df.columns:
        if "timestamp" in df.columns:
            df["date"] = df["timestamp"].dt.date
        else:
            df["date"] = pd.Timestamp.now().date()

    results = []
    for date, group in df.groupby("date"):
        group = group.sort_values("timestamp")
        cvd_df = compute_cvd(group)
        session_cvd = cvd_df["cvd"].iloc[-1] if len(cvd_df) > 0 else 0
        results.append({"date": date, "session_cvd": session_cvd})
    return pd.DataFrame(results)


def compute_cvd_features(
    df: pd.DataFrame, window: int = 20
) -> Dict[str, float]:
    """Compute CVD-derived features.

    Args:
        df: DataFrame with CVD computed (from compute_cvd())
        window: Rolling window for slope calculation

    Returns:
        dict of CVD features
    """
    if "cvd" not in df.columns:
        df = compute_cvd(df)

    current_cvd = float(df["cvd"].iloc[-1]) if len(df) > 0 else 0.0

    features = {
        "cvd": current_cvd,
        "cvd_slope": float(
            df["cvd"].diff(window).iloc[-1]
        ) if len(df) > window else 0.0,
        "cvd_volatility": float(
            df["cvd"].diff().rolling(window).std().iloc[-1]
        ) if len(df) > window else 0.0,
        "cvd_max": float(df["cvd"].max()) if len(df) > 0 else 0.0,
        "cvd_min": float(df["cvd"].min()) if len(df) > 0 else 0.0,
        "cvd_range": float(df["cvd"].max() - df["cvd"].min()) if len(df) > 0 else 0.0,
    }

    # Price-CVD divergence (when price moves but CVD doesn't confirm)
    if len(df) >= window and "price" in df.columns:
        price_change = (df["price"].iloc[-1] - df["price"].iloc[-window]) / df[
            "price"
        ].iloc[-window]
        cvd_change = (
            df["cvd"].iloc[-1] - df["cvd"].iloc[-window]
        ) / max(abs(df["cvd"].iloc[-window]), 1)
        features["price_cvd_divergence"] = float(abs(price_change - cvd_change * 0.01))

    return features
