"""Option strategy structure definitions and validation.

Only defined-risk structures are supported by default.
Naked option selling is disabled by default.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from app.core.enums import OptionType, StrategyType


@dataclass
class Leg:
    """A single option leg in a multi-leg strategy."""
    strike: float
    option_type: OptionType
    action: str  # SELL or BUY
    quantity: int
    premium: float = 0.0


@dataclass
class StrategyStructure:
    """Defines a complete multi-leg strategy structure."""
    strategy_type: StrategyType
    legs: List[Leg]
    max_credit: float
    max_loss: float
    spread_width: float
    net_premium: float
    reward_risk_ratio: float
    margin_required: float
    is_defined_risk: bool = True


def create_bull_put_spread(
    spot: float,
    short_strike: float,
    width: float,
    premium_short: float,
    premium_long: float,
    lot_size: int,
) -> StrategyStructure:
    """Create a Bull Put Credit Spread.

    SELL OTM Put + BUY lower strike Put
    Profit when underlying stays above short strike.
    """
    long_strike = short_strike - width
    net_credit = (premium_short - premium_long) * lot_size
    max_loss = (width - (premium_short - premium_long)) * lot_size

    legs = [
        Leg(
            strike=short_strike,
            option_type=OptionType.PE,
            action="SELL",
            quantity=lot_size,
            premium=premium_short,
        ),
        Leg(
            strike=long_strike,
            option_type=OptionType.PE,
            action="BUY",
            quantity=lot_size,
            premium=premium_long,
        ),
    ]

    rrr = net_credit / max_loss if max_loss > 0 else 0
    margin = max_loss  # Defined risk = max loss as margin

    return StrategyStructure(
        strategy_type=StrategyType.BULL_PUT_SPREAD,
        legs=legs,
        max_credit=net_credit,
        max_loss=max_loss,
        spread_width=width,
        net_premium=net_credit,
        reward_risk_ratio=rrr,
        margin_required=margin,
    )


def create_bear_call_spread(
    spot: float,
    short_strike: float,
    width: float,
    premium_short: float,
    premium_long: float,
    lot_size: int,
) -> StrategyStructure:
    """Create a Bear Call Credit Spread.

    SELL OTM Call + BUY higher strike Call
    Profit when underlying stays below short strike.
    """
    long_strike = short_strike + width
    net_credit = (premium_short - premium_long) * lot_size
    max_loss = (width - (premium_short - premium_long)) * lot_size

    legs = [
        Leg(
            strike=short_strike,
            option_type=OptionType.CE,
            action="SELL",
            quantity=lot_size,
            premium=premium_short,
        ),
        Leg(
            strike=long_strike,
            option_type=OptionType.CE,
            action="BUY",
            quantity=lot_size,
            premium=premium_long,
        ),
    ]

    rrr = net_credit / max_loss if max_loss > 0 else 0
    margin = max_loss

    return StrategyStructure(
        strategy_type=StrategyType.BEAR_CALL_SPREAD,
        legs=legs,
        max_credit=net_credit,
        max_loss=max_loss,
        spread_width=width,
        net_premium=net_credit,
        reward_risk_ratio=rrr,
        margin_required=margin,
    )


def create_iron_condor(
    spot: float,
    put_short_strike: float,
    put_long_strike: float,
    call_short_strike: float,
    call_long_strike: float,
    premium_put_short: float,
    premium_put_long: float,
    premium_call_short: float,
    premium_call_long: float,
    lot_size: int,
) -> StrategyStructure:
    """Create an Iron Condor.

    Bull Put Spread on downside + Bear Call Spread on upside.
    Profit when underlying stays between short strikes.
    """
    put_credit = premium_put_short - premium_put_long
    call_credit = premium_call_short - premium_call_long
    net_credit = (put_credit + call_credit) * lot_size

    put_width = put_short_strike - put_long_strike
    call_width = call_long_strike - call_short_strike
    max_loss = max(put_width, call_width) * lot_size - net_credit

    legs = [
        Leg(strike=put_short_strike, option_type=OptionType.PE, action="SELL",
            quantity=lot_size, premium=premium_put_short),
        Leg(strike=put_long_strike, option_type=OptionType.PE, action="BUY",
            quantity=lot_size, premium=premium_put_long),
        Leg(strike=call_short_strike, option_type=OptionType.CE, action="SELL",
            quantity=lot_size, premium=premium_call_short),
        Leg(strike=call_long_strike, option_type=OptionType.CE, action="BUY",
            quantity=lot_size, premium=premium_call_long),
    ]

    rrr = net_credit / max_loss if max_loss > 0 else 0
    margin = max_loss

    return StrategyStructure(
        strategy_type=StrategyType.IRON_CONDOR,
        legs=legs,
        max_credit=net_credit,
        max_loss=max_loss,
        spread_width=max(put_width, call_width),
        net_premium=net_credit,
        reward_risk_ratio=rrr,
        margin_required=margin,
    )
