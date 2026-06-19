"""Position and portfolio API endpoints."""

from fastapi import APIRouter, Depends
from typing import List
from app.services.dashboard_service import DashboardService
from app.api.dependencies import get_dashboard_service

router = APIRouter(prefix="/api/positions", tags=["Positions"])


@router.get("/open")
async def get_open_positions(
    dashboard: DashboardService = Depends(get_dashboard_service),
):
    """Get currently open positions."""
    return {"positions": dashboard.get_open_trades()}


@router.get("/summary")
async def get_portfolio_summary(
    dashboard: DashboardService = Depends(get_dashboard_service),
):
    """Get portfolio summary."""
    return dashboard.get_portfolio_summary()
