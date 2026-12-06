"""Module 4 - automatic alert system with history."""

from datetime import date, datetime
from typing import Callable, List, Optional

from .config import STATUS_ACKNOWLEDGED, STATUS_ACTIVE
from .database import Database
from .models import Alert, DatabaseError


class AlertService:
    """Creates, stores and lists alerts. Listeners (e.g. the GUI) can
    subscribe to be told about every new alert."""

    def __init__(self, db: Database):
        self._db = db
        self._listeners: List[Callable[[Alert], None]] = []

    def subscribe(self, listener: Callable[[Alert], None]):
        self._listeners.append(listener)

    def raise_alert(self, alert_type: str, description: str,
                    when: Optional[datetime] = None) -> Alert:
        alert = Alert(when or datetime.now().replace(microsecond=0),
                      alert_type, description, STATUS_ACTIVE)
        alert.alert_id = self._db.add_alert(alert)
        for listener in self._listeners:
            try:
                listener(alert)
            except Exception:
                pass  # a broken listener must never stop monitoring
        return alert

    def history(self, start: Optional[date] = None, end: Optional[date] = None,
                status: Optional[str] = None) -> List[Alert]:
        return self._db.get_alerts(start, end, status)

    def active_count(self) -> int:
        return self._db.count_alerts(STATUS_ACTIVE)

    def acknowledge(self, alert_id: int):
        if not self._db.set_alert_status(alert_id, STATUS_ACKNOWLEDGED):
            raise DatabaseError(f"Alert {alert_id} no longer exists.")
