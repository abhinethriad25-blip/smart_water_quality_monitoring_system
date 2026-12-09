
"""CSV exports and PDF report generation."""

import customtkinter as ctk
from tkinter import filedialog, messagebox
from datetime import date, timedelta

from aquasense.models import AquaSenseError

from .. import theme
from .base import BasePage
from .common import (
    panel, button, entry, status, parse_range, show_error
)


class ReportsPage(BasePage):
    title = "Reports and Export"

    def build(self):

        # Date selection panel
        dates = panel(
            self,
            "Select report date range"
        )

        dates.pack(
            fill="x",
            padx=28,
            pady=(4, 12)
        )

        # Separate inner frame for grid layout
        date_content = ctk.CTkFrame(
            dates,
            fg_color="transparent"
        )

        date_content.pack(
            fill="x",
            padx=8,
            pady=8
        )

        for col in range(3):
            date_content.grid_columnconfigure(
                col,
                weight=1
            )

        # Start date
        ctk.CTkLabel(
            date_content,
            text="Start date (YYYY-MM-DD)",
            text_color=theme.MUTED
        ).grid(
            row=0,
            column=0,
            padx=14,
            pady=(12, 4),
            sticky="w"
        )

        # End date
        ctk.CTkLabel(
            date_content,
            text="End date (YYYY-MM-DD)",
            text_color=theme.MUTED
        ).grid(
            row=0,
            column=1,
            padx=14,
            pady=(12, 4),
            sticky="w"
        )

        # Start date entry
        self.start = entry(
            date_content,
            "Start date",
            180
        )

        self.start.grid(
            row=1,
            column=0,
            padx=14,
            pady=(0, 14),
            sticky="w"
        )

        # End date entry
        self.end = entry(
            date_content,
            "End date",
            180
        )

        self.end.insert(
            0,
            date.today().isoformat()
        )

        self.end.grid(
            row=1,
            column=1,
            padx=14,
            pady=(0, 14),
            sticky="w"
        )

        # Last 30 days button
        button(
            date_content,
            "Use last 30 days",
            self.last30,
            color="#64748b",
            width=150
        ).grid(
            row=1,
            column=2,
            padx=14,
            pady=(0, 14)
        )

        # Combined PDF report panel
        pdf = panel(
            self,
            "Combined PDF report"
        )

        pdf.pack(
            fill="x",
            padx=28,
            pady=10
        )

        ctk.CTkLabel(
            pdf,
            text=(
                "Creates a PDF containing water-quality statistics, "
                "consumption summary, charts and alert history "
                "for the selected dates."
            ),
            text_color=theme.MUTED,
            wraplength=800
        ).pack(
            anchor="w",
            padx=16,
            pady=(12, 8)
        )

        button(
            pdf,
            "Generate PDF report",
            self.export_pdf,
            width=190
        ).pack(
            anchor="w",
            padx=16,
            pady=(0, 14)
        )

        # CSV export panel
        csv = panel(
            self,
            "Export individual CSV files"
        )

        csv.pack(
            fill="x",
            padx=28,
            pady=10
        )

        ctk.CTkLabel(
            csv,
            text=(
                "Choose which records to export. CSV files can be "
                "opened in Excel or imported into spreadsheet software."
            ),
            text_color=theme.MUTED,
            wraplength=800
        ).pack(
            anchor="w",
            padx=16,
            pady=(12, 8)
        )

        # CSV buttons
        row = ctk.CTkFrame(
            csv,
            fg_color="transparent"
        )

        row.pack(
            anchor="w",
            padx=16,
            pady=(0, 14)
        )

        button(
            row,
            "Water readings CSV",
            lambda: self.export_csv("readings"),
            width=170
        ).pack(
            side="left",
            padx=(0, 8)
        )

        button(
            row,
            "Consumption CSV",
            lambda: self.export_csv("consumption"),
            width=170
        ).pack(
            side="left",
            padx=8
        )

        button(
            row,
            "Alerts CSV",
            lambda: self.export_csv("alerts"),
            width=130
        ).pack(
            side="left",
            padx=8
        )

        # Status message
        self.message = status(
            self,
            "Exports are saved to the location you choose."
        )

        self.message.pack(
            anchor="w",
            padx=32,
            pady=10
        )

    # Set date range to the last 30 days
    def last30(self):

        self.start.delete(0, "end")

        self.start.insert(
            0,
            (date.today() - timedelta(days=29)).isoformat()
        )

        self.end.delete(0, "end")

        self.end.insert(
            0,
            date.today().isoformat()
        )

    # Get selected date range
    def _range(self):

        return parse_range(
            self.start,
            self.end
        )

    # Generate PDF report
    def export_pdf(self):

        try:
            start, end = self._range()

            if not start or not end:
                raise ValueError(
                    "Enter both a start date and an end date "
                    "for the PDF report."
                )

            path = filedialog.asksaveasfilename(
                title="Save AquaSense PDF report",
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")],
                initialfile="AquaSense_Report.pdf"
            )

            if not path:
                return

            result = self.core.pdf.generate(
                start,
                end,
                path
            )

            self.message.configure(
                text=f"PDF report created: {result}",
                text_color=theme.OK_COLOR
            )

            messagebox.showinfo(
                "Report generated",
                f"Your PDF report was saved to:\n{result}"
            )

        except (AquaSenseError, ValueError) as exc:
            show_error(exc)

    # Export selected records as CSV
    def export_csv(self, kind):

        try:
            start, end = self._range()

            if kind == "readings":

                title = "Water readings"
                fn = self.core.csv.export_readings
                default = "Water_Readings.csv"

            elif kind == "consumption":

                title = "Consumption records"
                fn = self.core.csv.export_consumption
                default = "Consumption_Records.csv"

            else:

                title = "Alert history"
                fn = self.core.csv.export_alerts
                default = "AquaSense_Alerts.csv"

            path = filedialog.asksaveasfilename(
                title=f"Export {title}",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile=default
            )

            if not path:
                return

            result = fn(
                path,
                start,
                end
            )

            self.message.configure(
                text=f"{title} exported successfully: {result}",
                text_color=theme.OK_COLOR
            )

            messagebox.showinfo(
                "Export complete",
                f"CSV file saved to:\n{result}"
            )

        except AquaSenseError as exc:
            show_error(exc)
