"""Performance metrics calculation for backtest and live evaluation.

Provides standard financial metrics: CAGR, Sharpe, Sortino, drawdown, etc.
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional


def compute_cagr(equity_curve: pd.Series) -> float:
    """Compute Compound Annual Growth Rate."""
    total_return = equity_curve.iloc[-1] / equity_curve.iloc[0]
    years = len(equity_curve) / 252  # Approximate trading days
    if years <= 0:
        return 0.0
    return float((total_return ** (1 / years)) - 1)


def compute_sharpe_ratio(
    daily_returns: pd.Series, risk_free_rate: float = 0.07
) -> float:
    """Compute annualized Sharpe ratio."""
    excess = daily_returns - risk_free_rate / 252
    if daily_returns.std() == 0:
        return 0.0
    return float(np.sqrt(252) * excess.mean() / daily_returns.std())


def compute_sortino_ratio(
    daily_returns: pd.Series, risk_free_rate: float = 0.07, target: float = 0.0
) -> float:
    """Compute annualized Sortino ratio (downside deviation only)."""
    excess = daily_returns - risk_free_rate / 252
    downside = daily_returns[daily_returns < target]
    if len(downside) == 0 or downside.std() == 0:
        return 0.0
    return float(np.sqrt(252) * excess.mean() / downside.std())


def compute_max_drawdown(equity_curve: pd.Series) -> float:
    """Compute maximum drawdown percentage."""
    rolling_max = equity_curve.cummax()
    drawdown = (equity_curve - rolling_max) / rolling_max
    return float(drawdown.min())


def compute_calmar_ratio(equity_curve: pd.Series) -> float:
    """Compute Calmar ratio (CAGR / Max Drawdown)."""
    cagr = compute_cagr(equity_curve)
    mdd = abs(compute_max_drawdown(equity_curve))
    if mdd == 0:
        return 0.0
    return cagr / mdd


def _ensure_pnl(trades: pd.DataFrame) -> bool:
    """Check if trades has pnl column and is non-empty."""
    return len(trades) > 0 and "pnl" in trades.columns


def compute_win_rate(trades: pd.DataFrame) -> float:
    """Compute win rate from trades dataframe with 'pnl' column."""
    if not _ensure_pnl(trades):
        return 0.0
    return float((trades["pnl"] > 0).sum() / len(trades))


def compute_profit_factor(trades: pd.DataFrame) -> float:
    """Compute profit factor (gross profit / gross loss)."""
    if not _ensure_pnl(trades):
        return 0.0
    gross_profit = trades.loc[trades["pnl"] > 0, "pnl"].sum()
    gross_loss = abs(trades.loc[trades["pnl"] < 0, "pnl"].sum())
    if gross_loss == 0:
        return float("inf") if gross_profit > 0 else 0.0
    return float(gross_profit / gross_loss)


def compute_expectancy(trades: pd.DataFrame) -> float:
    """Compute average expectancy per trade."""
    if not _ensure_pnl(trades):
        return 0.0
    return float(trades["pnl"].mean())


def compute_avg_win_loss(trades: pd.DataFrame) -> tuple:
    """Return (avg_win, avg_loss)."""
    if not _ensure_pnl(trades):
        return 0.0, 0.0
    wins = trades.loc[trades["pnl"] > 0, "pnl"]
    losses = trades.loc[trades["pnl"] < 0, "pnl"]
    avg_win = float(wins.mean()) if len(wins) > 0 else 0.0
    avg_loss = float(losses.mean()) if len(losses) > 0 else 0.0
    return avg_win, avg_loss


def compute_monthly_returns(daily_returns: pd.Series) -> pd.DataFrame:
    """Compute monthly returns heatmap."""
    df = daily_returns.to_frame("daily_return")
    df["year"] = df.index.year
    df["month"] = df.index.month
    monthly = df.groupby(["year", "month"])["daily_return"].apply(
        lambda x: (1 + x).prod() - 1
    )
    return monthly.unstack(level=1)


def compute_all_metrics(
    equity_curve: pd.Series,
    daily_returns: pd.Series,
    trades: pd.DataFrame,
    risk_free_rate: float = 0.07,
) -> Dict[str, float]:
    """Compute all standard performance metrics."""
    metrics = {
        "total_return": float((equity_curve.iloc[-1] / equity_curve.iloc[0]) - 1),
        "cagr": compute_cagr(equity_curve),
        "sharpe_ratio": compute_sharpe_ratio(daily_returns, risk_free_rate),
        "sortino_ratio": compute_sortino_ratio(daily_returns, risk_free_rate),
        "max_drawdown": compute_max_drawdown(equity_curve),
        "calmar_ratio": compute_calmar_ratio(equity_curve),
        "win_rate": compute_win_rate(trades),
        "profit_factor": compute_profit_factor(trades),
        "expectancy": compute_expectancy(trades),
        "avg_win": compute_avg_win_loss(trades)[0],
        "avg_loss": compute_avg_win_loss(trades)[1],
        "num_trades": len(trades),
    }
    return metrics
