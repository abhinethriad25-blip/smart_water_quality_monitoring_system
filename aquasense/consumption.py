"""Module 2 - water-consumption tracking."""

from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from .alerts import AlertService
from .config import (ALERT_CONSUMPTION, SPIKE_MIN_HISTORY, SPIKE_PERCENT,
                     SPIKE_WINDOW_DAYS)
from .database import Database
from .models import Alert, ConsumptionRecord, DatabaseError, ValidationError
from .validators import ConsumptionValidator, parse_date


class ConsumptionTracker:
    def __init__(self, db: Database, alerts: AlertService):
        self._db = db
        self._alerts = alerts
        self._validator = ConsumptionValidator()

    # ------------------------------------------------------------ record
    def record(self, day, quantity) -> Tuple[ConsumptionRecord, Optional[Alert]]:
        """Store one day's consumption (litres) and check for a spike."""
        day = parse_date(day, "Date", default_today=True)
        if day > date.today():
            raise ValidationError("Date cannot be in the future.")
        litres = self._validator.validate(quantity)
        if self._db.get_consumption_on(day):
            raise ValidationError(
                f"Consumption for {day} is already saved. Delete that record first "
                "if you need to correct it.")
        record = ConsumptionRecord(day, litres)
        record.record_id = self._db.add_consumption(record)
        return record, self._check_spike(record)

    def _check_spike(self, record: ConsumptionRecord) -> Optional[Alert]:
        """Alert if this day is well above the average of the previous days."""
        previous = self._db.get_consumption(
            record.date - timedelta(days=SPIKE_WINDOW_DAYS),
            record.date - timedelta(days=1))
        if len(previous) < SPIKE_MIN_HISTORY:
            return None
        average = sum(r.quantity for r in previous) / len(previous)
        limit = average * (1 + SPIKE_PERCENT / 100)
        if record.quantity <= limit:
            return None
        rise = (record.quantity / average - 1) * 100
        text = (f"Unusual consumption on {record.date}: {record.quantity:g} L is "
                f"{rise:.0f}% above the {len(previous)}-day average of {average:.0f} L")
        return self._alerts.raise_alert(
            ALERT_CONSUMPTION, text,
            datetime_for(record.date))

    # ----------------------------------------------------------- queries
    def history(self, start: Optional[date] = None,
                end: Optional[date] = None) -> List[ConsumptionRecord]:
        return self._db.get_consumption(start, end)

    def delete(self, record_id: int):
        if not self._db.delete_consumption(record_id):
            raise DatabaseError(f"Record {record_id} no longer exists.")

    def today(self) -> Optional[ConsumptionRecord]:
        return self._db.get_consumption_on(date.today())

    # ------------------------------------------------------- calculations
    def total(self, start: Optional[date] = None, end: Optional[date] = None) -> float:
        return sum(r.quantity for r in self._db.get_consumption(start, end))

    def average(self, start: Optional[date] = None, end: Optional[date] = None) -> float:
        records = self._db.get_consumption(start, end)
        return sum(r.quantity for r in records) / len(records) if records else 0.0

    def month_comparison(self, reference: Optional[date] = None) -> Dict[str, float]:
        """Compare the month of `reference` with the month before it.
        Daily averages are compared (not totals) so a half-finished month is fair."""
        ref = reference or date.today()
        this_start = ref.replace(day=1)
        last_end = this_start - timedelta(days=1)
        last_start = last_end.replace(day=1)
        this_records = self._db.get_consumption(this_start, ref)
        last_records = self._db.get_consumption(last_start, last_end)
        this_total = sum(r.quantity for r in this_records)
        last_total = sum(r.quantity for r in last_records)
        this_avg = this_total / len(this_records) if this_records else 0.0
        last_avg = last_total / len(last_records) if last_records else 0.0
        change = ((this_avg - last_avg) / last_avg * 100) if last_avg else None
        return {"this_total": this_total, "last_total": last_total,
                "this_daily_avg": this_avg, "last_daily_avg": last_avg,
                "change_percent": change}


def datetime_for(day: date):
    """Alert timestamp for a day-level event (noon of that day, or now if today)."""
    from datetime import datetime
    if day == date.today():
        return datetime.now().replace(microsecond=0)
    return datetime.combine(day, datetime.min.time()).replace(hour=12)
