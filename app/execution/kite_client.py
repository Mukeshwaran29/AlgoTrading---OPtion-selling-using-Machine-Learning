"""Kite Connect broker integration for live trading with retry logic."""

from kiteconnect import KiteConnect
import pandas as pd
from typing import Optional, Dict, List
from datetime import datetime
from app.config import settings
from app.core.enums import OrderType, TransactionType, ProductType, VarietyType
from app.core.retry import retry
from app.logging_config import get_logger

logger = get_logger(__name__)


class KiteBroker:
    """Zerodha Kite Connect broker client with retry and structured logging."""

    def __init__(self):
        self.api_key = settings.kite_api_key
        self.api_secret = settings.kite_api_secret
        self.access_token = settings.kite_access_token
        self.client: Optional[KiteConnect] = None
        self._connect()

    def _connect(self):
        if not self.api_key:
            logger.warning("No Kite API key configured — running in stub mode")
            return

        self.client = KiteConnect(api_key=self.api_key)
        if self.access_token:
            self.client.set_access_token(self.access_token)
            logger.info("Connected to Kite Connect")
        else:
            logger.warning("No access token — need to login")

    def login_url(self) -> str:
        """Get login URL for generating access token."""
        if self.client:
            return self.client.login_url()
        return ""

    def generate_session(self, request_token: str) -> Dict:
        """Generate session from request token."""
        if self.client:
            data = self.client.generate_session(request_token, self.api_secret)
            self.access_token = data.get("access_token", "")
            self.client.set_access_token(self.access_token)
            return data
        return {}

    @retry(max_retries=3, base_delay=1.0, exceptions=(ConnectionError, TimeoutError))
    def place_order(
        self,
        tradingsymbol: str,
        exchange: str = "NFO",
        transaction_type: str = TransactionType.SELL.value,
        quantity: int = 75,
        order_type: str = OrderType.MARKET.value,
        product: str = ProductType.NRML.value,
        variety: str = VarietyType.REGULAR.value,
        price: float = 0,
        trigger_price: float = 0,
    ) -> Optional[str]:
        """Place an order with Kite Connect. Retries on transient failures."""
        if self.client is None:
            stub_id = f"STUB_{datetime.utcnow().timestamp()}"
            logger.info(f"[Stub] Would place: {transaction_type} {quantity} {tradingsymbol}")
            return stub_id

        try:
            order_id = self.client.place_order(
                variety=variety,
                exchange=exchange,
                tradingsymbol=tradingsymbol,
                transaction_type=transaction_type,
                quantity=quantity,
                order_type=order_type,
                product=product,
                price=price if order_type != "MARKET" else 0,
                trigger_price=trigger_price,
            )
            logger.info(f"Order placed: {order_id} | {transaction_type} {quantity} {tradingsymbol}")
            return order_id
        except Exception as e:
            logger.error(f"Order failed: {e} | {tradingsymbol}")
            return None

    @retry(max_retries=2, base_delay=0.5, exceptions=(ConnectionError,))
    def get_quote(self, symbol: str = "NIFTY") -> Optional[Dict]:
        """Get current quote for a symbol."""
        if self.client:
            try:
                key = f"NSE:NIFTY" if symbol == "NIFTY" else f"NFO:{symbol}"
                return self.client.quote(key)
            except Exception as e:
                logger.error(f"Quote error for {symbol}: {e}")
        return None

    def get_positions(self) -> List[Dict]:
        """Get current positions."""
        if self.client:
            try:
                return self.client.positions().get("net", [])
            except Exception as e:
                logger.error(f"Positions error: {e}")
        return []

    def get_orders(self) -> List[Dict]:
        """Get order history."""
        if self.client:
            try:
                return self.client.orders()
            except Exception as e:
                logger.error(f"Orders error: {e}")
        return []
