"""Fill simulation for backtesting."""


def simulate_fill(
    order_type: str,
    bid: float,
    ask: float,
    slippage_pct: float = 0.0,
) -> float:
    """Simulate order fill price.

    For sell orders, fills at bid (minus slippage).
    For buy orders, fills at ask (plus slippage).
    """
    if order_type.upper() == "SELL":
        return bid * (1 - slippage_pct)
    return ask * (1 + slippage_pct)
