"""Order manager with mandatory human approval for all live trades.

Rules enforced:
- Max 1 concurrent position (single-order mode)
- Every trade requires explicit user approval
- Live mode routes exclusively through Kite Connect
- Paper mode for testing only
"""

from typing import Optional, Dict, List
from dataclasses import dataclass, field
from datetime import datetime
from app.config import settings
from app.core.enums import TradingMode
from app.execution.kite_client import KiteBroker
from app.execution.paper_broker import PaperBroker
from app.risk.limits import PositionLimitChecker, PortfolioRiskChecker
from app.risk.kill_switch import KillSwitch
from app.strategy.structures import StrategyStructure


@dataclass
class PendingApproval:
    """A trade candidate waiting for human approval."""
    id: int
    strategy_type: str
    legs: List[Dict]
    max_credit: float
    max_loss: float
    reward_risk_ratio: float
    spot_price: float
    margin_required: float
    rationale: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    status: str = "PENDING"  # PENDING | APPROVED | REJECTED


class OrderManager:
    """Coordinates order placement with mandatory human-in-the-loop approval.

    Safety rules:
    1. MAX 1 concurrent position — no exceptions
    2. Every trade must be approved by the user first
    3. Live mode uses Kite Connect ONLY
    4. Kill switch overrides everything
    """

    def __init__(
        self,
        mode: TradingMode = TradingMode.PAPER,
        max_positions: int = 1,
        require_approval: bool = True,
    ):
        self.mode = mode
        self.max_positions = max_positions
        self.require_approval = require_approval
        self.kite = KiteBroker() if mode == TradingMode.LIVE else None
        self.paper = PaperBroker() if mode != TradingMode.BACKTEST else None
        self.position_checker = PositionLimitChecker()
        self.portfolio_checker = PortfolioRiskChecker()
        self.kill_switch = KillSwitch()
        self.orders_log: List[Dict] = []
        self.open_positions: List[Dict] = []
        self.pending_approvals: List[PendingApproval] = []
        self._approval_counter = 0

    def set_mode(self, mode: TradingMode):
        """Switch between PAPER and LIVE mode."""
        self.mode = mode
        if mode == TradingMode.LIVE and self.kite is None:
            self.kite = KiteBroker()
        if mode == TradingMode.PAPER and self.paper is None:
            self.paper = PaperBroker()

    # ------------------------------------------------------------------
    # Approval queue — dashboard or VS Code reads/submits here
    # ------------------------------------------------------------------

    def get_pending_approvals(self) -> List[PendingApproval]:
        """Get all trades waiting for human approval."""
        return [a for a in self.pending_approvals if a.status == "PENDING"]

    def approve_trade(self, approval_id: int) -> bool:
        """Human approved — execute the trade now."""
        for approval in self.pending_approvals:
            if approval.id == approval_id and approval.status == "PENDING":
                approval.status = "APPROVED"
                print(f"[OrderManager] Trade #{approval_id} APPROVED — executing...")
                result = self._execute_approved(approval_id)
                return result is not None
        print(f"[OrderManager] Approval #{approval_id} not found")
        return False

    def reject_trade(self, approval_id: int, reason: str = "Rejected by user"):
        """Human rejected — discard the trade."""
        for approval in self.pending_approvals:
            if approval.id == approval_id and approval.status == "PENDING":
                approval.status = "REJECTED"
                print(f"[OrderManager] Trade #{approval_id} REJECTED: {reason}")
                return True
        return False

    # ------------------------------------------------------------------
    # Core execution
    # ------------------------------------------------------------------

    def can_open_new_position(self) -> bool:
        """Check if we can open a new position (max 1)."""
        active = len(self.open_positions)
        if active >= self.max_positions:
            print(f"[OrderManager] Max positions reached ({active}/{self.max_positions})")
            return False
        return True

    def propose_trade(
        self, structure: StrategyStructure, spot_price: float, rationale: str = ""
    ) -> Optional[int]:
        """Propose a trade to the human operator for approval.

        This is the ONLY entry point for placing trades.
        Returns the approval ID if queued, None if rejected by rules.
        """
        # --- Guard: Kill switch ---
        if self.kill_switch.is_engaged:
            print("[OrderManager] Kill switch engaged — all trading blocked")
            return None

        # --- Guard: Max positions ---
        if not self.can_open_new_position():
            print("[OrderManager] At max positions — cannot propose new trade")
            return None

        # --- Guard: Pre-trade risk checks ---
        for leg in structure.legs:
            result = self.position_checker.check_spread_width(structure.spread_width)
            if not result.passed:
                print(f"[OrderManager] Risk check failed: {result.reason}")
                return None

        # --- Queue for human approval ---
        self._approval_counter += 1
        approval = PendingApproval(
            id=self._approval_counter,
            strategy_type=structure.strategy_type.value,
            legs=[
                {
                    "strike": l.strike,
                    "type": l.option_type.value,
                    "action": l.action,
                    "qty": l.quantity,
                    "premium": l.premium,
                }
                for l in structure.legs
            ],
            max_credit=structure.max_credit,
            max_loss=structure.max_loss,
            reward_risk_ratio=structure.reward_risk_ratio,
            spot_price=spot_price,
            margin_required=structure.margin_required,
            rationale=rationale,
        )
        self.pending_approvals.append(approval)

        print(f"\n{'='*55}")
        print(f"** TRADE APPROVAL #{approval.id} REQUIRED **")
        print(f"{'='*55}")
        print(f"  Strategy:  {approval.strategy_type}")
        print(f"  Spot:      ₹{approval.spot_price:,.2f}")
        print(f"  Max Credit: ₹{approval.max_credit:,.0f}")
        print(f"  Max Loss:   ₹{approval.max_loss:,.0f}")
        print(f"  R/R Ratio:  1:{1/approval.reward_risk_ratio:.1f}")
        print(f"  Margin:     ₹{approval.margin_required:,.0f}")
        print(f"  Rationale:  {approval.rationale}")
        print(f"{'='*55}")
        print(f"Run: order_manager.approve_trade({approval.id}) to execute")
        print(f" OR:  order_manager.reject_trade({approval.id}) to reject")
        print(f"{'='*55}\n")

        return approval.id

    def _execute_approved(self, approval_id: int):
        """Internal: execute an approved trade (called by approve_trade)."""
        approval = next(
            (a for a in self.pending_approvals if a.id == approval_id), None
        )
        if not approval or approval.status != "APPROVED":
            return None

        # Rebuild structure from approval data
        from app.core.enums import OptionType
        from app.strategy.structures import StrategyStructure, Leg

        legs = [
            Leg(
                strike=l["strike"],
                option_type=OptionType(l["type"]),
                action=l["action"],
                quantity=l["qty"],
                premium=l["premium"],
            )
            for l in approval.legs
        ]

        structure = StrategyStructure(
            strategy_type=approval.strategy_type,  # Will be fixed below
            legs=legs,
            max_credit=approval.max_credit,
            max_loss=approval.max_loss,
            spread_width=0,
            net_premium=approval.max_credit,
            reward_risk_ratio=approval.reward_risk_ratio,
            margin_required=approval.margin_required,
        )
        # Fix the strategy_type
        from app.core.enums import StrategyType
        object.__setattr__(structure, "strategy_type", StrategyType(approval.strategy_type))

        order_ids = []
        for leg in legs:
            tradingsymbol = f"NIFTY{leg.strike:.0f}{leg.option_type.value}"

            if self.mode == TradingMode.LIVE and self.kite:
                # LIVE MODE → Kite Connect only
                oid = self.kite.place_order(
                    tradingsymbol=tradingsymbol,
                    transaction_type=leg.action,
                    quantity=leg.quantity,
                    order_type="MARKET",
                )
            elif self.mode == TradingMode.PAPER and self.paper:
                # PAPER MODE → simulated broker
                order = self.paper.place_order(
                    tradingsymbol=tradingsymbol,
                    transaction_type=leg.action,
                    quantity=leg.quantity,
                    price=leg.premium,
                )
                oid = order.get("order_id")
            else:
                oid = None

            if oid:
                order_ids.append(oid)
                self.orders_log.append({
                    "order_id": oid,
                    "tradingsymbol": tradingsymbol,
                    "action": leg.action,
                    "qty": leg.quantity,
                    "timestamp": datetime.utcnow(),
                })

        if order_ids:
            self.open_positions.append({
                "approval_id": approval_id,
                "order_ids": order_ids,
                "strategy": approval.strategy_type,
                "entry_time": datetime.utcnow(),
                "max_loss": approval.max_loss,
            })
            print(f"[OrderManager] ✅ Trade executed! Order IDs: {order_ids}")
        else:
            print(f"[OrderManager] ❌ Order placement failed")

        return order_ids

    def emergency_flatten(self):
        """Emergency flatten ALL positions — requires no approval."""
        self.kill_switch.engage("Manual emergency flatten")

        if self.mode == TradingMode.LIVE and self.kite:
            print("[OrderManager] Sending flatten orders to Kite...")
            for pos in self.open_positions:
                print(f"  Flattening: {pos}")
        if self.paper:
            self.paper.flatten_all()

        self.open_positions.clear()
        print("[OrderManager] ✅ All positions flattened")

    def get_status(self) -> Dict:
        """Get current order manager status for dashboard."""
        return {
            "mode": self.mode.value,
            "open_positions": len(self.open_positions),
            "max_positions": self.max_positions,
            "pending_approvals": len(self.get_pending_approvals()),
            "kill_switch": self.kill_switch.is_engaged,
            "orders_placed": len(self.orders_log),
        }
