"""Data quality validation for market data."""

import pandas as pd
import numpy as np
from typing import Dict, List


def check_missing_values(df: pd.DataFrame, threshold: float = 0.2) -> Dict[str, float]:
    """Check for columns with excessive missing values."""
    missing = df.isnull().mean()
    return {col: float(pct) for col, pct in missing.items() if pct > 0}


def check_outliers(
    df: pd.DataFrame, column: str, n_std: float = 4.0
) -> pd.Series:
    """Flag outlier values beyond n standard deviations."""
    mean = df[column].mean()
    std = df[column].std()
    return (df[column] < mean - n_std * std) | (df[column] > mean + n_std * std)


def check_stale_timestamps(
    df: pd.DataFrame, time_col: str, max_gap_minutes: int = 30
) -> List:
    """Find gaps in timestamp data beyond max_gap_minutes."""
    df = df.sort_values(time_col)
    gaps = df[time_col].diff().dt.total_seconds() / 60
    stale_idx = gaps[gaps > max_gap_minutes].index.tolist()
    return stale_idx


def check_option_quality(df: pd.DataFrame) -> Dict[str, List]:
    """Run quality checks on option chain data."""
    issues = {
        "negative_premium": [],
        "zero_oi": [],
        "zero_volume": [],
        "bid_above_ask": [],
        "extreme_iv": [],
    }

    if "premium" in df.columns:
        issues["negative_premium"] = df[df["premium"] <= 0].index.tolist()

    if "open_interest" in df.columns:
        issues["zero_oi"] = df[df["open_interest"] == 0].index.tolist()

    if "bid" in df.columns and "ask" in df.columns:
        bad_spread = df[df["bid"] > df["ask"]]
        issues["bid_above_ask"] = bad_spread.index.tolist()

    if "iv" in df.columns:
        issues["extreme_iv"] = df[
            (df["iv"] < 0.01) | (df["iv"] > 1.0)
        ].index.tolist()

    return issues


def validate_dataset(df: pd.DataFrame) -> Dict:
    """Run full validation and return summary."""
    return {
        "rows": len(df),
        "columns": list(df.columns),
        "date_range": (
            str(df["timestamp"].min()) if "timestamp" in df.columns else "N/A"
        ),
        "missing_pct": check_missing_values(df),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "has_duplicates": df.duplicated().sum() > 0,
    }
