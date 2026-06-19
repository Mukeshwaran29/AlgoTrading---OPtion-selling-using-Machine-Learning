"""Local data storage layer for parquet/CSV files and DB operations."""

import pandas as pd
from pathlib import Path
from typing import Optional, List
from app.config import settings
from app.core.utils import ensure_dir


class DataStore:
    """Manages local file storage for market data (parquet/CSV)."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or settings.data_dir
        ensure_dir(self.base_dir)
        self._ensure_subdirs()

    def _ensure_subdirs(self):
        for sub in ["spot", "futures", "options", "features", "backtests"]:
            ensure_dir(self.base_dir / sub)

    # --- Spot data ---
    def save_spot_data(self, df: pd.DataFrame, symbol: str = "NIFTY"):
        path = self.base_dir / "spot" / f"{symbol}.parquet"
        df.to_parquet(path, index=False)

    def load_spot_data(self, symbol: str = "NIFTY") -> pd.DataFrame:
        path = self.base_dir / "spot" / f"{symbol}.parquet"
        if path.exists():
            return pd.read_parquet(path)
        return pd.DataFrame()

    # --- Options chain ---
    def save_option_chain(self, df: pd.DataFrame, symbol: str = "NIFTY"):
        path = self.base_dir / "options" / f"{symbol}_chain.parquet"
        df.to_parquet(path, index=False)

    def load_option_chain(self, symbol: str = "NIFTY") -> pd.DataFrame:
        path = self.base_dir / "options" / f"{symbol}_chain.parquet"
        if path.exists():
            return pd.read_parquet(path)
        return pd.DataFrame()

    # --- Features ---
    def save_features(self, df: pd.DataFrame, name: str):
        path = self.base_dir / "features" / f"{name}.parquet"
        df.to_parquet(path, index=False)

    def load_features(self, name: str) -> pd.DataFrame:
        path = self.base_dir / "features" / f"{name}.parquet"
        if path.exists():
            return pd.read_parquet(path)
        return pd.DataFrame()

    # --- Backtest results ---
    def save_backtest_result(self, df: pd.DataFrame, name: str):
        path = self.base_dir / "backtests" / f"{name}.parquet"
        df.to_parquet(path, index=False)
