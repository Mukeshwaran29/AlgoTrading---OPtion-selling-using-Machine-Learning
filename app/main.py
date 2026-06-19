"""FastAPI application entry point for the ML Option Selling Platform."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes_health import router as health_router
from app.api.routes_backtest import router as backtest_router
from app.api.routes_live import router as live_router
from app.api.routes_positions import router as positions_router
from app.api.routes_reports import router as reports_router
from app.api.routes_model import router as model_router
from app.core.errors import register_error_handlers
from app.logging_config import setup_logging, get_logger
from app.config import settings

# Initialize logging
logger = setup_logging()

app = FastAPI(
    title="ML Option Selling Platform",
    description="ML-Assisted Defined-Risk Option Selling Platform for NIFTY/Nifty 50",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register centralized error handlers
register_error_handlers(app)

# Routes
app.include_router(health_router)
app.include_router(backtest_router)
app.include_router(live_router)
app.include_router(positions_router)
app.include_router(reports_router)
app.include_router(model_router)


@app.on_event("startup")
async def startup():
    logger.info(f"Starting ML Option Selling Platform v1.0.0")
    logger.info(f"Environment: {settings.app_env}")
    logger.info(f"Live Mode: {settings.live_mode}")
    logger.info(f"Database: {settings.db_host}:{settings.db_port}/{settings.db_name}")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down ML Option Selling Platform")
