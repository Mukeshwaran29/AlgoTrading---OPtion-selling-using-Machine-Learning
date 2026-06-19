"""Exit rules for position management: stop-loss, profit target, time exits."""

import numpy as np
from typing import Optional
from app.core.enums import StrategyType


class ExitManager:
    """Manages exit conditions for open positions."""

    def __init__(
        self,
        profit_target_pct: float = 0.50,
        stop_loss_pct: float = 1.50,
        model_deterioration_threshold: float = 0.15,
    ):
        self.profit_target_pct = profit_target_pct
        self.stop_loss_pct = stop_loss_pct
        self.model_deterioration_threshold = model_deterioration_threshold

    def check_profit_target(
        self, entry_credit: float, current_premium: float
    ) -> bool:
        """Check if position has reached profit target."""
        if entry_credit == 0:
            return False
        # For credit spreads: profit when premium decays
        profit_pct = (entry_credit - current_premium) / entry_credit
        return profit_pct >= self.profit_target_pct

    def check_stop_loss(
        self, entry_credit: float, current_premium: float
    ) -> bool:
        """Check if stop loss has been triggered."""
        if entry_credit == 0:
            return False
        loss_pct = (current_premium - entry_credit) / entry_credit
        return loss_pct >= self.stop_loss_pct

    def check_time_exit(
        self, dte_remaining: int, min_dte: int = 0
    ) -> bool:
        """Check if position should exit based on time."""
        return dte_remaining <= min_dte

    def check_model_deterioration(
        self,
        entry_probability: float,
        current_probability: float,
    ) -> bool:
        """Check if model confidence has deteriorated significantly."""
        drop = entry_probability - current_probability
        return drop >= self.model_deterioration_threshold

    def should_exit(
        self,
        entry_credit: float,
        current_premium: float,
        dte_remaining: int,
        entry_probability: float,
        current_probability: float,
    ) -> tuple:
        """Evaluate all exit conditions.

        Returns:
            (should_exit: bool, reason: str)
        """
        if self.check_profit_target(entry_credit, current_premium):
            return True, "PROFIT_TARGET"

        if self.check_stop_loss(entry_credit, current_premium):
            return True, "STOP_LOSS"

        if self.check_time_exit(dte_remaining):
            return True, "TIME_EXIT"

        if self.check_model_deterioration(entry_probability, current_probability):
            return True, "MODEL_DETERIORATION"

        return False, ""
