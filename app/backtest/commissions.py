"""Commission and fee modeling for backtesting.

Indian brokerage costs for NIFTY options:
- Zerodha: ₹20 per executed order (buy + sell = ₹40 per leg round trip)
- STT: 0.05% on premium for options selling
- SEBI: ₹10 per crore
- GST: 18% on brokerage
"""

import math


def apply_commissions(
    pnl: float, lot_size: int = 75, commission_per_lot: float = 50.0
) -> float:
    """Apply estimated commission and fees.

    Args:
        pnl: Raw P&L before fees
        lot_size: Contract lot size
        commission_per_lot: Estimated total cost per lot (brokerage + taxes)

    Returns:
        P&L after fees
    """
    total_fees = lot_size * commission_per_lot
    return pnl - total_fees


def estimate_stt(premium: float, lots: int, lot_size: int = 75) -> float:
    """Estimate Securities Transaction Tax (STT) for option selling."""
    return premium * lots * lot_size * 0.0005  # 0.05% STT


def estimate_total_costs(
    premium: float, lots: int, lot_size: int = 75
) -> float:
    """Estimate total transaction costs."""
    brokerage = 40 * 4  # ₹40 per leg, 4 legs for iron condor
    stt = estimate_stt(premium, lots, lot_size)
    sebi = max(10, premium * lots * lot_size * 0.000001)  # SEBI charges
    gst = brokerage * 0.18
    return brokerage + stt + sebi + gst
