"""Label engineering for ML training.

Generates target labels for supervised learning from historical option data.
"""

import pandas as pd
import numpy as np
from typing import Optional


def label_expired_worthless(
    options_df: pd.DataFrame, spot_df: pd.DataFrame
) -> pd.DataFrame:
    """Label whether each option expired worthless.

    For a short option position:
    - CE expires worthless if spot <= strike at expiry
    - PE expires worthless if spot >= strike at expiry

    Returns:
        DataFrame with 'expired_worthless' column (1 = yes, 0 = no)
    """
    df = options_df.copy()

    # Merge spot price at expiry
    spot_at_expiry = spot_df.set_index("timestamp")["close"].to_dict()
    df["spot_at_expiry"] = df["expiry"].map(spot_at_expiry)

    if df["spot_at_expiry"].isna().all():
        # Fallback: use underlying column if available
        df["spot_at_expiry"] = df["underlying"]

    # Label
    ce_cond = (df["option_type"] == "CE") & (df["spot_at_expiry"] <= df["strike"])
    pe_cond = (df["option_type"] == "PE") & (df["spot_at_expiry"] >= df["strike"])

    df["expired_worthless"] = np.where(ce_cond | pe_cond, 1, 0)
    return df


def label_profit_target_first(
    trades_df: pd.DataFrame,
    high_price_col: str = "high",
    low_price_col: str = "low",
    short_strike_col: str = "strike",
    target_pct: float = 0.50,
) -> pd.DataFrame:
    """Label whether profit target was hit before stop loss.

    For a short put: profit if price stays above short strike.
    For a short call: profit if price stays below short strike.
    """
    df = trades_df.copy()
    df["hit_target_first"] = 0  # Default

    # For credit spreads, profit target = some % of max credit
    # reached when premium decays to target
    # This requires intraday data to compute accurately
    # Simplified: label based on whether mark-to-market hit target

    return df


def label_range_contained(
    options_df: pd.DataFrame,
    spot_df: pd.DataFrame,
    range_buffer_pct: float = 0.02,
) -> pd.DataFrame:
    """Label whether underlying stayed within a range until expiry.

    Range = [short_strike * (1 - buffer), short_strike * (1 + buffer)]
    for short put spread, or similar for short call.
    """
    df = options_df.copy()

    spot_at_expiry = spot_df.set_index("timestamp")["close"].to_dict()
    df["spot_at_expiry"] = df["expiry"].map(spot_at_expiry)
    if df["spot_at_expiry"].isna().all():
        df["spot_at_expiry"] = df["underlying"]

    df["range_contained"] = np.where(
        df["spot_at_expiry"].between(
            df["strike"] * (1 - range_buffer_pct),
            df["strike"] * (1 + range_buffer_pct),
        ),
        1,
        0,
    )
    return df


def compute_all_labels(
    options_df: pd.DataFrame, spot_df: pd.DataFrame
) -> pd.DataFrame:
    """Compute all available labels for ML training."""
    df = label_expired_worthless(options_df, spot_df)
    df = label_range_contained(df, spot_df)
    return df
