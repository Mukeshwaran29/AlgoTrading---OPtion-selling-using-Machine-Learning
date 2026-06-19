"""Centralized error handling for the trading platform.

Custom exception hierarchy + FastAPI exception handlers.
"""

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR
import traceback
import logging

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base application exception — all custom errors inherit from this."""

    def __init__(self, message: str, status_code: int = 500, details: dict = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class TradingError(AppError):
    """Trading-specific errors (risk violations, position limits, etc.)."""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, status_code=400, details=details)


class BrokerError(AppError):
    """Broker API errors (Kite Connect failures, order rejections, etc.)."""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, status_code=502, details=details)


class DataError(AppError):
    """Data errors (missing data, stale data, etc.)."""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, status_code=404, details=details)


class ConfigError(AppError):
    """Configuration errors (missing API keys, invalid settings)."""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, status_code=500, details=details)


def register_error_handlers(app):
    """Register all exception handlers on a FastAPI application."""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        logger.error(
            "AppError: %s | status=%d | details=%s",
            exc.message, exc.status_code, exc.details,
            extra={"request_url": str(request.url)},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": exc.detail,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled exception: %s\n%s",
            exc, traceback.format_exc(),
            extra={"request_url": str(request.url)},
        )
        return JSONResponse(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": "Internal server error",
            },
        )

    return app
