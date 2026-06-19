"""Quick backtest to verify the engine works with synthetic data."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.data.storage import DataStore
from app.data.schemas import BacktestRequest
from app.backtest.engine import BacktestEngine

store = DataStore()
spot = store.load_spot_data()
chain = store.load_option_chain()

print(f"Loaded: {len(spot)} spots, {len(chain)} chains")

config = BacktestRequest(
    symbol="NIFTY",
    initial_capital=1_000_000,
    lot_size=75,
    start_date="2023-06-01",
    end_date="2024-01-01",
    strategy_type="BULL_PUT_SPREAD",
    spread_width=500,
    dte_min=1,
    dte_max=7,
    probability_threshold=0.50,
    profit_target_pct=0.50,
    stop_loss_pct=1.50,
    max_concurrent=3,
    slippage_pct=0.0005,
    commission_per_lot=50,
)

engine = BacktestEngine(config)
results = engine.run(spot, chain)

print(f"\nBacktest complete!")
print(f"  Total Return: {results['total_return']:.2%}")
print(f"  CAGR: {results['cagr']:.2%}")
print(f"  Sharpe: {results['sharpe_ratio']:.2f}")
print(f"  Max Drawdown: {results['max_drawdown']:.2%}")
print(f"  Win Rate: {results['win_rate']:.1%}")
print(f"  Total Trades: {results['num_trades']}")
print(f"  Profit Factor: {results['profit_factor']:.2f}")
