"""Input validation shared by the GUI and the services."""

import math
from datetime import date, datetime
from typing import Dict, Union

from .config import MAX_DAILY_QUANTITY, THRESHOLDS
from .models import ValidationError


def parse_number(label: str, raw) -> float:
    """Convert user input to a finite float or raise ValidationError."""
    if raw is None or str(raw).strip() == "":
        raise ValidationError(f"{label} is required.")
    try:
        value = float(str(raw).strip())
    except ValueError:
        raise ValidationError(f"{label} must be a number (got '{raw}').") from None
    if math.isnan(value) or math.isinf(value):
        raise ValidationError(f"{label} must be a finite number.")
    return value


def parse_date(raw: Union[str, date, None], label: str = "Date",
               default_today: bool = False) -> date:
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    if raw is None or str(raw).strip() == "":
        if default_today:
            return date.today()
        raise ValidationError(f"{label} is required (format YYYY-MM-DD).")
    try:
        return datetime.strptime(str(raw).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(f"{label} must look like 2026-12-31.") from None


def parse_datetime(raw: Union[str, datetime, None], label: str = "Date and time") -> datetime:
    """Accepts 'YYYY-MM-DD HH:MM', 'YYYY-MM-DD HH:MM:SS' or 'YYYY-MM-DD'.
    Empty input means 'now'. Future times are rejected."""
    if isinstance(raw, datetime):
        value = raw
    elif raw is None or str(raw).strip() == "":
        return datetime.now().replace(microsecond=0)
    else:
        text = str(raw).strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                value = datetime.strptime(text, fmt)
                break
            except ValueError:
                continue
        else:
            raise ValidationError(f"{label} must look like 2026-12-31 14:30.")
    if value > datetime.now():
        raise ValidationError(f"{label} cannot be in the future.")
    return value.replace(microsecond=0)


class ReadingValidator:
    """Validates a set of water-quality inputs against possible ranges."""

    def validate(self, ph, tds, turbidity, temperature) -> Dict[str, float]:
        raw = {"ph": ph, "tds": tds, "turbidity": turbidity, "temperature": temperature}
        clean = {}
        for key, value in raw.items():
            t = THRESHOLDS[key]
            number = parse_number(t.label, value)
            if not t.hard_min <= number <= t.hard_max:
                raise ValidationError(
                    f"{t.label} {number:g} is not possible "
                    f"(allowed {t.hard_min:g} to {t.hard_max:g}). Please check the entry.")
            clean[key] = number
        return clean


class ConsumptionValidator:
    def validate(self, quantity) -> float:
        value = parse_number("Quantity", quantity)
        if value <= 0:
            raise ValidationError("Quantity must be greater than zero.")
        if value > MAX_DAILY_QUANTITY:
            raise ValidationError(
                f"Quantity {value:g} L looks too large (limit {MAX_DAILY_QUANTITY:g} L).")
        return value
