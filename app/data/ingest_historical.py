"""Historical data ingestion from external sources.

Supports both Kite Connect historical API and local file import.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List
from app.config import settings
from app.data.storage import DataStore


def generate_synthetic_spot_data(
    start_date: str = "2022-01-01",
    end_date: str = "2025-12-31",
    initial_price: float = 17000,
    symbol: str = "NIFTY",
) -> pd.DataFrame:
    """Generate synthetic NIFTY spot data for testing and development.

    Creates realistic OHLCV data with drift, volatility, and occasional jumps.
    """
    np.random.seed(42)
    dates = pd.bdate_range(start=start_date, end=end_date)
    n = len(dates)

    # Random walk with drift
    daily_vol = 0.012  # ~1.2% daily vol
    drift = 0.0004  # ~10% annual drift
    returns = np.random.normal(drift, daily_vol, n)
    
    # Add occasional volatility spikes
    spike_idx = np.random.choice(n, size=int(n * 0.02), replace=False)
    returns[spike_idx] += np.random.normal(0, 0.03, len(spike_idx))

    prices = initial_price * np.exp(np.cumsum(returns))
    prices = np.round(prices, 2)

    data = pd.DataFrame({
        "symbol": symbol,
        "timestamp": dates,
        "open": prices * (1 - np.random.uniform(0, 0.005, n)),
        "high": prices * (1 + np.random.uniform(0.001, 0.015, n)),
        "low": prices * (1 - np.random.uniform(0.001, 0.015, n)),
        "close": prices,
        "volume": np.random.randint(50_000, 500_000, n),
    })
    data["open"] = data["open"].round(2)
    data["high"] = data["high"].round(2)
    data["low"] = data["low"].round(2)
    return data


def generate_synthetic_option_chain(
    spot_df: pd.DataFrame,
    symbol: str = "NIFTY",
) -> pd.DataFrame:
    """Generate synthetic option chain data from spot prices.

    Creates realistic option snapshots with OI, IV, Greeks for backtesting.
    """
    rows = []
    spot_series = spot_df.set_index("timestamp")["close"]

    for idx, (date, spot) in enumerate(spot_series.items()):
        if idx % 5 != 0:  # Sample every 5th day to reduce size
            continue

        # Determine expiry (weekly Thursday)
        expiry = date + timedelta(days=(3 - date.weekday()) % 7 + 1)
        if expiry.weekday() != 3:  # Adjust to Thursday
            expiry += timedelta(days=(3 - expiry.weekday()) % 7)
        if expiry <= date:
            expiry += timedelta(days=7)

        dte = (expiry - date).days
        if dte < 1 or dte > 20:
            continue

        # Strike range around spot
        strike_range = np.arange(
            round(spot / 100) * 100 - 2000,
            round(spot / 100) * 100 + 2000 + 100,
            100,
        )

        atm_iv = 0.12 + np.random.uniform(-0.03, 0.05)

        for strike in strike_range:
            for opt_type in ["CE", "PE"]:
                moneyness = strike / spot
                if opt_type == "PE":
                    moneyness = spot / strike

                # Realistic IV smile
                iv = atm_iv + 0.02 * abs(moneyness - 1) * 5

                # OI decreasing further from ATM
                oi = int(
                    np.random.randint(500_000, 5_000_000)
                    * np.exp(-abs(moneyness - 1) * 3)
                )

                # Premium approximation
                premium = spot * iv * np.sqrt(dte / 365) * (
                    0.4 if opt_type == "CE" else 0.4
                )
                if opt_type == "PE":
                    premium = max(premium, strike - spot) if strike > spot else premium
                else:
                    premium = max(premium, spot - strike) if spot > strike else premium
                premium = round(premium, 2)

                # Greeks approximation
                delta = 0.5 - 0.5 * (moneyness - 1) * 5 if opt_type == "CE" else -(
                    0.5 - 0.5 * (moneyness - 1) * 5
                )
                delta = np.clip(delta, -1 if opt_type == "PE" else 0,
                                0 if opt_type == "PE" else 1)
                gamma = 0.01 * np.exp(-abs(moneyness - 1) * 10) / spot
                theta = -premium * 0.05
                vega = premium * 0.1

                rows.append({
                    "symbol": symbol,
                    "timestamp": date,
                    "expiry": expiry,
                    "strike": strike,
                    "option_type": opt_type,
                    "underlying": round(spot, 2),
                    "premium": premium,
                    "iv": round(iv, 4),
                    "delta": round(delta, 4),
                    "gamma": round(gamma, 6),
                    "theta": round(theta, 4),
                    "vega": round(vega, 4),
                    "open_interest": oi,
                    "oi_change": np.random.randint(-100_000, 100_000),
                    "volume": np.random.randint(1000, 100_000),
                    "bid": round(premium * 0.98, 2),
                    "ask": round(premium * 1.02, 2),
                    "ltp": premium,
                })

    return pd.DataFrame(rows)


def ingest_and_store_historical(store: DataStore):
    """Generate and store synthetic historical data for development."""
    print("[Data] Generating synthetic spot data...")
    spot = generate_synthetic_spot_data()
    store.save_spot_data(spot)
    print(f"[Data] Saved {len(spot)} spot records")

    print("[Data] Generating synthetic option chain...")
    chain = generate_synthetic_option_chain(spot)
    store.save_option_chain(chain)
    print(f"[Data] Saved {len(chain)} option chain records")
    print("[Data] Historical data generation complete!")
