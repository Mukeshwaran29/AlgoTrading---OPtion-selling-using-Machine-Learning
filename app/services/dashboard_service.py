"""Dashboard data service for Streamlit frontend."""

from typing import Dict, List, Optional
from app.data.storage import DataStore
from app.db.session import get_sync_session
from app.db.models import Trade, TradeSignal, ModelRegistry
from app.risk.portfolio_risk import PortfolioRiskManager


class DashboardService:
    """Provides data to the Streamlit frontend."""

    def __init__(self):
        self.store = DataStore()
        self.portfolio = PortfolioRiskManager()

    def get_latest_signals(self, limit: int = 10) -> List[Dict]:
        """Get latest trade signals."""
        session = get_sync_session()
        try:
            signals = (
                session.query(TradeSignal)
                .order_by(TradeSignal.timestamp.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": s.id,
                    "timestamp": str(s.timestamp),
                    "strategy_type": s.strategy_type,
                    "model_probability": s.model_probability,
                    "regime": s.regime,
                    "approved": s.approved,
                }
                for s in signals
            ]
        finally:
            session.close()

    def get_open_trades(self) -> List[Dict]:
        """Get currently open trades."""
        session = get_sync_session()
        try:
            trades = (
                session.query(Trade)
                .filter(Trade.status.in_(["OPEN", "PENDING"]))
                .all()
            )
            return [
                {
                    "id": t.id,
                    "strategy_type": t.strategy_type,
                    "entry_time": str(t.entry_time) if t.entry_time else "",
                    "entry_price": t.entry_price,
                    "pnl": t.pnl,
                    "pnl_pct": t.pnl_pct,
                    "margin_used": t.margin_used,
                }
                for t in trades
            ]
        finally:
            session.close()

    def get_backtest_results(self) -> Optional[Dict]:
        """Get latest backtest results from stored data."""
        df = self.store.load_features("backtest_results")
        if len(df) == 0:
            return None
        return df.to_dict("records")[-1] if len(df) > 0 else None

    def get_portfolio_summary(self) -> Dict:
        """Get portfolio summary for dashboard."""
        return {
            "capital": self.portfolio.capital,
            "peak": self.portfolio.peak_capital,
            "drawdown": (
                (self.portfolio.peak_capital - self.portfolio.capital)
                / self.portfolio.peak_capital * 100
            ),
            "daily_pnl": self.portfolio.daily_pnl,
        }
