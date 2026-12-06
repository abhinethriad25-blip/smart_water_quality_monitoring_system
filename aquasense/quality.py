"""Module 1 - water-quality monitoring."""

from datetime import date, datetime
from typing import List, Optional, Tuple

from .alerts import AlertService
from .config import ALERT_QUALITY, THRESHOLDS
from .database import Database
from .models import Alert, DatabaseError, WaterReading
from .validators import ReadingValidator, parse_datetime


class ThresholdChecker:
    """Compares a reading with the configured safe ranges."""

    def check(self, reading: WaterReading) -> List[str]:
        problems = []
        for key, t in THRESHOLDS.items():
            value = getattr(reading, key)
            if value < t.minimum:
                side = "below"
            elif value > t.maximum:
                side = "above"
            else:
                continue
            problems.append(f"{t.label} {value:g} {t.unit} is {side} the safe range "
                            f"({t.describe()})".replace("  ", " "))
        return problems

    def status_of(self, key: str, value: float) -> bool:
        """True when this single value is inside its safe range."""
        return THRESHOLDS[key].contains(value)


class QualityMonitor:
    def __init__(self, db: Database, alerts: AlertService):
        self._db = db
        self._alerts = alerts
        self._validator = ReadingValidator()
        self.checker = ThresholdChecker()

    def record_reading(self, ph, tds, turbidity, temperature,
                       when=None) -> Tuple[WaterReading, List[Alert]]:
        """Validate, store and check one reading.
        Returns the saved reading and any alerts it triggered."""
        values = self._validator.validate(ph, tds, turbidity, temperature)
        reading = WaterReading(date_time=parse_datetime(when), **values)
        reading.reading_id = self._db.add_reading(reading)
        raised = [self._alerts.raise_alert(ALERT_QUALITY, text, reading.date_time)
                  for text in self.checker.check(reading)]
        return reading, raised

    def history(self, start: Optional[date] = None,
                end: Optional[date] = None) -> List[WaterReading]:
        return self._db.get_readings(start, end)

    def latest(self) -> Optional[WaterReading]:
        return self._db.latest_reading()

    def delete(self, reading_id: int):
        if not self._db.delete_reading(reading_id):
            raise DatabaseError(f"Reading {reading_id} no longer exists.")
