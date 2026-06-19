"""Tests for feature engineering modules."""

import pytest
import pandas as pd
import numpy as np
from app.features.volume_profile import compute_volume_profile
from app.features.greeks import black_scholes_greeks, _norm_cdf, _norm_pdf
from app.features.cvd_features import compute_cvd
from app.features.gamma_features import compute_gamma_exposure


def test_volume_profile():
    df = pd.DataFrame({
        "close": np.linspace(24000, 25000, 100),
        "volume": np.random.randint(1000, 10000, 100),
    })
    result = compute_volume_profile(df)
    assert "poc" in result
    assert result["poc"] is not None
    assert not np.isnan(result["poc"])
    assert result["vah"] >= result["val"]


def test_black_scholes():
    greeks = black_scholes_greeks(
        spot=24500, strike=25000, dte=7, iv=0.12, option_type="CE"
    )
    assert greeks["delta"] > 0
    assert greeks["gamma"] > 0
    assert greeks["theta"] < 0
    assert greeks["vega"] > 0


def test_cvd():
    df = pd.DataFrame({
        "price": [24500, 24510, 24490, 24520],
        "volume": [100, 200, 150, 300],
        "bid": [24495, 24505, 24485, 24515],
        "ask": [24505, 24515, 24495, 24525],
    })
    result = compute_cvd(df)
    assert "cvd" in result.columns


def test_gamma_exposure():
    options = pd.DataFrame({
        "strike": [24000, 24500, 25000],
        "gamma": [0.0001, 0.0003, 0.0001],
        "open_interest": [100000, 200000, 150000],
        "option_type": ["CE", "CE", "CE"],
    })
    result = compute_gamma_exposure(options, spot_price=24500)
    assert len(result) == 3
    assert result["total_gamma_exposure"].sum() > 0


def test_norm_cdf_pdf():
    """Verify pure-Python normal CDF/PDF matches known values."""
    # Standard normal at 0
    assert abs(_norm_cdf(0.0) - 0.5) < 0.001
    assert abs(_norm_cdf(1.96) - 0.975) < 0.001
    assert abs(_norm_cdf(-1.96) - 0.025) < 0.001
    # PDF at 0 should be ~0.3989
    assert abs(_norm_pdf(0.0) - 0.398942) < 0.001


test_norm_cdf_pdf()
