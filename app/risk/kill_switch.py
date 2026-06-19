"""Emergency kill switch for halting live trading."""

from datetime import datetime
from typing import Optional, Callable


class KillSwitch:
    """Emergency stop mechanism for live trading operations."""

    def __init__(self):
        self._engaged = False
        self._engaged_at: Optional[datetime] = None
        self._reason: str = ""
        self._callbacks: list = []

    def register_callback(self, callback: Callable):
        """Register function to call when kill switch is triggered."""
        self._callbacks.append(callback)

    @property
    def is_engaged(self) -> bool:
        return self._engaged

    def engage(self, reason: str):
        """Engage kill switch - halt all trading immediately."""
        self._engaged = True
        self._engaged_at = datetime.utcnow()
        self._reason = reason

        # Log risk event (lazy import to avoid DB dependency on import)
        self._log_risk_event(reason)

        # Execute callbacks (e.g., flatten positions)
        for cb in self._callbacks:
            try:
                cb()
            except Exception as e:
                print(f"[KillSwitch] Callback error: {e}")

        print(f"[KillSwitch] ENGAGED at {self._engaged_at}: {reason}")

    def disengage(self):
        """Release kill switch - resume normal operations."""
        self._engaged = False
        self._engaged_at = None
        self._reason = ""
        print("[KillSwitch] Disengaged - trading resumed")

    def check_before_trade(self) -> bool:
        """Check if trading is allowed."""
        if self._engaged:
            print(f"[KillSwitch] Trading blocked: {self._reason}")
            return False
        return True

    def _log_risk_event(self, reason: str):
        """Log risk event to DB (gracefully handles missing DB)."""
        try:
            from app.db.session import get_sync_session
            from app.db.models import RiskEvent
            session = get_sync_session()
            try:
                event = RiskEvent(
                    event_type="KILL_SWITCH",
                    severity="CRITICAL",
                    message=reason,
                    details={"engaged_at": str(self._engaged_at)},
                )
                session.add(event)
                session.commit()
            except Exception:
                pass  # DB unavailable — non-critical for kill switch
            finally:
                session.close()
        except Exception:
            pass  # DB module not available
