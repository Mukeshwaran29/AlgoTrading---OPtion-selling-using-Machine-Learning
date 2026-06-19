"""Greeks computation and option pricing utilities using Black-Scholes."""

import numpy as np
import math
from typing import Tuple


def _norm_cdf(x: float) -> float:
    """Pure-Python normal CDF using math.erf (avoids scipy dependency)."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_pdf(x: float) -> float:
    """Pure-Python normal PDF (avoids scipy dependency)."""
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def black_scholes_greeks(
    spot: float,
    strike: float,
    dte: float,
    iv: float,
    rf_rate: float = 0.065,
    option_type: str = "CE",
) -> dict:
    """Compute option Greeks using Black-Scholes model.

    Args:
        spot: Underlying price
        strike: Option strike price
        dte: Days to expiry
        iv: Implied volatility (decimal)
        rf_rate: Risk-free rate (decimal, default 6.5% for India)
        option_type: 'CE' for call, 'PE' for put

    Returns:
        dict with premium, delta, gamma, theta, vega, rho
    """
    T = max(dte / 365, 1 / 365)
    sigma = max(iv, 0.01)

    d1 = (np.log(spot / strike) + (rf_rate + 0.5 * sigma ** 2) * T) / (
        sigma * np.sqrt(T)
    )
    d2 = d1 - sigma * np.sqrt(T)

    _ncdf = _norm_cdf
    _npdf = _norm_pdf

    if option_type.upper() == "CE":
        premium = spot * _ncdf(d1) - strike * np.exp(-rf_rate * T) * _ncdf(d2)
        delta = _ncdf(d1)
        gamma = _npdf(d1) / (spot * sigma * np.sqrt(T))
        theta = (
            -spot * _npdf(d1) * sigma / (2 * np.sqrt(T))
            - rf_rate * strike * np.exp(-rf_rate * T) * _ncdf(d2)
        ) / 365
        vega = spot * _npdf(d1) * np.sqrt(T) / 100
    else:  # PE
        premium = strike * np.exp(-rf_rate * T) * _ncdf(-d2) - spot * _ncdf(-d1)
        delta = _ncdf(d1) - 1
        gamma = _npdf(d1) / (spot * sigma * np.sqrt(T))
        theta = (
            -spot * _npdf(d1) * sigma / (2 * np.sqrt(T))
            + rf_rate * strike * np.exp(-rf_rate * T) * _ncdf(-d2)
        ) / 365
        vega = spot * _npdf(d1) * np.sqrt(T) / 100

    return {
        "premium": round(premium, 2),
        "delta": round(delta, 4),
        "gamma": round(gamma, 6),
        "theta": round(theta, 4),
        "vega": round(vega, 4),
        "d1": round(d1, 4),
        "d2": round(d2, 4),
    }


def compute_moneyness(spot: float, strike: float, option_type: str = "CE") -> float:
    """Compute option moneyness (spot/strike for calls, strike/spot for puts)."""
    if option_type.upper() == "CE":
        return spot / strike
    return strike / spot


def compute_iv_rank(current_iv: float, iv_history: np.ndarray) -> float:
    """Compute IV rank (0-1)."""
    if len(iv_history) == 0:
        return 0.5
    return float((current_iv - iv_history.min()) / (iv_history.max() - iv_history.min() + 1e-10))


def compute_iv_percentile(current_iv: float, iv_history: np.ndarray) -> float:
    """Compute IV percentile (0-1)."""
    if len(iv_history) == 0:
        return 0.5
    return float((iv_history < current_iv).mean())
