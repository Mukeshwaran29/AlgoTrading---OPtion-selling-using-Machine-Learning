"""Slippage modeling for backtesting."""


def apply_slippage(pnl: float, slippage_pct: float = 0.0005) -> float:
    """Apply slippage cost to P&L.

    slippage_pct: percentage of notional value (default 0.05%)
    """
    return pnl * (1 - slippage_pct) if pnl > 0 else pnl * (1 + slippage_pct)
