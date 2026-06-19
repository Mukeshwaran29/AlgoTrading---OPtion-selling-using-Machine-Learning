"""Live trading and signal API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict
from app.core.enums import TradingMode
from app.services.signal_service import SignalService
from app.execution.order_manager import OrderManager
from app.api.dependencies import get_signal_service, get_order_manager

router = APIRouter(prefix="/api/live", tags=["Live Trading"])


@router.get("/signals")
async def get_live_signals(
    signal_service: SignalService = Depends(get_signal_service),
):
    """Get current trading signals."""
    return {"signals": [], "message": "No live data stream active"}


@router.get("/approvals")
async def get_pending_approvals(
    order_manager: OrderManager = Depends(get_order_manager),
):
    """Get trades waiting for human approval."""
    approvals = order_manager.get_pending_approvals()
    return {
        "pending": [
            {
                "id": a.id,
                "strategy": a.strategy_type,
                "max_credit": a.max_credit,
                "max_loss": a.max_loss,
                "spot_price": a.spot_price,
                "rationale": a.rationale,
            }
            for a in approvals
        ]
    }


@router.post("/approve/{approval_id}")
async def approve_trade(
    approval_id: int,
    order_manager: OrderManager = Depends(get_order_manager),
):
    """Approve a pending trade and execute it."""
    success = order_manager.approve_trade(approval_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Approval #{approval_id} not found or already processed")
    return {"status": "approved", "approval_id": approval_id}


@router.post("/reject/{approval_id}")
async def reject_trade(
    approval_id: int,
    order_manager: OrderManager = Depends(get_order_manager),
):
    """Reject a pending trade."""
    success = order_manager.reject_trade(approval_id, "Rejected via API")
    if not success:
        raise HTTPException(status_code=404, detail=f"Approval #{approval_id} not found")
    return {"status": "rejected", "approval_id": approval_id}


@router.post("/mode/{mode}")
async def set_trading_mode(
    mode: str,
    order_manager: OrderManager = Depends(get_order_manager),
):
    """Switch between paper and live trading."""
    try:
        tm = TradingMode(mode.upper())
        order_manager.set_mode(tm)
        return {"mode": mode, "status": "switched"}
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid mode: {mode}")


@router.get("/status")
async def get_live_status(
    order_manager: OrderManager = Depends(get_order_manager),
):
    """Get current live trading status."""
    return order_manager.get_status()


@router.post("/flatten")
async def emergency_flatten(
    order_manager: OrderManager = Depends(get_order_manager),
):
    """Emergency flatten all positions."""
    order_manager.emergency_flatten()
    return {"status": "all_positions_flattened"}
