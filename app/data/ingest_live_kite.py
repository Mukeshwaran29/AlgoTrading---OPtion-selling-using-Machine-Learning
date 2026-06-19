"""Live market data ingestion from Kite Connect.

Pulls real-time NIFTY spot, futures, and option chain data.
For backtesting historical data, we still need synthetic or vendor data.
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from kiteconnect import KiteConnect
from app.config import settings
from app.data.storage import DataStore


class LiveDataIngestor:
    """Pulls live market data from Kite Connect."""

    def __init__(self):
        self.kite = KiteConnect(api_key=settings.kite_api_key)
        if settings.kite_access_token:
            self.kite.set_access_token(settings.kite_access_token)
        self.store = DataStore()
        self._instruments_cache = None

    def _get_instruments(self, exchange: str = "NSE"):
        """Get and cache instrument list."""
        if self._instruments_cache is None:
            self._instruments_cache = self.kite.instruments(exchange)
        return self._instruments_cache

    def get_nifty_spot_token(self) -> Optional[int]:
        """Get NIFTY 50 spot instrument token."""
        instruments = self._get_instruments("NSE")
        for i in instruments:
            if i["tradingsymbol"] == "NIFTY 50":
                return i["instrument_token"]
        return None

    def get_nifty_futures_tokens(self) -> List[Dict]:
        """Get NIFTY futures contract tokens."""
        instruments = self._get_instruments("NFO")
        return [
            i for i in instruments
            if "NIFTY" in i["tradingsymbol"] and "FUT" in i["tradingsymbol"]
        ]

    def get_nifty_options_tokens(self) -> List[Dict]:
        """Get NIFTY options contract tokens."""
        instruments = self._get_instruments("NFO")
        return [
            i for i in instruments
            if "NIFTY" in i["tradingsymbol"] and i.get("strike", 0) > 0
        ]

    def fetch_real_spot_data(self, days: int = 30) -> pd.DataFrame:
        """Fetch real NIFTY spot historical data from Kite Connect.

        This gets REAL daily OHLCV data — replaces synthetic for live use.
        """
        token = self.get_nifty_spot_token()
        if not token:
            print("[LiveData] Could not find NIFTY 50 token")
            return pd.DataFrame()

        end = datetime.now()
        start = end - timedelta(days=days)
        data = self.kite.historical_data(token, start, end, "day")

        rows = []
        for d in data:
            rows.append({
                "symbol": "NIFTY",
                "timestamp": d["date"],
                "open": d["open"],
                "high": d["high"],
                "low": d["low"],
                "close": d["close"],
                "volume": d["volume"],
            })

        df = pd.DataFrame(rows)
        if len(df) > 0:
            self.store.save_spot_data(df)
            print(f"[LiveData] Saved {len(df)} real NIFTY spot records")
        return df

    def fetch_realtime_quote(self, symbol: str = "NIFTY") -> Dict:
        """Get real-time quote for NIFTY."""
        try:
            key = f"NSE:NIFTY 50"
            return self.kite.quote(key)
        except Exception as e:
            print(f"[LiveData] Quote error: {e}")
            return {}

    def fetch_option_chain_snapshot(self) -> pd.DataFrame:
        """Get current option chain snapshot (live data).

        This captures the current state of NIFTY options.
        For historical backtesting, we still need synthetic data.
        """
        tokens = self.get_nifty_options_tokens()
        if not tokens:
            return pd.DataFrame()

        # Get quotes for all NIFTY options (limited to near-expiry)
        symbols = [f"NFO:{t['tradingsymbol']}" for t in tokens[:500]]  # API limit
        quotes = self.kite.quote(symbols)

        rows = []
        now = datetime.now()
        for symbol, q in quotes.items():
            rows.append({
                "symbol": "NIFTY",
                "timestamp": now,
                "strike": q.get("strike", 0),
                "option_type": "CE" if "CE" in symbol else "PE",
                "ltp": q.get("last_price", 0),
                "volume": q.get("volume", 0),
                "oi": q.get("oi", 0),
                "bid": q.get("depth", {}).get("buy", [{}])[0].get("price", 0) if q.get("depth") else 0,
                "ask": q.get("depth", {}).get("sell", [{}])[0].get("price", 0) if q.get("depth") else 0,
            })

        return pd.DataFrame(rows)

    def ingest_realtime_and_store(self):
        """Pull live data and store for paper/live trading."""
        print("[LiveData] Fetching real NIFTY data from Kite Connect...")

        # Real spot data
        spot = self.fetch_real_spot_data(days=30)
        if len(spot) > 0:
            print(f"  Spot: {spot['timestamp'].min()} to {spot['timestamp'].max()}")

        # Live quote
        quote = self.fetch_realtime_quote()
        if quote:
            nifty_key = "NSE:NIFTY 50"
            if nifty_key in quote:
                q = quote[nifty_key]
                print(f"  Live: NIFTY={q.get('last_price', 'N/A')}")

        print("[LiveData] Live data ingestion complete!")
        print("\n📌 NOTE: For BACKTESTING, we use synthetic data because")
        print("   Kite Connect does NOT store historical option chain snapshots.")
        print("   You can backfill from vendors like NSEPro, TrueData, or Bloomberg.")
