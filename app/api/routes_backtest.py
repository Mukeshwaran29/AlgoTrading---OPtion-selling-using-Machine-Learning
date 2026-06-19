"""Backtesting API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from app.data.schemas import BacktestRequest, BacktestResult
from app.data.storage import DataStore
from app.backtest.engine import BacktestEngine
from app.api.dependencies import get_data_store
import pandas as pd

router = APIRouter(prefix="/api/backtest", tags=["Backtest"])


@router.post("/run", response_model=BacktestResult)
async def run_backtest(
    request: BacktestRequest,
    store: DataStore = Depends(get_data_store),
):
    """Run a backtest with given parameters."""
    spot = store.load_spot_data(request.symbol)
    chain = store.load_option_chain(request.symbol)

    if len(spot) == 0 or len(chain) == 0:
        raise HTTPException(
            status_code=404,
            detail="No historical data found. Run data ingestion first.",
        )

    engine = BacktestEngine(request)
    results = engine.run(spot, chain)

    return BacktestResult(**results)


@router.get("/config/defaults")
async def get_default_config():
    """Get default backtest configuration."""
    return BacktestRequest(
        start_date="2023-01-01",
        end_date="2025-12-31",
    ).model_dump()
