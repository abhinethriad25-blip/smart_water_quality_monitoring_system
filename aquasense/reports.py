"""Module 6 - graphs, CSV export and PDF reports.

Charts are plain matplotlib Figure objects (no pyplot), so the same code
draws into the GUI, into a PNG, or into the PDF.
"""

import csv
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import Optional

import pandas as pd
from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

from .analytics import Analytics
from .config import THRESHOLDS
from .database import Database
from .models import ExportError

BLUE = "#1b6ca8"
RED = "#c0392b"
GREEN = "#2e8b57"


# ------------------------------------------------------------------ charts
class ChartBuilder:
    @staticmethod
    def _empty(fig: Figure, ax, message="No data to show yet"):
        ax.text(0.5, 0.5, message, ha="center", va="center",
                transform=ax.transAxes, color="#777777")
        ax.set_xticks([])
        ax.set_yticks([])
        return fig

    @classmethod
    def consumption_chart(cls, df: pd.DataFrame, title="Daily water consumption",
                          size=(7, 3.4)) -> Figure:
        fig = Figure(figsize=size, dpi=100)
        ax = fig.subplots()
        ax.set_title(title)
        if df.empty:
            return cls._empty(fig, ax)
        labels = df["date"].dt.strftime("%d %b")
        ax.bar(labels, df["quantity"], color=BLUE)
        average = df["quantity"].mean()
        ax.axhline(average, color=RED, linestyle="--", linewidth=1,
                   label=f"Average {average:.0f} L")
        ax.set_ylabel("Litres")
        step = max(1, len(labels) // 12)
        ax.set_xticks(range(0, len(labels), step))
        ax.set_xticklabels(labels.iloc[::step], rotation=45, ha="right", fontsize=8)
        ax.legend(fontsize=8)
        fig.tight_layout()
        return fig

    @classmethod
    def quality_chart(cls, df: pd.DataFrame, key: str, size=(7, 3.4)) -> Figure:
        t = THRESHOLDS[key]
        fig = Figure(figsize=size, dpi=100)
        ax = fig.subplots()
        ax.set_title(f"{t.label} over time")
        if df.empty:
            return cls._empty(fig, ax)
        cls._draw_quality(ax, df, key)
        fig.autofmt_xdate()
        fig.tight_layout()
        return fig

    @classmethod
    def quality_overview(cls, df: pd.DataFrame, size=(8, 6)) -> Figure:
        """2x2 grid with all four parameters (used in the PDF)."""
        fig = Figure(figsize=size, dpi=100)
        axes = fig.subplots(2, 2).flatten()
        for ax, key in zip(axes, THRESHOLDS):
            ax.set_title(THRESHOLDS[key].label, fontsize=10)
            if df.empty:
                cls._empty(fig, ax)
            else:
                cls._draw_quality(ax, df, key)
                ax.tick_params(axis="x", labelrotation=30, labelsize=7)
        fig.tight_layout()
        return fig

    @staticmethod
    def _draw_quality(ax, df, key):
        t = THRESHOLDS[key]
        ax.axhspan(t.minimum, t.maximum, color=GREEN, alpha=0.12, label="Safe range")
        ax.plot(df["date_time"], df[key], color=BLUE, marker="o", markersize=3,
                linewidth=1)
        outside = df[(df[key] < t.minimum) | (df[key] > t.maximum)]
        if not outside.empty:
            ax.scatter(outside["date_time"], outside[key], color=RED, zorder=3,
                       s=24, label="Outside range")
        ax.set_ylabel(t.unit or "pH", fontsize=8)
        ax.legend(fontsize=7)

    @classmethod
    def period_chart(cls, stats: pd.DataFrame, title="Consumption by period",
                     size=(7, 3.4)) -> Figure:
        fig = Figure(figsize=size, dpi=100)
        ax = fig.subplots()
        ax.set_title(title)
        if stats.empty:
            return cls._empty(fig, ax)
        ax.bar(stats["Period"], stats["Total (L)"], color=BLUE)
        ax.set_ylabel("Litres")
        ax.tick_params(axis="x", labelrotation=30, labelsize=8)
        fig.tight_layout()
        return fig


# --------------------------------------------------------------------- CSV
class CSVExporter:
    def __init__(self, db: Database):
        self._db = db

    def _write(self, path, header, rows) -> str:
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(header)
                writer.writerows(rows)
        except OSError as exc:
            raise ExportError(f"Could not write {path}: {exc}") from exc
        return str(path)

    def export_readings(self, path, start: Optional[date] = None,
                        end: Optional[date] = None) -> str:
        rows = [[r.reading_id, r.date_time, r.ph, r.tds, r.turbidity, r.temperature]
                for r in self._db.get_readings(start, end)]
        return self._write(path, ["reading_id", "date_time", "ph", "tds_mg_l",
                                  "turbidity_ntu", "temperature_c"], rows)

    def export_consumption(self, path, start: Optional[date] = None,
                           end: Optional[date] = None) -> str:
        rows = [[r.record_id, r.date, r.quantity]
                for r in self._db.get_consumption(start, end)]
        return self._write(path, ["record_id", "date", "quantity_litres"], rows)

    def export_alerts(self, path, start: Optional[date] = None,
                      end: Optional[date] = None) -> str:
        rows = [[a.alert_id, a.date_time, a.alert_type, a.description, a.status]
                for a in self._db.get_alerts(start, end)]
        return self._write(path, ["alert_id", "date_time", "alert_type",
                                  "description", "status"], rows)


# --------------------------------------------------------------------- PDF
class PDFReport:
    def __init__(self, db: Database, analytics: Analytics):
        self._db = db
        self._analytics = analytics
        styles = getSampleStyleSheet()
        self._title = styles["Title"]
        self._h2 = styles["Heading2"]
        self._body = styles["BodyText"]
        self._small = ParagraphStyle("small", parent=self._body, fontSize=8, leading=10)

    @staticmethod
    def _image(fig: Figure, width_cm: float) -> Image:
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=150)
        buffer.seek(0)
        w, h = fig.get_size_inches()
        return Image(buffer, width=width_cm * cm, height=width_cm * cm * h / w)

    @staticmethod
    def _table(data, col_widths=None) -> Table:
        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BLUE)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return table

    def generate(self, start: date, end: date, path,
                 title: str = "AquaSense Water Report") -> str:
        readings = self._analytics.readings_df(start, end)
        usage = self._analytics.consumption_df(start, end)
        alerts = self._db.get_alerts(start, end)

        story = [Paragraph(title, self._title),
                 Paragraph(f"Period: {start:%d %b %Y} to {end:%d %b %Y} &nbsp;|&nbsp; "
                           f"Generated: {datetime.now():%d %b %Y %H:%M}", self._body),
                 Spacer(1, 0.4 * cm)]

        # Quality
        story.append(Paragraph("1. Water quality", self._h2))
        stats = self._analytics.quality_stats(readings)
        if stats.empty:
            story.append(Paragraph("No water-quality readings in this period.", self._body))
        else:
            data = [list(stats.columns)] + stats.values.tolist()
            story += [self._table(data), Spacer(1, 0.3 * cm),
                      self._image(ChartBuilder.quality_overview(readings), 16)]

        # Consumption
        story.append(Paragraph("2. Water consumption", self._h2))
        summary = self._analytics.consumption_summary(usage)
        if summary["days"] == 0:
            story.append(Paragraph("No consumption records in this period.", self._body))
        else:
            hi, lo = summary["highest"], summary["lowest"]
            data = [["Days logged", "Total (L)", "Daily average (L)", "Highest day", "Lowest day"],
                    [summary["days"], f"{summary['total']:,.0f}", f"{summary['average']:,.0f}",
                     f"{hi[0]:%d %b}: {hi[1]:,.0f} L", f"{lo[0]:%d %b}: {lo[1]:,.0f} L"]]
            story += [self._table(data), Spacer(1, 0.3 * cm),
                      self._image(ChartBuilder.consumption_chart(usage), 16)]

        # Alerts
        story.append(Paragraph("3. Alerts", self._h2))
        if not alerts:
            story.append(Paragraph("No alerts in this period.", self._body))
        else:
            rows = [["Date and time", "Type", "Description", "Status"]]
            for a in alerts:
                rows.append([f"{a.date_time:%Y-%m-%d %H:%M}", a.alert_type,
                             Paragraph(a.description, self._small), a.status])
            story.append(self._table(rows, [3.2 * cm, 2.6 * cm, 8.2 * cm, 2.6 * cm]))

        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                              topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                              title=title).build(story)
        except OSError as exc:
            raise ExportError(f"Could not write {path}: {exc}") from exc
        return str(path)
