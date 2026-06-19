"""Enums and type definitions for the trading platform."""

from enum import Enum, auto
from typing import NamedTuple, Optional


class OptionType(str, Enum):
    CE = "CE"
    PE = "PE"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"
    SLM = "SL-M"


class TransactionType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class ProductType(str, Enum):
    NRML = "NRML"
    MIS = "MIS"
    CNC = "CNC"


class VarietyType(str, Enum):
    REGULAR = "regular"
    BO = "bo"
    CO = "co"


class PositionSide(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class StrategyType(str, Enum):
    """Supported defined-risk strategy structures."""
    BULL_PUT_SPREAD = "BULL_PUT_SPREAD"
    BEAR_CALL_SPREAD = "BEAR_CALL_SPREAD"
    IRON_CONDOR = "IRON_CONDOR"
    IRON_BUTTERFLY = "IRON_BUTTERFLY"  # Optional


class TradeStatus(str, Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    COMPLETE = "COMPLETE"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class MarketRegime(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    RANGE_BOUND = "RANGE_BOUND"
    VOLATILE = "VOLATILE"
    UNKNOWN = "UNKNOWN"


class TradingMode(str, Enum):
    BACKTEST = "BACKTEST"
    PAPER = "PAPER"
    LIVE = "LIVE"


class RiskCheckResult(NamedTuple):
    passed: bool
    reason: str = ""
    details: Optional[dict] = None
