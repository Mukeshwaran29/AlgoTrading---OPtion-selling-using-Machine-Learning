"""Strategy rules and filters for trade candidate generation."""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List
from app.core.enums import StrategyType, MarketRegime


def filter_by_probability(
    df: pd.DataFrame, threshold: float = 0.70
) -> pd.DataFrame:
    """Filter options by model probability threshold."""
    return df[df.get("pred_prob", df.get("model_prob", 0)) >= threshold].copy()


def filter_by_iv_rank(
    df: pd.DataFrame, min_rank: float = 0.20
) -> pd.DataFrame:
    """Filter by IV rank (avoid low IV environments)."""
    return df[df.get("iv_rank", 0.5) >= min_rank].copy()


def filter_by_liquidity(
    df: pd.DataFrame, min_liquidity: float = 0.50
) -> pd.DataFrame:
    """Filter by liquidity score."""
    return df[df.get("liquidity_score", 0) >= min_liquidity].copy()


def select_strategy_for_regime(
    regime: MarketRegime, model_probability: float
) -> Optional[StrategyType]:
    """Select appropriate strategy based on market regime and ML confidence."""
    if model_probability < 0.70:
        return None  # No trade if confidence is too low

    if regime == MarketRegime.BULLISH:
        return StrategyType.BULL_PUT_SPREAD
    elif regime == MarketRegime.BEARISH:
        return StrategyType.BEAR_CALL_SPREAD
    elif regime == MarketRegime.RANGE_BOUND:
        return StrategyType.IRON_CONDOR
    elif regime == MarketRegime.VOLATILE:
        # Only trade if probability is very high
        if model_probability >= 0.85:
            return StrategyType.BULL_PUT_SPREAD
        return None

    return None


def generate_signals(
    chain_df: pd.DataFrame,
    spot_df: pd.DataFrame,
    spot_price: float,
    regime: MarketRegime,
    model_probabilities: Dict,
    config: Optional[Dict] = None,
) -> pd.DataFrame:
    """Generate trade signals from option chain + model predictions.

    Args:
        chain_df: Option chain dataframe
        spot_df: Recent spot price data
        spot_price: Current underlying price
        regime: Current market regime
        model_probabilities: Dict mapping (strike, option_type) to probability
        config: Optional config overrides

    Returns:
        DataFrame with trade candidates sorted by confidence
    """
    if config is None:
        config = {}

    threshold = config.get("probability_threshold", 0.70)
    min_iv = config.get("min_iv_rank", 0.20)
    min_liq = config.get("min_liquidity", 0.50)
    spread_width = config.get("spread_width", 500)
    dte_min = config.get("dte_min", 1)
    dte_max = config.get("dte_max", 7)

    # Filter by DTE
    if "dte" in chain_df.columns:
        chain_df = chain_df[
            (chain_df["dte"] >= dte_min) & (chain_df["dte"] <= dte_max)
        ]

    # Add model predictions
    chain_df["pred_prob"] = chain_df.apply(
        lambda row: model_probabilities.get(
            (row["strike"], row["option_type"]), 0.5
        ),
        axis=1,
    )

    # Determine strategy
    strategy = select_strategy_for_regime(regime, threshold)
    if strategy is None:
        return pd.DataFrame()

    signals = []

    if strategy == StrategyType.BULL_PUT_SPREAD:
        puts = chain_df[chain_df["option_type"] == "PE"].copy()
        puts = puts[puts["strike"] < spot_price].sort_values("strike", ascending=False)

        for _, row in puts.iterrows():
            if row["pred_prob"] < threshold:
                continue
            signals.append({
                "symbol": "NIFTY",
                "strategy_type": strategy.value,
                "strike": row["strike"],
                "option_type": "PE",
                "model_probability": row["pred_prob"],
                "iv_rank": row.get("iv_rank", 0.5),
                "liquidity_score": row.get("liquidity_score", 0.5),
                "premium": row.get("premium", row.get("ltp", 0)),
                "iv": row.get("iv", 0),
                "dte": row.get("dte", 0),
                "regime": regime.value,
            })

    elif strategy == StrategyType.BEAR_CALL_SPREAD:
        calls = chain_df[chain_df["option_type"] == "CE"].copy()
        calls = calls[calls["strike"] > spot_price].sort_values("strike", ascending=True)

        for _, row in calls.iterrows():
            if row["pred_prob"] < threshold:
                continue
            signals.append({
                "symbol": "NIFTY",
                "strategy_type": strategy.value,
                "strike": row["strike"],
                "option_type": "CE",
                "model_probability": row["pred_prob"],
                "iv_rank": row.get("iv_rank", 0.5),
                "liquidity_score": row.get("liquidity_score", 0.5),
                "premium": row.get("premium", row.get("ltp", 0)),
                "iv": row.get("iv", 0),
                "dte": row.get("dte", 0),
                "regime": regime.value,
            })

    elif strategy == StrategyType.IRON_CONDOR:
        puts = chain_df[chain_df["option_type"] == "PE"]
        calls = chain_df[chain_df["option_type"] == "CE"]

        best_put = puts[puts["pred_prob"] >= threshold].sort_values(
            "strike", ascending=False
        )
        best_call = calls[calls["pred_prob"] >= threshold].sort_values(
            "strike", ascending=True
        )

        if len(best_put) > 0 and len(best_call) > 0:
            signals.append({
                "symbol": "NIFTY",
                "strategy_type": strategy.value,
                "put_strike": best_put.iloc[0]["strike"],
                "call_strike": best_call.iloc[0]["strike"],
                "put_probability": best_put.iloc[0]["pred_prob"],
                "call_probability": best_call.iloc[0]["pred_prob"],
                "regime": regime.value,
            })

    return pd.DataFrame(signals)
