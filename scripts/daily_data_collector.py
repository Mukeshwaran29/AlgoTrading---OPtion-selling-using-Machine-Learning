"""Daily market data collector — runs via scheduler during market hours.

Collects real NIFTY data from Kite Connect and stores it for live trading.
Call this every 15-30 minutes during market hours (9:15-15:30 IST).
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime, time
from app.data.ingest_live_kite import LiveDataIngestor
from app.data.storage import DataStore


def is_market_hours() -> bool:
    """Check if current time is within NSE market hours (9:15-15:30 IST)."""
    now = datetime.now()
    market_open = now.replace(hour=9, minute=15, second=0)
    market_close = now.replace(hour=15, minute=30, second=0)
    return market_open <= now <= market_close


def collect_snapshot():
    """Collect a single snapshot of current market data."""
    print(f"\n{'='*50}")
    print(f"📡 Data Snapshot: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}")

    ingestor = LiveDataIngestor()

    # Always fetch spot data (includes recent history)
    spot = ingestor.fetch_real_spot_data(days=5)
    if len(spot) > 0:
        print(f"✅ Spot: {len(spot)} records")

    # Fetch live quote
    quote = ingestor.fetch_realtime_quote()
    if quote:
        key = "NSE:NIFTY 50"
        if key in quote:
            q = quote[key]
            ltp = q.get("last_price", "N/A")
            change = q.get("change", 0)
            print(f"✅ NIFTY Live: ₹{ltp} ({change:+.2f})")

    # During market hours, capture option chain snapshot
    if is_market_hours():
        chain = ingestor.fetch_option_chain_snapshot()
        if len(chain) > 0:
            print(f"✅ Option Chain: {len(chain)} strikes captured")
    else:
        print(f"⏸️  Market closed — skipping option chain snapshot")

    print(f"{'='*50}\n")
    return True


def collect_end_of_day():
    """Collect EOD data after market close (15:30 IST+)."""
    print(f"\n📊 EOD Collection: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    ingestor = LiveDataIngestor()
    spot = ingestor.fetch_real_spot_data(days=60)  # Pull 60 days of daily data
    print(f"✅ EOD Spot Data: {len(spot)} records updated")
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["snapshot", "eod", "once"],
                        default="once", help="Collection mode")
    args = parser.parse_args()

    if args.mode == "eod":
        collect_end_of_day()
    else:
        collect_snapshot()
