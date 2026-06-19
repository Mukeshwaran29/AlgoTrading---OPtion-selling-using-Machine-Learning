"""Position-level and portfolio-level risk limits."""

from dataclasses import dataclass, field
from typing import Optional, Dict, List
from app.core.enums import RiskCheckResult
from app.config import settings


@dataclass
class RiskLimits:
    """All configurable risk limits for the trading system."""
    # Position-level
    max_risk_per_trade: float = field(
        default_factory=lambda: settings.risk_per_trade_pct / 100 * settings.initial_capital
    )
    max_spread_width: float = 1000.0
    min_net_credit: float = 100.0
    min_liquidity_score: float = 0.40
    max_bid_ask_spread_pct: float = 0.10
    max_premium_multiple_stop: float = 2.0

    # Portfolio-level
    max_margin_utilization_pct: float = field(
        default_factory=lambda: settings.max_margin_utilization_pct
    )
    max_concurrent_positions: int = field(
        default_factory=lambda: settings.max_concurrent_positions
    )
    max_exposure_per_expiry: float = 0.30
    max_directional_exposure: float = 0.20
    max_daily_loss: float = 0.05  # 5% of capital
    max_weekly_loss: float = 0.10  # 10% of capital
    max_drawdown: float = 0.15  # 15% from peak
    min_margin_buffer: float = 0.10  # 10% free margin required


class PositionLimitChecker:
    """Check position-level risk limits."""

    def __init__(self, limits: Optional[RiskLimits] = None):
        self.limits = limits or RiskLimits()

    def check_spread_width(self, width: float) -> RiskCheckResult:
        if width > self.limits.max_spread_width:
            return RiskCheckResult(False, f"Spread width {width} exceeds limit {self.limits.max_spread_width}")
        return RiskCheckResult(True)

    def check_net_credit(self, credit: float) -> RiskCheckResult:
        if credit < self.limits.min_net_credit:
            return RiskCheckResult(False, f"Net credit {credit} below minimum {self.limits.min_net_credit}")
        return RiskCheckResult(True)

    def check_liquidity(self, liquidity_score: float) -> RiskCheckResult:
        if liquidity_score < self.limits.min_liquidity_score:
            return RiskCheckResult(False, f"Liquidity {liquidity_score} below threshold {self.limits.min_liquidity_score}")
        return RiskCheckResult(True)

    def check_bid_ask(self, bid: float, ask: float) -> RiskCheckResult:
        if bid <= 0 or ask <= 0:
            return RiskCheckResult(False, "Invalid bid/ask prices")
        spread_pct = (ask - bid) / ((bid + ask) / 2)
        if spread_pct > self.limits.max_bid_ask_spread_pct:
            return RiskCheckResult(False, f"Bid-ask spread {spread_pct:.1%} too wide")
        return RiskCheckResult(True)


class PortfolioRiskChecker:
    """Check portfolio-level risk limits."""

    def __init__(
        self,
        capital: float = settings.initial_capital,
        limits: Optional[RiskLimits] = None,
    ):
        self.capital = capital
        self.limits = limits or RiskLimits()

    def check_margin_usage(
        self, current_margin: float, additional_margin: float = 0
    ) -> RiskCheckResult:
        total = current_margin + additional_margin
        utilization = total / self.capital * 100
        if utilization > self.limits.max_margin_utilization_pct:
            return RiskCheckResult(
                False,
                f"Margin utilization {utilization:.1f}% exceeds limit {self.limits.max_margin_utilization_pct}%",
            )
        return RiskCheckResult(True)

    def check_concurrent_positions(self, current: int) -> RiskCheckResult:
        if current >= self.limits.max_concurrent_positions:
            return RiskCheckResult(
                False,
                f"Concurrent positions {current} at limit {self.limits.max_concurrent_positions}",
            )
        return RiskCheckResult(True)

    def check_daily_loss(self, today_pnl: float) -> RiskCheckResult:
        max_loss = self.capital * self.limits.max_daily_loss
        if today_pnl < -max_loss:
            return RiskCheckResult(
                False,
                f"Daily loss {today_pnl:,.0f} exceeds limit {max_loss:,.0f}",
            )
        return RiskCheckResult(True)

    def check_drawdown(self, peak: float, current: float) -> RiskCheckResult:
        dd = (peak - current) / peak
        if dd > self.limits.max_drawdown:
            return RiskCheckResult(
                False,
                f"Drawdown {dd:.1%} exceeds limit {self.limits.max_drawdown:.1%}",
            )
        return RiskCheckResult(True)

    def check_all(
        self,
        current_margin: float,
        additional_margin: float,
        current_positions: int,
        today_pnl: float,
    ) -> List[RiskCheckResult]:
        results = [
            self.check_margin_usage(current_margin, additional_margin),
            self.check_concurrent_positions(current_positions),
            self.check_daily_loss(today_pnl),
        ]
        return results
