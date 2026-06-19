"""Tests for strategy engine modules."""

import pytest
from app.strategy.structures import (
    create_bull_put_spread,
    create_bear_call_spread,
    create_iron_condor,
)
from app.strategy.position_sizing import risk_budget_position_size, kelly_fraction
from app.strategy.exits import ExitManager


def test_bull_put_spread():
    structure = create_bull_put_spread(
        spot=24500, short_strike=24200, width=300,
        premium_short=150, premium_long=50, lot_size=75,
    )
    assert structure.max_credit > 0
    assert structure.max_loss > 0
    assert structure.is_defined_risk


def test_bear_call_spread():
    structure = create_bear_call_spread(
        spot=24500, short_strike=24800, width=300,
        premium_short=120, premium_long=40, lot_size=75,
    )
    assert structure.max_credit > 0
    assert structure.max_loss > 0


def test_iron_condor():
    structure = create_iron_condor(
        spot=24500,
        put_short_strike=24200, put_long_strike=23900,
        call_short_strike=24800, call_long_strike=25100,
        premium_put_short=120, premium_put_long=40,
        premium_call_short=100, premium_call_long=35,
        lot_size=75,
    )
    assert structure.max_credit > 0
    assert structure.max_loss > 0


def test_position_sizing():
    lots = risk_budget_position_size(
        capital=1_000_000, risk_per_trade_pct=0.02,
        trade_max_loss=30000,
    )
    assert lots >= 1


def test_exit_manager():
    mgr = ExitManager(profit_target_pct=0.50, stop_loss_pct=1.50)
    should_exit, reason = mgr.should_exit(
        entry_credit=10000, current_premium=3000,
        dte_remaining=3, entry_probability=0.80, current_probability=0.75,
    )
    assert should_exit  # Profit target should be hit (3000 is < 50% of 10000)
    assert reason == "PROFIT_TARGET"
