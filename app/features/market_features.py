"""Market-level feature computation: returns, volatility, ATR, regime, etc."""

import pandas as pd
import numpy as np
from typing import Optional


def compute_returns(df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
    """Compute log returns and simple returns."""
    df = df.copy()
    df["log_return_1"] = np.log(df[price_col] / df[price_col].shift(1))
    df["return_1"] = df[price_col].pct_change(1)
    df["return_5"] = df[price_col].pct_change(5)
    df["return_10"] = df[price_col].pct_change(10)
    return df


def compute_volatility(df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
    """Compute rolling realized volatility."""
    df = df.copy()
    log_ret = np.log(df[price_col] / df[price_col].shift(1))
    df["rv_5"] = log_ret.rolling(5).std() * np.sqrt(252)
    df["rv_10"] = log_ret.rolling(10).std() * np.sqrt(252)
    df["rv_21"] = log_ret.rolling(21).std() * np.sqrt(252)
    return df


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """Compute Average True Range as a percentage of price."""
    df = df.copy()
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift(1)).abs()
    low_close = (df["low"] - df["close"].shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df["atr"] = true_range.rolling(period).mean()
    df["atr_pct"] = df["atr"] / df["close"]
    return df


def compute_regime_features(df: pd.DataFrame) -> pd.DataFrame:
    """Classify market regime: bullish, bearish, range-bound, volatile."""
    df = df.copy()
    # Trend using moving average cross
    df["sma_20"] = df["close"].rolling(20).mean()
    df["sma_50"] = df["close"].rolling(50).mean()

    # Trend strength
    df["trend_strength"] = (df["sma_20"] - df["sma_50"]) / df["sma_50"]

    # Regime classification
    conditions = [
        (df["trend_strength"] > 0.02) & (df["rv_10"] < 0.25),
        (df["trend_strength"] < -0.02) & (df["rv_10"] < 0.25),
        (df["rv_10"] >= 0.25),
    ]
    choices = ["BULLISH", "BEARISH", "VOLATILE"]
    df["regime"] = np.select(conditions, choices, default="RANGE_BOUND")

    # Range compression
    df["range_pct"] = (df["high"] - df["low"]) / df["close"]
    df["range_compression"] = df["range_pct"] / df["range_pct"].rolling(20).mean()
    return df


def compute_gap_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute gap between today's open and yesterday's close."""
    df = df.copy()
    df["gap_pct"] = (df["open"] - df["close"].shift(1)) / df["close"].shift(1)
    df["gap_abs"] = abs(df["gap_pct"])
    return df


def compute_all_market_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute all market-level features."""
    df = compute_returns(df)
    df = compute_volatility(df)
    df = compute_atr(df)
    df = compute_gap_features(df)
    if len(df) >= 50:
        df = compute_regime_features(df)
    return df
