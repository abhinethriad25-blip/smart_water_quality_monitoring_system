"""AquaSense facade: wires every module together.

The GUI (or a test) only needs this one object:

    core = AquaSense()
    core.quality.record_reading(7.1, 300, 1.0, 24)
    core.consumption.record("2026-12-01", 450)
"""

from typing import Optional

from .alerts import AlertService
from .analytics import Analytics
from .consumption import ConsumptionTracker
from .database import Database, create_database
from .quality import QualityMonitor
from .reports import CSVExporter, PDFReport


class AquaSense:
    def __init__(self, db: Optional[Database] = None):
        self.db = db or create_database()
        self.db.connect()
        self.alerts = AlertService(self.db)
        self.quality = QualityMonitor(self.db, self.alerts)
        self.consumption = ConsumptionTracker(self.db, self.alerts)
        self.analytics = Analytics(self.db)
        self.csv = CSVExporter(self.db)
        self.pdf = PDFReport(self.db, self.analytics)

    def close(self):
        self.db.close()
