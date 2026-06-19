"""Logging configuration for the trading platform.

Uses loguru for structured logging with proper formatting.
"""

import sys
from loguru import logger
from app.config import settings


def setup_logging():
    """Configure structured logging for the application."""
    level = settings.log_level.upper()

    # Remove default handler
    logger.remove()

    # Add console handler with structured format
    logger.add(
        sys.stdout,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        level=level,
        colorize=True,
    )

    # Add file handler for persistent logs
    logger.add(
        "logs/trading_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name} | {message}",
        level="DEBUG",
        rotation="1 day",
        retention="30 days",
        compression="zip",
    )

    logger.info(f"Logging configured — level={level}")
    return logger


def get_logger(name: str):
    """Get a named logger instance."""
    return logger.bind(module=name)
