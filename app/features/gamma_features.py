"""Gamma exposure analysis: per-strike gamma, net GEX, gamma walls, flips.

Gamma exposure (GEX) measures how dealer hedging activity impacts
market dynamics around strike prices.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Tuple


def compute_gamma_exposure(
    options_df: pd.DataFrame,
    spot_price: float,
    lot_size: int = 75,
) -> pd.DataFrame:
    """Compute gamma exposure per strike across all options.

    Args:
        options_df: DataFrame with columns [strike, gamma, open_interest, option_type]
        spot_price: Current underlying price
        lot_size: Contract lot size

    Returns:
        DataFrame with gamma exposure aggregated by strike
    """
    df = options_df.copy()
    df["gamma_exposure"] = df["gamma"] * df["open_interest"] * lot_size * spot_price

    agg = (
        df.groupby("strike", as_index=False)
        .agg(
            total_gamma_exposure=("gamma_exposure", "sum"),
            call_gamma=(
                "gamma_exposure",
                lambda x: x[df.loc[x.index, "option_type"] == "CE"].sum(),
            ),
            put_gamma=(
                "gamma_exposure",
                lambda x: x[df.loc[x.index, "option_type"] == "PE"].sum(),
            ),
            total_oi=("open_interest", "sum"),
        )
        .sort_values("strike")
        .reset_index(drop=True)
    )

    agg["cum_gamma"] = agg["total_gamma_exposure"].cumsum()
    agg["net_gamma"] = agg["call_gamma"] - agg["put_gamma"]
    return agg


def find_gamma_wall(gamma_df: pd.DataFrame, spot_price: float) -> Tuple[float, float]:
    """Find the nearest significant gamma wall.

    Returns:
        (wall_strike, wall_strength)
    """
    if gamma_df.empty:
        return np.nan, 0.0

    # The gamma wall is the strike with highest absolute gamma exposure
    wall_idx = gamma_df["total_gamma_exposure"].abs().idxmax()
    wall_strike = gamma_df.loc[wall_idx, "strike"]
    wall_strength = abs(gamma_df.loc[wall_idx, "total_gamma_exposure"])
    return float(wall_strike), float(wall_strength)


def detect_gamma_flip(gamma_df: pd.DataFrame) -> bool:
    """Detect if net gamma flips sign around current price (danger zone)."""
    if gamma_df.empty or len(gamma_df) < 3:
        return False

    # Check if net gamma switches sign between consecutive strikes
    signs = np.sign(gamma_df["net_gamma"].values)
    flips = np.sum(signs[1:] != signs[:-1])
    return flips >= 2


def compute_gamma_features(
    options_df: pd.DataFrame,
    spot_price: float,
    lot_size: int = 75,
) -> Dict[str, float]:
    """Compute comprehensive gamma features for the option chain.

    Returns:
        dict of gamma-related features
    """
    gamma_df = compute_gamma_exposure(options_df, spot_price, lot_size)

    if gamma_df.empty:
        return {
            "net_gamma_exposure": 0.0,
            "abs_gamma_exposure": 0.0,
            "gamma_wall_strike": np.nan,
            "gamma_wall_distance": np.nan,
            "gamma_flip_detected": 0.0,
            "gamma_concentration": 0.0,
        }

    wall_strike, wall_strength = find_gamma_wall(gamma_df, spot_price)

    # Gamma concentration: percentage of GEX in nearest 3 strikes around spot
    gamma_df["dist_from_spot"] = (gamma_df["strike"] - spot_price).abs()
    nearby = gamma_df.nsmallest(3, "dist_from_spot")
    total_gex = gamma_df["total_gamma_exposure"].abs().sum()
    nearby_gex = nearby["total_gamma_exposure"].abs().sum()
    concentration = nearby_gex / total_gex if total_gex > 0 else 0.0

    features = {
        "net_gamma_exposure": float(gamma_df["net_gamma"].sum()),
        "abs_gamma_exposure": float(gamma_df["total_gamma_exposure"].abs().sum()),
        "gamma_wall_strike": float(wall_strike) if not np.isnan(wall_strike) else 0.0,
        "gamma_wall_distance": float(
            (wall_strike - spot_price) / spot_price
        ) if not np.isnan(wall_strike) else 0.0,
        "gamma_flip_detected": float(detect_gamma_flip(gamma_df)),
        "gamma_concentration": float(concentration),
    }
    return features
