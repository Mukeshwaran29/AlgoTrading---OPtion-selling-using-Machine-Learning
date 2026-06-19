"""Orchestrated feature pipeline: takes raw data, produces model-ready feature set."""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict
from app.features.market_features import compute_all_market_features
from app.features.greeks import compute_moneyness, compute_iv_rank
from app.features.volume_profile import (
    compute_volume_profile,
    compute_vp_features,
)
from app.features.gamma_features import compute_gamma_features
from app.features.cvd_features import compute_cvd_features
from app.features.labels import compute_all_labels


# Standard feature columns used for ML training
FEATURE_COLUMNS = [
    "moneyness",
    "dte",
    "iv",
    "iv_rank",
    "delta",
    "gamma",
    "theta",
    "vega",
    "oi",
    "oi_change",
    "volume",
    "liquidity_score",
    "dist_spot_to_poc",
    "dist_strike_to_poc",
    "dist_strike_to_vah",
    "dist_strike_to_val",
    "net_gamma_exposure",
    "gamma_wall_distance",
    "gamma_concentration",
    "gamma_flip_detected",
    "cvd",
    "cvd_slope",
    "price_cvd_divergence",
    "rv_10",
    "atr_pct",
    "trend_strength",
    "return_5",
    "return_10",
    "gap_pct",
]


def build_feature_row(
    spot: float,
    strike: float,
    option_type: str,
    dte: int,
    iv: float,
    delta: float,
    gamma: float,
    theta: float,
    vega: float,
    oi: int,
    oi_change: int,
    volume: int,
    bid: float,
    ask: float,
    vp_result: dict,
    gamma_features: dict,
    cvd_features: dict,
    market_features: dict,
    iv_history: Optional[np.ndarray] = None,
) -> Dict[str, float]:
    """Build a single feature row for one option contract.

    This is the core feature construction function used for both
    training and live inference.
    """
    features = {}

    # Core option features
    features["moneyness"] = compute_moneyness(spot, strike, option_type)
    features["dte"] = dte
    features["iv"] = iv
    features["iv_rank"] = (
        compute_iv_rank(iv, iv_history) if iv_history is not None else 0.5
    )
    features["delta"] = delta
    features["gamma"] = gamma
    features["theta"] = theta
    features["vega"] = vega
    features["oi"] = np.log(max(oi, 1))
    features["oi_change"] = oi_change
    features["volume"] = np.log(max(volume, 1))
    features["liquidity_score"] = 1.0 - min(
        1.0, (ask - bid) / max(premium := (bid + ask) / 2, 1)
    ) if bid and ask else 0.5

    # Volume profile features
    vp_feats = compute_vp_features(spot, strike, vp_result)
    features.update(vp_feats)

    # Gamma features
    features.update({
        k: gamma_features.get(k, 0.0)
        for k in ["net_gamma_exposure", "gamma_wall_distance",
                   "gamma_concentration", "gamma_flip_detected"]
    })

    # CVD features
    features.update({
        k: cvd_features.get(k, 0.0)
        for k in ["cvd", "cvd_slope", "price_cvd_divergence"]
    })

    # Market features
    features.update({
        k: market_features.get(k, 0.0)
        for k in ["rv_10", "atr_pct", "trend_strength", "return_5",
                   "return_10", "gap_pct"]
    })

    return features


def build_training_dataset(
    options_df: pd.DataFrame,
    spot_df: pd.DataFrame,
    include_labels: bool = True,
) -> pd.DataFrame:
    """Build a complete training dataset from historical option and spot data."""
    print(f"[Features] Building training dataset from {len(options_df)} option records...")

    # Compute market features
    spot_feat = compute_all_market_features(spot_df)

    # Compute volume profile per session
    spot_vp = {}
    for date in spot_df["timestamp"].dt.date.unique():
        day_data = spot_df[spot_df["timestamp"].dt.date == date]
        vp_result = compute_volume_profile(day_data)
        spot_vp[date] = vp_result

    # Compute labels
    if include_labels:
        options_df = compute_all_labels(options_df, spot_df)

    rows = []
    for _, row in options_df.iterrows():
        date = row["timestamp"].date() if hasattr(row["timestamp"], "date") else row["timestamp"]

        vp_result = spot_vp.get(date, {})
        gamma_feats = {
            "net_gamma_exposure": 0.0,
            "gamma_wall_distance": 0.0,
            "gamma_concentration": 0.0,
            "gamma_flip_detected": 0.0,
        }
        cvd_feats = {
            "cvd": 0.0,
            "cvd_slope": 0.0,
            "price_cvd_divergence": 0.0,
        }

        # Get market features for this date
        spot_row = spot_feat[spot_feat["timestamp"].dt.date == date]
        market_feats = spot_row.iloc[-1].to_dict() if len(spot_row) > 0 else {}

        feat = build_feature_row(
            spot=row.get("underlying", row.get("ltp", 0)),
            strike=row["strike"],
            option_type=row["option_type"],
            dte=row.get("dte", (row["expiry"] - row["timestamp"]).days),
            iv=row.get("iv", 0.15),
            delta=row.get("delta", 0),
            gamma=row.get("gamma", 0),
            theta=row.get("theta", 0),
            vega=row.get("vega", 0),
            oi=row.get("open_interest", 0),
            oi_change=row.get("oi_change", 0),
            volume=row.get("volume", 0),
            bid=row.get("bid", 0),
            ask=row.get("ask", 0),
            vp_result=vp_result,
            gamma_features=gamma_feats,
            cvd_features=cvd_feats,
            market_features=market_feats,
        )

        feat["timestamp"] = row["timestamp"]
        feat["strike"] = row["strike"]
        feat["option_type"] = row["option_type"]
        feat["expiry"] = row["expiry"]

        if include_labels and "expired_worthless" in row:
            feat["expired_worthless"] = row["expired_worthless"]
        if include_labels and "range_contained" in row:
            feat["range_contained"] = row["range_contained"]

        rows.append(feat)

    return pd.DataFrame(rows)
