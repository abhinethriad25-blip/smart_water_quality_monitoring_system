"""Central configuration: database settings, quality thresholds, alert rules.

Database settings can be overridden with environment variables, so each team
member can use their own MySQL password without editing the code:

    AQUASENSE_DB=mysql|sqlite
    AQUASENSE_DB_HOST, AQUASENSE_DB_PORT, AQUASENSE_DB_USER,
    AQUASENSE_DB_PASSWORD, AQUASENSE_DB_NAME
"""

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"

# ---------------------------------------------------------------- database
DB_BACKEND = os.getenv("AQUASENSE_DB", "mysql").lower()  # "mysql" or "sqlite"

MYSQL_CONFIG = {
    "host": os.getenv("AQUASENSE_DB_HOST", "localhost"),
    "port": int(os.getenv("AQUASENSE_DB_PORT", "3306")),
    "user": os.getenv("AQUASENSE_DB_USER", "root"),
    "password": os.getenv("AQUASENSE_DB_PASSWORD", ""),
    "database": os.getenv("AQUASENSE_DB_NAME", "aquasense"),
}

SQLITE_PATH = os.getenv("AQUASENSE_SQLITE_PATH", str(BASE_DIR / "aquasense.db"))


# -------------------------------------------------------------- thresholds
@dataclass(frozen=True)
class Threshold:
    """Safe range for one parameter plus the physically possible range.

    minimum/maximum  -> readings outside this range raise a quality alert.
    hard_min/hard_max -> readings outside this range are rejected as typos.
    """
    label: str
    unit: str
    minimum: float
    maximum: float
    hard_min: float
    hard_max: float

    def contains(self, value: float) -> bool:
        return self.minimum <= value <= self.maximum

    def describe(self) -> str:
        return f"{self.minimum:g} to {self.maximum:g} {self.unit}".strip()


# Values follow common drinking-water guidelines (WHO / BIS style limits).
# Change them here and the whole application follows.
THRESHOLDS = {
    "ph":          Threshold("pH",          "",     6.5, 8.5,  0.0, 14.0),
    "tds":         Threshold("TDS",         "mg/L", 0.0, 500.0, 0.0, 10000.0),
    "turbidity":   Threshold("Turbidity",   "NTU",  0.0, 5.0,  0.0, 1000.0),
    "temperature": Threshold("Temperature", "C",    5.0, 35.0, 0.0, 100.0),
}

# ------------------------------------------------------ consumption alerts
SPIKE_PERCENT = 30        # alert if usage is this % above the recent average
SPIKE_WINDOW_DAYS = 7     # how many previous days form the "recent average"
SPIKE_MIN_HISTORY = 3     # need at least this many previous days to judge
MAX_DAILY_QUANTITY = 100000.0   # litres; larger values are rejected as typos

# ------------------------------------------------------------ alert values
ALERT_QUALITY = "QUALITY"
ALERT_CONSUMPTION = "CONSUMPTION"
STATUS_ACTIVE = "ACTIVE"
STATUS_ACKNOWLEDGED = "ACKNOWLEDGED"
