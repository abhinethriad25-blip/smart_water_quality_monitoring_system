"""Data models (one per database table) and the project's exceptions."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


# -------------------------------------------------------------- exceptions
class AquaSenseError(Exception):
    """Base class for all AquaSense errors (the GUI catches this one)."""


class ValidationError(AquaSenseError):
    """User input is missing, malformed or outside the possible range."""


class DatabaseError(AquaSenseError):
    """A database connection or query problem."""


class ExportError(AquaSenseError):
    """A CSV or PDF file could not be written."""


# ------------------------------------------------------------------ models
@dataclass
class WaterReading:
    """Row of the Water_Readings table."""
    ph: float
    tds: float
    turbidity: float
    temperature: float
    date_time: datetime
    reading_id: Optional[int] = None


@dataclass
class ConsumptionRecord:
    """Row of the Consumption_Records table (quantity is in litres)."""
    date: date
    quantity: float
    record_id: Optional[int] = None


@dataclass
class Alert:
    """Row of the Alerts table."""
    date_time: datetime
    alert_type: str
    description: str
    status: str = "ACTIVE"
    alert_id: Optional[int] = None
