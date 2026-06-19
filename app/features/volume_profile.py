"""Volume Profile analysis: POC, VAH, VAL, and related features.

Volume Profile shows trading activity at specific price levels over a session,
helping identify high-value trading zones and support/resistance levels.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Tuple


def compute_volume_profile(
    price_df: pd.DataFrame,
    price_col: str = "close",
    volume_col: str = "volume",
    bins: int = 24,
) -> Dict:
    """Compute volume profile from price/volume data.

    Args:
        price_df: DataFrame with price and volume columns
        price_col: Column name for price data
        volume_col: Column name for volume data
        bins: Number of price bins for the profile

    Returns:
        dict with profile DataFrame, POC, VAH, VAL
    """
    data = price_df.dropna(subset=[price_col, volume_col]).copy()

    if len(data) < 5:
        return {"profile": pd.DataFrame(), "poc": np.nan, "vah": np.nan, "val": np.nan}

    hist, edges = np.histogram(
        data[price_col], bins=bins, weights=data[volume_col]
    )
    mids = (edges[:-1] + edges[1:]) / 2

    vp = pd.DataFrame({"price_bin": mids, "volume": hist}).sort_values(
        "volume", ascending=False
    ).reset_index(drop=True)

    total_vol = vp["volume"].sum()
    if total_vol > 0:
        vp["cum_share"] = vp["volume"].cumsum() / total_vol
    else:
        vp["cum_share"] = 0.0

    # Value Area = 70% of total volume
    value_area = vp[vp["cum_share"] <= 0.70]

    poc = float(vp.iloc[0]["price_bin"]) if len(vp) else np.nan
    vah = float(value_area["price_bin"].max()) if len(value_area) else np.nan
    val = float(value_area["price_bin"].min()) if len(value_area) else np.nan

    return {
        "profile": vp,
        "poc": poc,
        "vah": vah,
        "val": val,
    }


def compute_session_vp(
    df: pd.DataFrame, session_label: str = "date"
) -> pd.DataFrame:
    """Compute volume profile per trading session."""
    results = []
    for session, group in df.groupby(session_label):
        vp = compute_volume_profile(group)
        results.append({
            "session": session,
            "poc": vp["poc"],
            "vah": vp["vah"],
            "val": vp["val"],
            "va_range": (vp["vah"] - vp["val"]) if not np.isnan(vp["vah"]) else np.nan,
        })
    return pd.DataFrame(results)


def compute_vp_features(
    spot_price: float,
    strike: float,
    vp_result: Dict,
) -> Dict[str, float]:
    """Compute volume-profile-related features for a given strike.

    Args:
        spot_price: Current underlying price
        strike: Option strike price
        vp_result: Output from compute_volume_profile()

    Returns:
        dict of VP features
    """
    poc = vp_result.get("poc", np.nan)
    vah = vp_result.get("vah", np.nan)
    val = vp_result.get("val", np.nan)

    features = {
        "dist_spot_to_poc": (spot_price - poc) / spot_price if not np.isnan(poc) else 0,
        "dist_strike_to_poc": (strike - poc) / strike if not np.isnan(poc) else 0,
        "dist_strike_to_vah": (strike - vah) / strike if not np.isnan(vah) else 0,
        "dist_strike_to_val": (strike - val) / strike if not np.isnan(val) else 0,
        "strike_above_vah": float(strike > vah) if not np.isnan(vah) else 0,
        "strike_below_val": float(strike < val) if not np.isnan(val) else 0,
        "spot_above_poc": float(spot_price > poc) if not np.isnan(poc) else 0,
    }
    return features
