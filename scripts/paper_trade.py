"""Script to start paper trading mode."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.execution.order_manager import OrderManager
from app.core.enums import TradingMode


def main():
    print("=" * 50)
    print("Starting Paper Trading Mode")
    print("=" * 50)

    mgr = OrderManager(mode=TradingMode.PAPER)
    print(f"[Paper] Trading mode: {mgr.mode.value}")
    print(f"[Paper] Kill switch: {mgr.kill_switch.is_engaged}")
    print(f"\nPaper trading session active.")
    print("Use the Streamlit dashboard to monitor signals and positions.")
    print("\nRun: streamlit run ui/streamlit_app.py")


if __name__ == "__main__":
    main()
