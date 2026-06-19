"""Tests for backtesting engine."""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from app.data.schemas import BacktestRequest
from app.backtest.engine import BacktestEngine
from app.backtest.commissions import apply_commissions


@pytest.fixture
def sample_spot_data():
    dates = pd.date_range("2025-01-01", periods=30, freq="B")
    return pd.DataFrame({
        "timestamp": dates,
        "close": 24500 + np.cumsum(np.random.normal(0, 50, 30)),
        "high": 24500 + np.cumsum(np.random.normal(0, 50, 30)) + 100,
        "low": 24500 + np.cumsum(np.random.normal(0, 50, 30)) - 100,
    })


@pytest.fixture
def sample_chain_data():
    dates = pd.date_range("2025-01-01", periods=30, freq="B")
    rows = []
    for date in dates:
        expiry = date + timedelta(days=7 - date.weekday())
        for strike in [24000, 24200, 24400, 24600, 24800, 25000]:
            for opt_type in ["CE", "PE"]:
                rows.append({
                    "timestamp": date,
                    "expiry": expiry,
                    "strike": strike,
                    "option_type": opt_type,
                    "premium": np.random.uniform(50, 300),
                    "iv": np.random.uniform(0.08, 0.20),
                    "ltp": np.random.uniform(50, 300),
                    "dte": (expiry - date).days,
                    "bid": 50,
                    "ask": 55,
                    "volume": 10000,
                    "open_interest": 500000,
                })
    return pd.DataFrame(rows)


def test_backtest_engine(sample_spot_data, sample_chain_data):
    config = BacktestRequest(
        symbol="NIFTY",
        initial_capital=1_000_000,
        start_date="2025-01-01",
        end_date="2025-01-30",
        strategy_type="BULL_PUT_SPREAD",
        spread_width=500,
        dte_min=1,
        dte_max=10,
        probability_threshold=0.50,
        max_concurrent=3,
    )
    engine = BacktestEngine(config)
    results = engine.run(sample_spot_data, sample_chain_data)

    assert "total_return" in results
    assert "sharpe_ratio" in results
    assert "max_drawdown" in results
    assert "trades" in results
    assert "equity_curve" in results


def test_commissions():
    pnl = apply_commissions(10000, lot_size=75, commission_per_lot=50)
    assert pnl < 10000  # Fees reduce P&L
