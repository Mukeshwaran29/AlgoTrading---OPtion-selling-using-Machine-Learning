"""Script to generate synthetic historical data for development."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.data.storage import DataStore
from app.data.ingest_historical import ingest_and_store_historical


def main():
    print("=" * 50)
    print("Generating synthetic historical data...")
    print("=" * 50)

    store = DataStore()
    ingest_and_store_historical(store)

    # Verify
    spot = store.load_spot_data()
    chain = store.load_option_chain()
    print(f"\nVerification:")
    print(f"  Spot data: {len(spot)} rows")
    print(f"  Option chain: {len(chain)} rows")
    print("\nDone! Data stored in ./data/ directory")


if __name__ == "__main__":
    main()
