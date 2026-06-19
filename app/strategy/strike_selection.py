"""Strike selection logic for defined-risk option selling strategies."""

import pandas as pd
import numpy as np
from typing import Optional, Tuple
from app.core.enums import StrategyType


def find_short_put_strike(
    chain_df: pd.DataFrame,
    spot: float,
    probability_threshold: float = 0.70,
    min_iv_rank: float = 0.20,
    max_width: float = 500,
) -> Optional[float]:
    """Find best short put strike for bull put spread.

    Selects the highest-strike OTM put that meets safety criteria.
    """
    puts = chain_df[chain_df["option_type"] == "PE"].copy()
    puts = puts[puts["strike"] < spot].sort_values("strike", ascending=False)

    for _, row in puts.iterrows():
        prob = row.get("pred_prob", row.get("model_prob", 0.5))
        iv_rank = row.get("iv_rank", 0.5)

        if prob >= probability_threshold and iv_rank >= min_iv_rank:
            return row["strike"]

    # Fallback: return first OTM strike
    return puts["strike"].iloc[0] if len(puts) > 0 else None


def find_short_call_strike(
    chain_df: pd.DataFrame,
    spot: float,
    probability_threshold: float = 0.70,
    min_iv_rank: float = 0.20,
) -> Optional[float]:
    """Find best short call strike for bear call spread.

    Selects the lowest-strike OTM call that meets safety criteria.
    """
    calls = chain_df[chain_df["option_type"] == "CE"].copy()
    calls = calls[calls["strike"] > spot].sort_values("strike", ascending=True)

    for _, row in calls.iterrows():
        prob = row.get("pred_prob", row.get("model_prob", 0.5))
        iv_rank = row.get("iv_rank", 0.5)

        if prob >= probability_threshold and iv_rank >= min_iv_rank:
            return row["strike"]

    return calls["strike"].iloc[0] if len(calls) > 0 else None


def select_iron_condor_strikes(
    chain_df: pd.DataFrame,
    spot: float,
    probability_threshold: float = 0.70,
    put_width: float = 500,
    call_width: float = 500,
) -> Optional[Tuple[float, float, float, float]]:
    """Find strikes for iron condor.

    Returns (put_short, put_long, call_short, call_long) or None.
    """
    put_short = find_short_put_strike(chain_df, spot, probability_threshold)
    if put_short is None:
        return None

    call_short = find_short_call_strike(chain_df, spot, probability_threshold)
    if call_short is None:
        return None

    if call_short - put_short < 1000:  # Minimum width between wings
        return None

    put_long = put_short - put_width
    call_long = call_short + call_width

    return (put_short, put_long, call_short, call_long)


def get_premiums_for_strikes(
    chain_df: pd.DataFrame, strikes: list
) -> dict:
    """Get premium (mid price) for specific strikes."""
    premiums = {}
    for strike in strikes:
        for opt_type in ["CE", "PE"]:
            row = chain_df[
                (chain_df["strike"] == strike)
                & (chain_df["option_type"] == opt_type)
            ]
            if len(row) > 0:
                r = row.iloc[0]
                bid = r.get("bid", 0)
                ask = r.get("ask", 0)
                premiums[f"{strike}_{opt_type}"] = {
                    "bid": bid,
                    "ask": ask,
                    "mid": (bid + ask) / 2 if bid and ask else r.get("premium", 0),
                    "ltp": r.get("ltp", r.get("premium", 0)),
                }
    return premiums
