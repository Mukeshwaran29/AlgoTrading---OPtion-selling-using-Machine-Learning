"""Margin estimation for option strategies.

Uses SPAN-like estimation for defined-risk structures.
For credit spreads, margin = max_loss = spread_width - net_credit.
"""

from app.core.enums import StrategyType
from app.strategy.structures import StrategyStructure


def estimate_spread_margin(structure: StrategyStructure) -> float:
    """Estimate margin for a defined-risk spread.

    For credit spreads, margin is the maximum possible loss
    since the broker blocks the spread width minus credit received.
    """
    return structure.margin_required


def estimate_iron_condor_margin(structure: StrategyStructure) -> float:
    """Estimate margin for an iron condor.

    Margin = max loss of the wider side of the condor.
    """
    return structure.margin_required


def estimate_margin(structure: StrategyStructure) -> float:
    """Universal margin estimation for all defined-risk structures."""
    if not structure.is_defined_risk:
        # Naked options would need higher margin (blocked by default)
        return structure.margin_required * 3

    return estimate_spread_margin(structure)


def check_margin_availability(
    available_margin: float, required_margin: float
) -> bool:
    """Check if sufficient margin is available."""
    return required_margin <= available_margin
