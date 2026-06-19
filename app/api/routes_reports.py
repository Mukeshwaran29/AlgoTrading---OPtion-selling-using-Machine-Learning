"""Reporting API endpoints."""

from fastapi import APIRouter, Depends
from app.services.report_service import ReportService
from app.api.dependencies import get_report_service

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/backtest/latest")
async def get_latest_backtest_report(
    report_service: ReportService = Depends(get_report_service),
):
    """Get the latest backtest report text."""
    return {"report": "No backtest results yet. Run a backtest first."}


@router.post("/backtest/generate")
async def generate_backtest_report(
    report_service: ReportService = Depends(get_report_service),
):
    """Generate a report from the latest backtest results."""
    return {"status": "report generation not yet implemented"}
