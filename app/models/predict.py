"""Live inference and batch prediction using trained models."""

import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional, Dict, List
from app.config import settings
from app.features.feature_pipeline import FEATURE_COLUMNS


class Predictor:
    """Handles model loading and inference."""

    def __init__(self, model_path: Optional[Path] = None):
        self.model_path = model_path or (settings.models_dir / "best_model.pkl")
        self.model = None
        self.feature_columns = FEATURE_COLUMNS
        self._load_model()

    def _load_model(self):
        if self.model_path.exists():
            self.model = joblib.load(self.model_path)
            # Load stored feature list if available
            feat_file = self.model_path.parent / "features.txt"
            if feat_file.exists():
                with open(feat_file) as f:
                    stored = [line.strip() for line in f if line.strip()]
                    if stored:
                        self.feature_columns = stored
            print(f"[Predictor] Loaded model from {self.model_path}")
        else:
            print(f"[Predictor] WARNING: No model found at {self.model_path}")

    def is_ready(self) -> bool:
        return self.model is not None

    def predict(self, features: Dict[str, float]) -> float:
        """Predict probability for a single feature vector."""
        if not self.is_ready():
            return 0.5

        vec = np.array([[features.get(col, 0.0) for col in self.feature_columns]])
        return float(self.model.predict_proba(vec)[0, 1])

    def predict_batch(self, df: pd.DataFrame) -> np.ndarray:
        """Predict probabilities for a batch of feature vectors."""
        if not self.is_ready():
            return np.full(len(df), 0.5)

        missing = [c for c in self.feature_columns if c not in df.columns]
        if missing:
            for col in missing:
                df[col] = 0.0

        X = df[self.feature_columns].fillna(0)
        return self.model.predict_proba(X)[:, 1]

    def predict_with_confidence(self, features: Dict[str, float]) -> Dict:
        """Predict with confidence score based on probability distance from 0.5."""
        prob = self.predict(features)
        confidence = abs(prob - 0.5) * 2  # 0 to 1 scale
        return {
            "probability": prob,
            "confidence": confidence,
            "signal": "SAFE" if prob >= 0.7 else "NEUTRAL" if prob >= 0.5 else "RISKY",
        }
