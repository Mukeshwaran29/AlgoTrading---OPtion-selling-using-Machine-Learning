"""Script to train and register a new ML model."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.retrain_service import RetrainService
from app.db.session import init_db_sync


def main():
    print("=" * 50)
    print("ML Model Training Pipeline")
    print("=" * 50)

    # Initialize database
    print("\n[1/2] Initializing database...")
    init_db_sync()

    # Train model
    print("\n[2/2] Training model...")
    service = RetrainService()
    result = service.retrain()

    print(f"\n{'=' * 50}")
    print(f"Training Complete!")
    print(f"Best Model: {result['best_model_name']}")
    print(f"CV Results: {result['cv_results']}")
    print(f"Samples: {result['num_samples']}")
    print(f"Features: {result['num_features']}")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
