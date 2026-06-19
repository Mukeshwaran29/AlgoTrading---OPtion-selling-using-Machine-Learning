"""Portfolio-level risk aggregation and monitoring."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from app.core.enums import StrategyType
from app.config import settings


@dataclass
class PortfolioSnapshot:
    """Current portfolio state."""
    total_capital: float = settings.initial_capital
    used_margin: float = 0.0
    free_margin: float = field(init=False)
    open_positions: int = 0
    total_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    daily_pnl: float = 0.0
    peak_capital: float = settings.initial_capital
    current_drawdown: float = 0.0
    margin_utilization_pct: float = 0.0
    position_breakdown: Dict[str, List] = field(default_factory=dict)

    def __post_init__(self):
        self.free_margin = self.total_capital - self.used_margin
        self.margin_utilization_pct = (
            self.used_margin / self.total_capital * 100
            if self.total_capital > 0 else 0
        )
        self.current_drawdown = (
            (self.peak_capital - self.total_capital) / self.peak_capital
            if self.peak_capital > 0 else 0
        )


class PortfolioRiskManager:
    """Manages portfolio-level risk monitoring and alerts."""

    def __init__(self, capital: float = settings.initial_capital):
        self.capital = capital
        self.peak_capital = capital
        self.positions: Dict = {}
        self.daily_pnl = 0.0
        self.weekly_pnl = 0.0

    def get_snapshot(self) -> PortfolioSnapshot:
        """Get current portfolio snapshot."""
        total_margin = sum(
            p.get("margin", 0) for p in self.positions.values()
        )
        return PortfolioSnapshot(
            total_capital=self.capital,
            used_margin=total_margin,
            open_positions=len(self.positions),
            total_pnl=self.capital - settings.initial_capital,
            daily_pnl=self.daily_pnl,
            peak_capital=self.peak_capital,
        )

    def update_pnl(self, pnl: float):
        """Update portfolio P&L and check for new peak."""
        self.capital += pnl
        self.daily_pnl += pnl
        self.weekly_pnl += pnl
        if self.capital > self.peak_capital:
            self.peak_capital = self.capital

    def reset_daily(self):
        """Reset daily P&L counter."""
        self.daily_pnl = 0.0

    def reset_weekly(self):
        """Reset weekly P&L counter."""
        self.weekly_pnl = 0.0
