
"""Water quality entry, safe-range checks, history and deletion."""

import customtkinter as ctk
from tkinter import messagebox

from aquasense.config import THRESHOLDS
from aquasense.models import AquaSenseError

from .. import theme
from .base import BasePage
from .common import (
    panel, button, entry, status, table, add_row,
    show_error, confirm_delete, parse_range
)


class QualityPage(BasePage):
    title = "Water Quality Monitoring"

    def build(self):

        # Water quality input panel
        form = panel(self, "Add a water-quality reading")
        form.pack(fill="x", padx=28, pady=(4, 12))

        # Separate inner frame for grid layout
        content = ctk.CTkFrame(form, fg_color="transparent")
        content.pack(fill="x", padx=8, pady=8)

        self.fields = {}

        labels = [
            ("ph", "pH"),
            ("tds", "TDS (mg/L)"),
            ("turbidity", "Turbidity (NTU)"),
            ("temperature", "Temperature (°C)")
        ]

        for col, (key, label) in enumerate(labels):

            content.grid_columnconfigure(col, weight=1)

            cell = ctk.CTkFrame(content, fg_color="transparent")
            cell.grid(
                row=0,
                column=col,
                padx=12,
                pady=10,
                sticky="ew"
            )

            ctk.CTkLabel(
                cell,
                text=label,
                text_color=theme.MUTED
            ).pack(anchor="w")

            self.fields[key] = entry(
                cell,
                f"Enter {label}",
                150
            )

            self.fields[key].pack(fill="x", pady=(4, 0))

        # Reading date and time
        ctk.CTkLabel(
            content,
            text="Reading date/time (optional; YYYY-MM-DD HH:MM)",
            text_color=theme.MUTED
        ).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            padx=12,
            pady=(8, 0)
        )

        self.when = entry(
            content,
            "Leave blank for current time",
            240
        )

        self.when.grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="w",
            padx=12,
            pady=(4, 12)
        )

        button(
            content,
            "Save reading",
            self.save
        ).grid(
            row=2,
            column=3,
            padx=12,
            pady=(4, 12),
            sticky="e"
        )

        # Status message
        self.message = status(
            self,
            "Safe ranges: pH 6.5–8.5 | TDS ≤500 mg/L | "
            "Turbidity ≤5 NTU | Temperature 5–35 °C"
        )

        self.message.pack(
            anchor="w",
            padx=32,
            pady=(0, 8)
        )

        # Reading history panel
        filters = panel(self, "Reading history")

        filters.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=(0, 18)
        )

        # Date filter bar
        bar = ctk.CTkFrame(
            filters,
            fg_color="transparent"
        )

        bar.pack(fill="x", padx=12)

        ctk.CTkLabel(bar, text="From").pack(side="left")

        self.start = entry(bar, "YYYY-MM-DD", 120)
        self.start.pack(side="left", padx=6, pady=10)

        ctk.CTkLabel(bar, text="To").pack(side="left")

        self.end = entry(bar, "YYYY-MM-DD", 120)
        self.end.pack(side="left", padx=6)

        button(
            bar,
            "Filter",
            self.refresh,
            width=90
        ).pack(side="left", padx=6)

        button(
            bar,
            "Clear",
            self.clear_filter,
            color="#64748b",
            width=80
        ).pack(side="left")

        # History table
        self.body, self.widths = table(
            filters,
            [
                "ID", "Date and time", "pH", "TDS",
                "Turbidity", "Temp °C", "Status", "Action"
            ],
            [1, 2, 1, 1, 1, 1, 1, 1],
            230
        )

    # Save a new reading
    def save(self):

        try:
            vals = {
                key: widget.get()
                for key, widget in self.fields.items()
            }

            when = self.when.get().strip() or None

            reading, alerts = self.core.quality.record_reading(
                **vals,
                when=when
            )

            for widget in self.fields.values():
                widget.delete(0, "end")

            self.when.delete(0, "end")

            self.message.configure(
                text=(
                    f"Reading #{reading.reading_id} saved successfully. "
                    f"{len(alerts)} alert(s) generated."
                ),
                text_color=(
                    theme.BAD_COLOR if alerts else theme.OK_COLOR
                )
            )

            self.refresh()

        except AquaSenseError as exc:
            show_error(exc)

    # Clear date filters
    def clear_filter(self):

        self.start.delete(0, "end")
        self.end.delete(0, "end")

        self.refresh()

    # Display reading history
    def refresh(self):

        try:
            start, end = parse_range(
                self.start,
                self.end
            )

            records = self.core.quality.history(
                start,
                end
            )

            for child in self.body.winfo_children():
                child.destroy()

            for i, r in enumerate(reversed(records)):

                problems = self.core.quality.checker.check(r)

                vals = [
                    r.reading_id,
                    r.date_time.strftime("%d %b %Y %H:%M"),
                    f"{r.ph:g}",
                    f"{r.tds:g}",
                    f"{r.turbidity:g}",
                    f"{r.temperature:g}",
                    "Outside limits" if problems else "Safe"
                ]

                add_row(
                    self.body,
                    vals,
                    self.widths,
                    i,
                    lambda row, rid=r.reading_id: button(
                        row,
                        "Delete",
                        lambda: self.delete(rid),
                        color="#c0392b",
                        width=65
                    ).grid(
                        row=0,
                        column=7,
                        padx=4,
                        pady=4
                    )
                )

            if not records:
                status(
                    self.body,
                    "No readings found for this date range."
                ).pack(pady=20)

        except AquaSenseError as exc:
            show_error(exc)

    # Delete a reading
    def delete(self, rid):

        if confirm_delete(
            f"Delete water-quality reading #{rid}?"
        ):

            try:
                self.core.quality.delete(rid)
                self.refresh()

            except AquaSenseError as exc:
                show_error(exc)
