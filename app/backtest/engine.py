"""Parameterized backtesting engine for defined-risk option strategies."""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple
from app.core.enums import StrategyType, OptionType, MarketRegime
from app.core.metrics import compute_all_metrics
from app.core.calendar_utils import get_dte, get_nearest_expiries
from app.strategy.structures import (
    create_bull_put_spread,
    create_bear_call_spread,
    create_iron_condor,
    StrategyStructure,
)
from app.strategy.strike_selection import (
    find_short_put_strike, find_short_call_strike,
    get_premiums_for_strikes, select_iron_condor_strikes,
)
from app.backtest.fills import simulate_fill
from app.backtest.slippage import apply_slippage
from app.backtest.commissions import apply_commissions
from app.data.schemas import BacktestRequest


class BacktestEngine:
    """Event-driven backtester for option selling strategies."""

    def __init__(self, config: BacktestRequest):
        self.config = config
        self.results = []

    def run(
        self,
        spot_df: pd.DataFrame,
        chain_df: pd.DataFrame,
        model_predictions: Optional[np.ndarray] = None,
    ) -> Dict:
        """Run the backtest.

        Args:
            spot_df: Historical spot price data
            chain_df: Historical option chain data
            model_predictions: Optional model probability array aligned with chain_df

        Returns:
            dict with equity curve, trades, and metrics
        """
        print(f"[Backtest] Running {self.config.strategy_type} backtest...")
        print(f"[Backtest] Period: {self.config.start_date} to {self.config.end_date}")
        print(f"[Backtest] Capital: {self.config.initial_capital:,.0f}, "
              f"Lot size: {self.config.lot_size}")

        spot_df = spot_df.sort_values("timestamp").copy()
        chain_df = chain_df.sort_values("timestamp").copy()

        if "dte" not in chain_df.columns:
            chain_df["dte"] = (chain_df["expiry"] - chain_df["timestamp"]).dt.days

        # Filter by DTE window
        chain_df = chain_df[
            (chain_df["dte"] >= self.config.dte_min)
            & (chain_df["dte"] <= self.config.dte_max)
        ]

        capital = self.config.initial_capital
        peak_capital = capital
        open_trades = []
        closed_trades = []
        equity_curve = []
        position_count = 0

        # Date range
        dates = spot_df["timestamp"].unique()

        for date in dates:
            day_spot = spot_df[spot_df["timestamp"] == date]
            if len(day_spot) == 0:
                continue

            spot_price = day_spot["close"].iloc[0]
            day_chain = chain_df[chain_df["timestamp"] == date]

            # Daily MTM for open positions
            for trade in open_trades[:]:
                # Simulate exit conditions
                current_premium = self._get_current_premium(trade, day_chain)
                if current_premium is not None:
                    trade["current_premium"] = current_premium
                    trade["mtm_pnl"] = (trade["entry_credit"] - current_premium) * trade["lot_size"]

                # Check exits
                should_exit, reason = self._check_exits(trade, spot_price)
                if should_exit:
                    exit_premium = trade.get("current_premium", trade["entry_credit"])
                    exit_pnl = (trade["entry_credit"] - exit_premium) * trade["lot_size"]
                    exit_pnl = apply_commissions(exit_pnl, trade["lot_size"], self.config.commission_per_lot)
                    exit_pnl = apply_slippage(exit_pnl, self.config.slippage_pct)

                    capital += exit_pnl
                    position_count -= 1

                    trade.update({
                        "exit_time": date,
                        "exit_premium": exit_premium,
                        "pnl": exit_pnl,
                        "exit_reason": reason,
                        "hold_days": (date - trade["entry_time"]).days,
                    })
                    closed_trades.append(trade)
                    open_trades.remove(trade)

            # Check for new entries
            if (
                position_count < self.config.max_concurrent
                and len(day_chain) > 0
            ):
                signal = self._generate_signal(day_chain, spot_price)
                if signal is not None:
                    structure, candidate = signal
                    trade = {
                        "entry_time": date,
                        "strategy": self.config.strategy_type,
                        "entry_credit": structure.net_premium,
                        "spot_price": spot_price,
                        "lot_size": self.config.lot_size,
                        "margin": structure.margin_required,
                        "max_loss": structure.max_loss,
                        "strikes": candidate,
                        "entry_premium": structure.net_premium,
                        "current_premium": structure.net_premium,
                        "mtm_pnl": 0.0,
                    }
                    open_trades.append(trade)
                    position_count += 1

            # Track equity
            unrealized = sum(t.get("mtm_pnl", 0) for t in open_trades)
            total_equity = capital + unrealized
            peak_capital = max(peak_capital, total_equity)

            equity_curve.append({
                "date": date,
                "equity": total_equity,
                "capital": capital,
                "unrealized_pnl": unrealized,
                "drawdown": (total_equity - peak_capital) / peak_capital,
                "open_positions": position_count,
            })

        # Build results
        equity_df = pd.DataFrame(equity_curve)
        trades_df = pd.DataFrame(closed_trades) if closed_trades else pd.DataFrame()
        daily_returns = equity_df["equity"].pct_change().dropna()
        metrics = compute_all_metrics(equity_df["equity"], daily_returns, trades_df)

        results = {
            **metrics,
            "equity_curve": equity_df.to_dict("records"),
            "trades": trades_df.to_dict("records") if len(trades_df) > 0 else [],
            "config": self.config.model_dump(),
        }

        print(f"[Backtest] Complete! Return: {metrics['total_return']:.2%}, "
              f"Sharpe: {metrics['sharpe_ratio']:.2f}, "
              f"Win Rate: {metrics['win_rate']:.1%}")
        return results

    def _generate_signal(self, chain_df: pd.DataFrame, spot: float) -> Optional[Tuple]:
        """Generate a trade signal from current chain data."""
        strategy = self.config.strategy_type
        width = self.config.spread_width

        if strategy == StrategyType.BULL_PUT_SPREAD.value:
            short_strike = find_short_put_strike(chain_df, spot, self.config.probability_threshold)
            if short_strike is None:
                return None
            premiums = get_premiums_for_strikes(chain_df, [short_strike, short_strike - width])
            ps = premiums.get(f"{short_strike}_PE", {}).get("mid", 50)
            pl = premiums.get(f"{short_strike - width}_PE", {}).get("mid", 20)
            structure = create_bull_put_spread(spot, short_strike, width, ps, pl, self.config.lot_size)
            return structure, {"short_strike": short_strike, "width": width}

        elif strategy == StrategyType.BEAR_CALL_SPREAD.value:
            short_strike = find_short_call_strike(chain_df, spot, self.config.probability_threshold)
            if short_strike is None:
                return None
            premiums = get_premiums_for_strikes(chain_df, [short_strike, short_strike + width])
            cs = premiums.get(f"{short_strike}_CE", {}).get("mid", 50)
            cl = premiums.get(f"{short_strike + width}_CE", {}).get("mid", 20)
            structure = create_bear_call_spread(spot, short_strike, width, cs, cl, self.config.lot_size)
            return structure, {"short_strike": short_strike, "width": width}

        return None

    def _get_current_premium(self, trade: Dict, chain_df: pd.DataFrame) -> Optional[float]:
        """Get current premium for an open trade."""
        strikes = trade.get("strikes", {})
        short_strike = strikes.get("short_strike")
        if short_strike is None:
            return None
        for opt_type in ["CE", "PE"]:
            row = chain_df[
                (chain_df["strike"] == short_strike)
                & (chain_df["option_type"] == opt_type)
            ]
            if len(row) > 0:
                return row.iloc[0].get("premium", row.iloc[0].get("ltp", 0))
        return None

    def _check_exits(self, trade: Dict, spot: float) -> Tuple[bool, str]:
        """Check if trade should exit."""
        from app.strategy.exits import ExitManager
        mgr = ExitManager(
            profit_target_pct=self.config.profit_target_pct,
            stop_loss_pct=self.config.stop_loss_pct,
        )
        entry = trade["entry_credit"]
        current = trade.get("current_premium", entry)
        if mgr.check_profit_target(entry, current):
            return True, "PROFIT_TARGET"
        if mgr.check_stop_loss(entry, current):
            return True, "STOP_LOSS"
        return False, ""
