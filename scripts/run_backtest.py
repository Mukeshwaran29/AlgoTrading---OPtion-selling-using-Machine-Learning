"""Script to run a parameterized backtest."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.data.schemas import BacktestRequest
from app.data.storage import DataStore
from app.backtest.engine import BacktestEngine
from app.backtest.report import generate_backtest_summary


def main():
    print("=" * 50)
    print("Running Option Selling Backtest")
    print("=" * 50)

    # Load data
    store = DataStore()
    spot = store.load_spot_data()
    chain = store.load_option_chain()

    if len(spot) == 0:
        print("No data found! Run generate_data.py first.")
        return

    # Configure
    config = BacktestRequest(
        symbol="NIFTY",
        initial_capital=1_000_000,
        lot_size=75,
        start_date="2023-01-01",
        end_date="2025-06-01",
        strategy_type="BULL_PUT_SPREAD",
        spread_width=500,
        dte_min=1,
        dte_max=7,
        probability_threshold=0.70,
        profit_target_pct=0.50,
        stop_loss_pct=1.50,
        max_concurrent=5,
        slippage_pct=0.0005,
        commission_per_lot=50,
    )

    print(f"\nConfig:")
    for k, v in config.model_dump().items():
        print(f"  {k}: {v}")

    # Run
    engine = BacktestEngine(config)
    results = engine.run(spot, chain)

    # Report
    print(f"\n{generate_backtest_summary(results)}")

    # Save results
    store.save_backtest_result(
        pd.DataFrame(results["equity_curve"]),
        f"backtest_{config.strategy_type}",
    )

    print(f"\nResults saved to data/backtests/")


if __name__ == "__main__":
    import pandas as pd
    main()
