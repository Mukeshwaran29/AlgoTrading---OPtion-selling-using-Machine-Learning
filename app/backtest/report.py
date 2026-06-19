"""Backtest report generation and visualization."""

import pandas as pd
import numpy as np
from typing import Dict, List
from app.core.metrics import compute_monthly_returns
from app.core.utils import format_currency, format_pct


def generate_backtest_summary(results: Dict) -> str:
    """Generate a text summary of backtest results."""
    lines = [
        "=" * 60,
        "BACKTEST RESULTS SUMMARY",
        "=" * 60,
        f"Strategy: {results.get('config', {}).get('strategy_type', 'N/A')}",
        f"Period: {results.get('config', {}).get('start_date', 'N/A')} to "
        f"{results.get('config', {}).get('end_date', 'N/A')}",
        f"Initial Capital: {format_currency(results.get('config', {}).get('initial_capital', 0))}",
        "",
        "--- Performance ---",
        f"Total Return: {format_pct(results.get('total_return', 0))}",
        f"CAGR: {format_pct(results.get('cagr', 0))}",
        f"Sharpe Ratio: {results.get('sharpe_ratio', 0):.2f}",
        f"Sortino Ratio: {results.get('sortino_ratio', 0):.2f}",
        f"Max Drawdown: {format_pct(abs(results.get('max_drawdown', 0)))}",
        f"Calmar Ratio: {results.get('calmar_ratio', 0):.2f}",
        "",
        "--- Trade Statistics ---",
        f"Total Trades: {results.get('num_trades', 0)}",
        f"Win Rate: {format_pct(results.get('win_rate', 0))}",
        f"Profit Factor: {results.get('profit_factor', 0):.2f}",
        f"Expectancy: {format_currency(results.get('expectancy', 0))}",
        f"Avg Win: {format_currency(results.get('avg_win', 0))}",
        f"Avg Loss: {format_currency(results.get('avg_loss', 0))}",
        "=" * 60,
    ]
    return "\n".join(lines)


def trades_to_dataframe(trades: List[Dict]) -> pd.DataFrame:
    """Convert trades list to DataFrame."""
    if not trades:
        return pd.DataFrame()
    return pd.DataFrame(trades)


def equity_to_dataframe(equity: List[Dict]) -> pd.DataFrame:
    """Convert equity curve list to DataFrame."""
    if not equity:
        return pd.DataFrame()
    return pd.DataFrame(equity)
