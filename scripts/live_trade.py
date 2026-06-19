"""Script to start live trading mode (requires Kite Connect credentials)."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.execution.order_manager import OrderManager
from app.core.enums import TradingMode
from app.config import settings


def main():
    print("=" * 50)
    print("Starting LIVE Trading Mode")
    print("=" * 50)

    if not settings.kite_api_key:
        print("ERROR: KITE_API_KEY not configured in .env")
        print("Live trading cannot start without broker credentials.")
        return

    mgr = OrderManager(mode=TradingMode.LIVE)
    print(f"[Live] Trading mode: {mgr.mode.value}")
    print(f"[Live] Broker: Zerodha Kite Connect")
    print(f"[Live] Kill switch: {mgr.kill_switch.is_engaged}")
    print(f"\n⚠ LIVE TRADING ACTIVE - Monitor positions carefully!")
    print("Use the Streamlit dashboard for monitoring.")


if __name__ == "__main__":
    main()
