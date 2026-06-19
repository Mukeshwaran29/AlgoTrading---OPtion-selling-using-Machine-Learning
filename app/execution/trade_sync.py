"""Trade synchronization between broker and internal state."""

from typing import Dict, List, Optional
from app.db.session import get_sync_session
from app.db.models import Trade, OrderLog, Position
from app.execution.kite_client import KiteBroker


class TradeSync:
    """Sync trades and positions between broker and database."""

    def __init__(self):
        self.broker = KiteBroker()

    def sync_positions(self):
        """Sync current positions from broker to database."""
        broker_positions = self.broker.get_positions()

        session = get_sync_session()
        try:
            for bp in broker_positions:
                existing = session.query(Position).filter(
                    Position.tradingsymbol == bp.get("tradingsymbol")
                ).first()

                if existing:
                    existing.net_qty = bp.get("quantity", 0)
                    existing.mtm = bp.get("mtm", 0)
                    existing.pnl = bp.get("pnl", 0)
                else:
                    pos = Position(
                        tradingsymbol=bp.get("tradingsymbol"),
                        exchange=bp.get("exchange"),
                        net_qty=bp.get("quantity", 0),
                        mtm=bp.get("mtm", 0),
                        pnl=bp.get("pnl", 0),
                    )
                    session.add(pos)
            session.commit()
        finally:
            session.close()
