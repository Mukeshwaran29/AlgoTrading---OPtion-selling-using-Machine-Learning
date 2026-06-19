"""Tests for risk engine modules."""

import pytest
from app.risk.limits import PositionLimitChecker, PortfolioRiskChecker, RiskLimits
from app.risk.kill_switch import KillSwitch


def test_position_limits():
    checker = PositionLimitChecker()
    result = checker.check_spread_width(500)
    assert result.passed

    result = checker.check_spread_width(5000)
    assert not result.passed


def test_portfolio_limits():
    checker = PortfolioRiskChecker(capital=1_000_000)
    results = checker.check_all(
        current_margin=200_000,
        additional_margin=50_000,
        current_positions=3,
        today_pnl=-10_000,
    )
    assert all(r.passed for r in results)


def test_margin_exceeded():
    checker = PortfolioRiskChecker(capital=1_000_000)
    result = checker.check_margin_usage(
        current_margin=500_000, additional_margin=200_000
    )
    assert not result.passed  # 70% utilization exceeds 40% limit


def test_kill_switch():
    ks = KillSwitch()
    assert not ks.is_engaged

    ks.engage("Test emergency")
    assert ks.is_engaged
    assert not ks.check_before_trade()

    ks.disengage()
    assert not ks.is_engaged
