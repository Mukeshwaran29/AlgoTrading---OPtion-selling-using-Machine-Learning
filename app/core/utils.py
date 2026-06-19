"""Shared utility functions."""

import json
import hashlib
from datetime import datetime
from typing import Any, Dict
from pathlib import Path


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """Safe division returning default when dividing by zero."""
    if b == 0:
        return default
    return a / b


def round_to_tick(price: float, tick_size: float = 0.05) -> float:
    """Round price to nearest tick size."""
    return round(price / tick_size) * tick_size


def hash_dict(d: Dict[str, Any]) -> str:
    """Create a deterministic hash of a dictionary."""
    raw = json.dumps(d, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def ensure_dir(path: Path) -> Path:
    """Ensure directory exists, creating if needed."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def format_currency(value: float) -> str:
    """Format value as Indian rupee currency string."""
    if abs(value) >= 1_00_00_000:  # Crore
        return f"₹{value / 1_00_00_000:,.2f}Cr"
    elif abs(value) >= 1_00_000:  # Lakh
        return f"₹{value / 1_00_000:,.2f}L"
    else:
        return f"₹{value:,.2f}"


def format_pct(value: float) -> str:
    """Format as percentage string."""
    return f"{value * 100:.2f}%" if abs(value) < 1 else f"{value:.2f}%"


def current_timestamp() -> str:
    """Get current timestamp string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def truncate_text(text: str, max_len: int = 500) -> str:
    """Truncate text to max_len characters."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."
