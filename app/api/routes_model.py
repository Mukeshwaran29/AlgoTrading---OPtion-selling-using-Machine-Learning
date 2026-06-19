"""ML Model management API endpoints."""

from fastapi import APIRouter, Depends
from typing import Dict
from app.models.predict import Predictor
from app.models.registry import ModelRegistryClient
from app.models.explain import get_feature_importance
from app.api.dependencies import get_predictor, get_model_registry

router = APIRouter(prefix="/api/model", tags=["Model"])


@router.get("/status")
async def get_model_status(
    predictor: Predictor = Depends(get_predictor),
    registry: ModelRegistryClient = Depends(get_model_registry),
):
    """Get model status."""
    active = registry.get_active_model()
    if active:
        return {
            "model_name": active.model_name,
            "model_type": active.model_type,
            "version": active.version,
            "cv_auc_mean": active.cv_auc_mean,
            "training_date": str(active.training_date) if active.training_date else None,
        }
    return {"status": "no_active_model"}


@router.get("/history")
async def get_model_history(
    registry: ModelRegistryClient = Depends(get_model_registry),
):
    """Get model training history."""
    return {"models": registry.list_models()}


@router.get("/features/importance")
async def get_feature_importance_endpoint(
    predictor: Predictor = Depends(get_predictor),
):
    """Get feature importance from active model."""
    if predictor.is_ready():
        imp = get_feature_importance(predictor.model, predictor.feature_columns)
        return {"importance": imp.to_dict("records")}
    return {"error": "Model not loaded"}
