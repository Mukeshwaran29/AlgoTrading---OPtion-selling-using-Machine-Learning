"""Model retraining service - scheduled retraining of ML models."""

from app.data.storage import DataStore
from app.data.ingest_historical import ingest_and_store_historical
from app.features.feature_pipeline import build_training_dataset
from app.models.train import train_models
from app.models.registry import ModelRegistryClient


class RetrainService:
    """Orchestrates end-to-end model retraining pipeline."""

    def __init__(self):
        self.store = DataStore()
        self.registry = ModelRegistryClient()

    def retrain(self) -> dict:
        """Run full retraining pipeline."""
        print("[Retrain] Starting model retraining...")

        # 1. Load latest data
        spot = self.store.load_spot_data()
        chain = self.store.load_option_chain()

        if len(spot) == 0 or len(chain) == 0:
            print("[Retrain] No data found - generating synthetic data")
            ingest_and_store_historical(self.store)
            spot = self.store.load_spot_data()
            chain = self.store.load_option_chain()

        # 2. Build features
        dataset = build_training_dataset(chain, spot)
        self.store.save_features(dataset, "training_data")
        print(f"[Retrain] Built dataset with {len(dataset)} rows")

        # 3. Train models
        result = train_models(dataset)

        # 4. Register model
        version = f"v1.0.{self.registry.list_models().__len__() + 1}"
        model_id = self.registry.register_model(
            model_name="option_safety_classifier",
            model_type=result["best_model_name"],
            version=version,
            model_path=result["model_path"],
            feature_list=result["feature_columns"],
            target_column="expired_worthless",
            metrics={
                "cv_auc_mean": result["cv_results"][result["best_model_name"]]["cv_auc_mean"],
                "cv_auc_std": result["cv_results"][result["best_model_name"]]["cv_auc_std"],
            },
            num_samples=result["num_samples"],
            training_duration_sec=result["all_results"][result["best_model_name"]]["training_time_sec"],
        )

        # 5. Activate
        self.registry.activate_model(model_id)

        print(f"[Retrain] Complete! Best model: {result['best_model_name']}, Version: {version}")
        return result
