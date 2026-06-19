"""Trading calendar and expiry utilities for NIFTY options."""

import pandas as pd
from datetime import datetime, date, timedelta
from typing import List, Optional


# Standard NSE trading week: Monday to Friday
TRADING_DAYS = [0, 1, 2, 3, 4]  # Monday=0, Friday=4

# NIFTY weekly expiries are on Thursdays
# If Thursday is a holiday, expiry shifts to the previous trading day
EXPIRY_DAY = 3  # Thursday


def is_trading_day(dt: date) -> bool:
    """Check if date is a likely trading day (Mon-Fri)."""
    return dt.weekday() in TRADING_DAYS


def get_weekly_expiry(ref_date: date) -> date:
    """Get the weekly NIFTY expiry date on or after ref_date."""
    days_ahead = EXPIRY_DAY - ref_date.weekday()
    if days_ahead < 0:
        days_ahead += 7
    expiry = ref_date + timedelta(days=days_ahead)
    return expiry


def get_monthly_expiry(ref_date: date) -> date:
    """Get the last Thursday of the month (monthly expiry)."""
    # Start from last day of month and go backwards to find Thursday
    if ref_date.month == 12:
        next_month = date(ref_date.year + 1, 1, 1)
    else:
        next_month = date(ref_date.year, ref_date.month + 1, 1)
    last_day = next_month - timedelta(days=1)
    while last_day.weekday() != EXPIRY_DAY:
        last_day -= timedelta(days=1)
    return last_day


def get_dte(expiry: date, ref_date: date) -> int:
    """Get days to expiry, counting only trading days."""
    delta = (expiry - ref_date).days
    return max(0, delta)


def get_nearest_expiries(
    ref_date: date, num_weeks: int = 4, include_monthly: bool = True
) -> List[date]:
    """Get list of nearest weekly expiries, optionally including monthly."""
    expiries = []
    current = ref_date
    for _ in range(num_weeks):
        exp = get_weekly_expiry(current)
        if exp not in expiries:
            expiries.append(exp)
        current = exp + timedelta(days=1)
    if include_monthly:
        monthly = get_monthly_expiry(ref_date)
        if monthly not in expiries:
            expiries.append(monthly)
    return sorted(expiries)


def generate_business_days(start: date, end: date) -> pd.DatetimeIndex:
    """Generate business days between start and end (inclusive)."""
    return pd.bdate_range(start=start, end=end)


def filter_trading_hours(df: pd.DataFrame) -> pd.DataFrame:
    """Filter minute data to NSE trading hours (9:15-15:30)."""
    if df.index.name == "datetime":
        return df.between_time("09:15", "15:30")
    if "datetime" in df.columns:
        return df[
            df["datetime"].dt.time.between(
                pd.Timestamp("09:15").time(), pd.Timestamp("15:30").time()
            )
        ]
    return df
