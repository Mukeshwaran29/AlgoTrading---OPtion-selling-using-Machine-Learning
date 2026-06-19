"""Paper trading broker for simulated execution without real orders."""

import random
from datetime import datetime
from typing import Optional, Dict, List
from app.core.enums import TransactionType, OrderStatus


class PaperBroker:
    """Simulated broker for paper trading."""

    def __init__(self, fill_probability: float = 0.95):
        self.fill_probability = fill_probability
        self.orders = []
        self.positions = {}
        self.trades = []

    def place_order(
        self,
        tradingsymbol: str,
        transaction_type: str,
        quantity: int,
        price: float = 0,
        order_type: str = "MARKET",
    ) -> Dict:
        """Place a simulated order."""
        order_id = f"PAPER_{datetime.utcnow().timestamp()}_{random.randint(1000, 9999)}"

        order = {
            "order_id": order_id,
            "tradingsymbol": tradingsymbol,
            "transaction_type": transaction_type,
            "quantity": quantity,
            "price": price,
            "order_type": order_type,
            "status": OrderStatus.PENDING.value,
            "timestamp": datetime.utcnow(),
        }

        # Simulate fill
        if random.random() < self.fill_probability:
            order["status"] = OrderStatus.COMPLETE.value
            order["fill_price"] = price if price > 0 else random.uniform(
                price * 0.99, price * 1.01
            )
            order["fill_timestamp"] = datetime.utcnow()

            # Update position
            key = tradingsymbol
            qty_change = quantity if transaction_type == TransactionType.BUY.value else -quantity
            self.positions[key] = self.positions.get(key, 0) + qty_change
        else:
            order["status"] = OrderStatus.REJECTED.value
            order["rejected_reason"] = "Simulated rejection"

        self.orders.append(order)
        return order

    def get_positions(self) -> Dict:
        """Get current simulated positions."""
        return self.positions

    def flatten_all(self):
        """Flatten all positions (simulate emergency exit)."""
        self.positions = {}
        print("[PaperBroker] All positions flattened")
