"""Pydantic schemas for data validation and API contracts."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class SpotPriceSchema(BaseModel):
    symbol: str
    timestamp: datetime
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: float
    volume: Optional[int] = None


class OptionChainSchema(BaseModel):
    symbol: str
    timestamp: datetime
    expiry: datetime
    strike: float
    option_type: str  # CE / PE
    underlying: Optional[float] = None
    premium: Optional[float] = None
    iv: Optional[float] = None
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None
    open_interest: Optional[int] = None
    oi_change: Optional[int] = None
    volume: Optional[int] = None
    bid: Optional[float] = None
    ask: Optional[float] = None
    ltp: Optional[float] = None


class SignalSchema(BaseModel):
    symbol: str
    strategy_type: str
    expiry: datetime
    dte: int
    spot_price: float
    model_probability: float
    model_confidence: float
    regime: str
    rationale: str
    max_credit: float
    max_loss: float
    reward_risk_ratio: float
    margin_required: float


class TradeSchema(BaseModel):
    signal_id: Optional[int] = None
    strategy_type: str
    symbol: str
    entry_time: datetime
    exit_time: Optional[datetime] = None
    entry_price: float
    exit_price: Optional[float] = None
    net_credit: float
    max_loss: float
    pnl: Optional[float] = None
    margin_used: float
    exit_reason: Optional[str] = None


class BacktestRequest(BaseModel):
    symbol: str = Field(default="NIFTY")
    initial_capital: float = Field(default=1_000_000, ge=100_000)
    lot_size: int = Field(default=75, ge=15)
    start_date: str  # YYYY-MM-DD
    end_date: str  # YYYY-MM-DD
    strategy_type: str = Field(default="IRON_CONDOR")
    spread_width: float = Field(default=500, ge=100)
    dte_min: int = Field(default=1, ge=0)
    dte_max: int = Field(default=7, le=30)
    probability_threshold: float = Field(default=0.70, ge=0.5, le=1.0)
    profit_target_pct: float = Field(default=0.50, ge=0.1, le=1.0)
    stop_loss_pct: float = Field(default=1.50, ge=0.5, le=5.0)
    max_concurrent: int = Field(default=5, ge=1, le=20)
    slippage_pct: float = Field(default=0.05, ge=0.0)
    commission_per_lot: float = Field(default=50, ge=0)


class BacktestResult(BaseModel):
    total_return: float
    cagr: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    calmar_ratio: float
    win_rate: float
    profit_factor: float
    expectancy: float
    num_trades: int
    avg_win: float
    avg_loss: float
    equity_curve: List[dict]
    trades: List[dict]
