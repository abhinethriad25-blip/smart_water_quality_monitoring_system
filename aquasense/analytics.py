"""Module 3 - data analysis with pandas."""

from datetime import date
from typing import Dict, Optional

import pandas as pd

from .config import THRESHOLDS
from .database import Database
from .models import ValidationError

READING_COLUMNS = ["date_time", "ph", "tds", "turbidity", "temperature"]
CONSUMPTION_COLUMNS = ["date", "quantity"]


class Analytics:
    def __init__(self, db: Database):
        self._db = db

    # ----------------------------------------------------------- data frames
    def readings_df(self, start: Optional[date] = None,
                    end: Optional[date] = None) -> pd.DataFrame:
        rows = [[getattr(r, c) for c in READING_COLUMNS]
                for r in self._db.get_readings(start, end)]
        df = pd.DataFrame(rows, columns=READING_COLUMNS)
        df["date_time"] = pd.to_datetime(df["date_time"])
        return df

    def consumption_df(self, start: Optional[date] = None,
                       end: Optional[date] = None) -> pd.DataFrame:
        rows = [[r.date, r.quantity] for r in self._db.get_consumption(start, end)]
        df = pd.DataFrame(rows, columns=CONSUMPTION_COLUMNS)
        df["date"] = pd.to_datetime(df["date"])
        return df

    # --------------------------------------------------------------- quality
    def quality_stats(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Average / minimum / maximum of each parameter plus how many
        readings fell outside the safe range."""
        df = self.readings_df() if df is None else df
        columns = ["Parameter", "Average", "Minimum", "Maximum", "Readings", "Out of limits"]
        if df.empty:
            return pd.DataFrame(columns=columns)
        rows = []
        for key, t in THRESHOLDS.items():
            s = df[key]
            outside = int(((s < t.minimum) | (s > t.maximum)).sum())
            name = f"{t.label} ({t.unit})" if t.unit else t.label
            rows.append([name, round(s.mean(), 2), round(s.min(), 2),
                         round(s.max(), 2), len(s), outside])
        return pd.DataFrame(rows, columns=columns)

    # ----------------------------------------------------------- consumption
    def consumption_summary(self, df: Optional[pd.DataFrame] = None) -> Dict:
        df = self.consumption_df() if df is None else df
        if df.empty:
            return {"days": 0, "total": 0.0, "average": 0.0,
                    "highest": None, "lowest": None}
        hi = df.loc[df["quantity"].idxmax()]
        lo = df.loc[df["quantity"].idxmin()]
        return {"days": len(df), "total": float(df["quantity"].sum()),
                "average": float(df["quantity"].mean()),
                "highest": (hi["date"].date(), float(hi["quantity"])),
                "lowest": (lo["date"].date(), float(lo["quantity"]))}

    def period_stats(self, df: Optional[pd.DataFrame] = None,
                     freq: str = "W") -> pd.DataFrame:
        """Weekly ('W') or monthly ('M') total, daily average and days logged."""
        df = self.consumption_df() if df is None else df
        columns = ["Period", "Total (L)", "Daily average (L)", "Days logged"]
        if df.empty:
            return pd.DataFrame(columns=columns)
        periods = df["date"].dt.to_period(freq)
        grouped = df.groupby(periods)["quantity"].agg(["sum", "mean", "count"])
        out = pd.DataFrame({
            "Period": [self._period_label(p, freq) for p in grouped.index],
            "Total (L)": grouped["sum"].round(1).values,
            "Daily average (L)": grouped["mean"].round(1).values,
            "Days logged": grouped["count"].astype(int).values,
        })
        return out

    @staticmethod
    def _period_label(period, freq: str) -> str:
        if freq == "W":
            return f"{period.start_time:%d %b} - {period.end_time:%d %b %Y}"
        return f"{period.start_time:%B %Y}"

    def compare_days(self, first: date, second: date) -> Dict[str, float]:
        """Compare the consumption of two specific days."""
        a = self._db.get_consumption_on(first)
        b = self._db.get_consumption_on(second)
        for day, rec in ((first, a), (second, b)):
            if rec is None:
                raise ValidationError(f"No consumption saved for {day}.")
        diff = b.quantity - a.quantity
        percent = diff / a.quantity * 100 if a.quantity else None
        return {"first": a.quantity, "second": b.quantity,
                "difference": diff, "percent": percent}
