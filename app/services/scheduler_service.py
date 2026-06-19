"""Automated data collection scheduler.

Runs data collection at configurable intervals during market hours
using APScheduler. Designed to be started with the FastAPI app.
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.data.ingest_live_kite import LiveDataIngestor


class DataCollectionScheduler:
    """Schedules automatic data collection during market hours."""

    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.ingestor = LiveDataIngestor()
        self._setup_jobs()

    def _setup_jobs(self):
        """Setup scheduled jobs for data collection."""

        # Snapshot every 15 minutes during market hours (Mon-Fri, 9:15-15:30 IST)
        self.scheduler.add_job(
            self.collect_snapshot,
            CronTrigger(
                day_of_week="mon-fri",
                hour="9-15",
                minute="*/15",
                timezone="Asia/Kolkata",
            ),
            id="market_snapshot",
            name="Collect option chain snapshot every 15 min",
            misfire_grace_time=60,
        )

        # EOD collection at 15:45 IST (after market close)
        self.scheduler.add_job(
            self.collect_eod,
            CronTrigger(
                day_of_week="mon-fri",
                hour="15",
                minute="45",
                timezone="Asia/Kolkata",
            ),
            id="eod_collection",
            name="End of day data collection",
            misfire_grace_time=300,
        )

        print(f"[Scheduler] Jobs configured:")
        for job in self.scheduler.get_jobs():
            print(f"  - {job.name} ({job.trigger})")

    def collect_snapshot(self):
        """Collect a market data snapshot."""
        try:
            print(f"[Scheduler] 📡 Snapshot at {datetime.now().strftime('%H:%M:%S')}")
            spot = self.ingestor.fetch_real_spot_data(days=5)
            quote = self.ingestor.fetch_realtime_quote()
            chain = self.ingestor.fetch_option_chain_snapshot()
            snap_count = len(chain) if len(chain) > 0 else 0
            print(f"[Scheduler] ✅ Spot={len(spot)} Chain={snap_count}")
        except Exception as e:
            print(f"[Scheduler] ❌ Snapshot failed: {e}")

    def collect_eod(self):
        """Collect end-of-day data."""
        try:
            print(f"[Scheduler] 📊 EOD at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            spot = self.ingestor.fetch_real_spot_data(days=60)
            print(f"[Scheduler] ✅ EOD: {len(spot)} spot records")
        except Exception as e:
            print(f"[Scheduler] ❌ EOD failed: {e}")

    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            print("[Scheduler] ✅ Started - auto-collecting data during market hours")
            print("  Every 15 min: Option chain snapshots")
            print("  15:45 IST: End-of-day data")
        return self

    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            print("[Scheduler] Stopped")


# Global instance
scheduler = DataCollectionScheduler()
