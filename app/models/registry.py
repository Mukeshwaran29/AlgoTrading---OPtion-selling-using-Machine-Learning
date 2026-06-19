"""Model registry for versioning, tracking, and deployment management."""

import json
from datetime import datetime
from typing import Optional, Dict, List
from app.config import settings
from app.db.session import get_sync_session
from app.db.models import ModelRegistry


class ModelRegistryClient:
    """Manages model versioning and registry operations."""

    def register_model(
        self,
        model_name: str,
        model_type: str,
        version: str,
        model_path: str,
        feature_list: list,
        target_column: str,
        metrics: Dict,
        num_samples: int,
        training_duration_sec: float,
    ) -> int:
        """Register a new model version in the database."""
        session = get_sync_session()
        try:
            entry = ModelRegistry(
                model_name=model_name,
                model_type=model_type,
                version=version,
                model_path=model_path,
                feature_list=feature_list,
                target_column=target_column,
                cv_auc_mean=metrics.get("cv_auc_mean"),
                cv_auc_std=metrics.get("cv_auc_std"),
                precision=metrics.get("precision"),
                recall=metrics.get("recall"),
                f1_score=metrics.get("f1"),
                calibration_error=metrics.get("calibration_error"),
                feature_importance=metrics.get("feature_importance"),
                training_date=datetime.utcnow(),
                training_duration_sec=training_duration_sec,
                num_samples=num_samples,
                is_active=False,
            )
            session.add(entry)
            session.commit()
            return entry.id
        finally:
            session.close()

    def activate_model(self, model_id: int):
        """Set a model as the active production model."""
        session = get_sync_session()
        try:
            session.query(ModelRegistry).filter(
                ModelRegistry.is_active == True
            ).update({"is_active": False})
            session.query(ModelRegistry).filter(
                ModelRegistry.id == model_id
            ).update({"is_active": True})
            session.commit()
        finally:
            session.close()

    def get_active_model(self) -> Optional[ModelRegistry]:
        """Get the currently active model."""
        session = get_sync_session()
        try:
            return session.query(ModelRegistry).filter(
                ModelRegistry.is_active == True
            ).first()
        finally:
            session.close()

    def list_models(self) -> List[Dict]:
        """List all registered models."""
        session = get_sync_session()
        try:
            models = session.query(ModelRegistry).order_by(
                ModelRegistry.training_date.desc()
            ).all()
            return [
                {
                    "id": m.id,
                    "model_name": m.model_name,
                    "model_type": m.model_type,
                    "version": m.version,
                    "cv_auc_mean": m.cv_auc_mean,
                    "is_active": m.is_active,
                    "training_date": m.training_date.isoformat() if m.training_date else None,
                }
                for m in models
            ]
        finally:
            session.close()
