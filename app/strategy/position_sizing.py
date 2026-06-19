"""Position sizing based on risk budget and Kelly criterion."""

import numpy as np
from typing import Optional


def kelly_fraction(win_rate: float, avg_win: float, avg_loss: float) -> float:
    """Compute Kelly fraction for position sizing.

    f* = (p * b - q) / b
    where p = win rate, q = loss rate, b = win/loss ratio
    """
    if avg_loss == 0:
        return 0.0
    b = abs(avg_win / avg_loss)
    q = 1 - win_rate
    return max(0, (win_rate * b - q) / b) if b > 0 else 0.0


def risk_budget_position_size(
    capital: float,
    risk_per_trade_pct: float,
    trade_max_loss: float,
    max_position_pct: float = 0.20,
) -> float:
    """Compute position size based on risk budget.

    Args:
        capital: Total available capital
        risk_per_trade_pct: Risk per trade as decimal (e.g., 0.02 for 2%)
        trade_max_loss: Maximum loss for this specific trade
        max_position_pct: Maximum position size as % of capital

    Returns:
        Number of lots
    """
    risk_amount = capital * risk_per_trade_pct
    max_position = capital * max_position_pct

    if trade_max_loss <= 0:
        return 0

    lots_by_risk = risk_amount / trade_max_loss
    lots_by_position = max_position / trade_max_loss

    return max(1, int(min(lots_by_risk, lots_by_position)))


def half_kelly(
    win_rate: float, avg_win: float, avg_loss: float, capital: float
) -> float:
    """Compute half-Kelly position size (more conservative)."""
    full = kelly_fraction(win_rate, avg_win, avg_loss)
    return capital * full * 0.5


def compute_lot_size(
    capital: float,
    risk_per_trade: float,
    margin_per_lot: float,
    max_lots: int = 10,
) -> int:
    """Compute number of lots based on margin and risk constraints."""
    max_by_margin = int((capital * risk_per_trade) / max(margin_per_lot, 1))
    return min(max(1, max_by_margin), max_lots)
