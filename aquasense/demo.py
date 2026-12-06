"""Simulated readings (the project uses no physical sensors)."""

import random
from datetime import date, datetime, timedelta
from typing import Dict


def random_reading_values(anomaly_chance: float = 0.15) -> Dict[str, str]:
    """One simulated reading as strings (ready to fill into the form)."""
    values = {
        "ph": random.gauss(7.2, 0.25),
        "tds": random.gauss(300, 60),
        "turbidity": abs(random.gauss(1.0, 0.6)),
        "temperature": random.gauss(24, 3),
    }
    if random.random() < anomaly_chance:
        key = random.choice(list(values))
        bad = {"ph": random.choice([5.4, 9.3]), "tds": random.uniform(650, 900),
               "turbidity": random.uniform(6, 12), "temperature": random.choice([2.0, 38.0])}
        values[key] = bad[key]
    values["tds"] = max(values["tds"], 20)
    values["temperature"] = max(values["temperature"], 1)
    return {k: f"{v:.2f}" for k, v in values.items()}


class DemoDataGenerator:
    """Fills the database with realistic history through the normal
    services, so alerts are generated exactly as in real use."""

    def __init__(self, core):
        self._core = core

    def generate(self, days: int = 30) -> Dict[str, int]:
        today = date.today()
        readings = usage = 0
        for offset in range(days - 1, -1, -1):
            day = today - timedelta(days=offset)
            for hour in (7, 19):
                when = datetime.combine(day, datetime.min.time()).replace(hour=hour)
                if when > datetime.now():
                    continue
                self._core.quality.record_reading(**random_reading_values(), when=when)
                readings += 1
            if self._core.db.get_consumption_on(day) is None:
                base = random.gauss(450, 40)
                if random.random() < 0.08:
                    base *= random.uniform(1.4, 1.8)   # occasional leak / party day
                self._core.consumption.record(day, round(max(base, 50), 1))
                usage += 1
        return {"readings": readings, "consumption_days": usage}
