
"""Daily consumption logging, summary and history."""

import customtkinter as ctk
from datetime import date

from aquasense.models import AquaSenseError

from .. import theme
from .base import BasePage
from .common import (
    panel, button, entry, status, table, add_row,
    show_error, confirm_delete, parse_range
)


class ConsumptionPage(BasePage):
    title = "Water Consumption"

    def build(self):

        # Consumption input panel
        form = panel(
            self,
            "Record daily water consumption"
        )

        form.pack(
            fill="x",
            padx=28,
            pady=(4, 12)
        )

        # Separate inner frame for grid layout
        content = ctk.CTkFrame(
            form,
            fg_color="transparent"
        )

        content.pack(
            fill="x",
            padx=8,
            pady=8
        )

        for col in range(3):
            content.grid_columnconfigure(
                col,
                weight=1
            )

        # Date label
        ctk.CTkLabel(
            content,
            text="Date (YYYY-MM-DD)",
            text_color=theme.MUTED
        ).grid(
            row=0,
            column=0,
            padx=14,
            pady=(12, 4),
            sticky="w"
        )

        # Quantity label
        ctk.CTkLabel(
            content,
            text="Quantity (litres)",
            text_color=theme.MUTED
        ).grid(
            row=0,
            column=1,
            padx=14,
            pady=(12, 4),
            sticky="w"
        )

        # Date entry
        self.day = entry(
            content,
            "YYYY-MM-DD",
            180
        )

        self.day.insert(
            0,
            date.today().isoformat()
        )

        self.day.grid(
            row=1,
            column=0,
            padx=14,
            pady=(0, 14),
            sticky="w"
        )

        # Quantity entry
        self.quantity = entry(
            content,
            "e.g. 450",
            180
        )

        self.quantity.grid(
            row=1,
            column=1,
            padx=14,
            pady=(0, 14),
            sticky="w"
        )

        # Save button
        button(
            content,
            "Save consumption",
            self.save
        ).grid(
            row=1,
            column=2,
            padx=14,
            pady=(0, 14)
        )

        # Status message
        self.message = status(
            self,
            "One consumption record is allowed per day. "
            "An alert is generated if usage is more than 30% "
            "above the recent average (when enough history exists)."
        )

        self.message.pack(
            anchor="w",
            padx=32,
            pady=(0, 8)
        )

        # Statistics cards
        cards = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        cards.pack(
            fill="x",
            padx=28,
            pady=(0, 12)
        )

        for col, label in enumerate((
            "Total logged",
            "Daily average",
            "Highest day",
            "Days recorded"
        )):

            cards.grid_columnconfigure(
                col,
                weight=1
            )

            box = panel(cards, label)

            box.grid(
                row=0,
                column=col,
                padx=5,
                sticky="ew"
            )

            val = ctk.CTkLabel(
                box,
                text="—",
                font=theme.font(20, True),
                text_color=theme.TITLE
            )

            val.pack(
                anchor="w",
                padx=14,
                pady=(0, 12)
            )

            setattr(
                self,
                f"stat{col}",
                val
            )

        # Consumption history
        history = panel(
            self,
            "Consumption history"
        )

        history.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=(0, 18)
        )

        # Date filter bar
        bar = ctk.CTkFrame(
            history,
            fg_color="transparent"
        )

        bar.pack(
            fill="x",
            padx=12
        )

        ctk.CTkLabel(
            bar,
            text="From"
        ).pack(side="left")

        self.start = entry(
            bar,
            "YYYY-MM-DD",
            120
        )

        self.start.pack(
            side="left",
            padx=6,
            pady=10
        )

        ctk.CTkLabel(
            bar,
            text="To"
        ).pack(side="left")

        self.end = entry(
            bar,
            "YYYY-MM-DD",
            120
        )

        self.end.pack(
            side="left",
            padx=6
        )

        button(
            bar,
            "Filter",
            self.refresh,
            width=90
        ).pack(
            side="left",
            padx=6
        )

        button(
            bar,
            "Clear",
            self.clear_filter,
            color="#64748b",
            width=80
        ).pack(side="left")

        # History table
        self.body, self.widths = table(
            history,
            [
                "ID",
                "Date",
                "Quantity (L)",
                "Action"
            ],
            [1, 2, 2, 1],
            220
        )

    # Save consumption record
    def save(self):

        try:
            record, alert = self.core.consumption.record(
                self.day.get(),
                self.quantity.get()
            )

            self.quantity.delete(0, "end")

            self.message.configure(
                text=(
                    f"{record.quantity:,.1f} L saved for {record.date}."
                    +
                    (
                        " An unusual-consumption alert was generated."
                        if alert else ""
                    )
                ),
                text_color=(
                    theme.BAD_COLOR if alert else theme.OK_COLOR
                )
            )

            self.refresh()

        except AquaSenseError as exc:
            show_error(exc)

    # Clear filters
    def clear_filter(self):

        self.start.delete(0, "end")
        self.end.delete(0, "end")

        self.refresh()

    # Refresh history and statistics
    def refresh(self):

        try:
            start, end = parse_range(
                self.start,
                self.end
            )

            records = self.core.consumption.history(
                start,
                end
            )

            summary = self.core.analytics.consumption_summary(
                self.core.analytics.consumption_df(start, end)
            )

            # Update statistics
            self.stat0.configure(
                text=f"{summary['total']:,.0f} L"
            )

            self.stat1.configure(
                text=f"{summary['average']:,.0f} L"
            )

            self.stat2.configure(
                text=(
                    f"{summary['highest'][1]:,.0f} L"
                    if summary['highest']
                    else "—"
                )
            )

            self.stat3.configure(
                text=str(summary['days'])
            )

            # Clear previous table rows
            for child in self.body.winfo_children():
                child.destroy()

            # Display records
            for i, r in enumerate(reversed(records)):

                add_row(
                    self.body,
                    [
                        r.record_id,
                        r.date.isoformat(),
                        f"{r.quantity:,.1f}"
                    ],
                    self.widths,
                    i,
                    lambda row, rid=r.record_id: button(
                        row,
                        "Delete",
                        lambda: self.delete(rid),
                        color="#c0392b",
                        width=65
                    ).grid(
                        row=0,
                        column=3,
                        padx=4,
                        pady=4
                    )
                )

            if not records:
                status(
                    self.body,
                    "No consumption records found for this date range."
                ).pack(pady=20)

        except AquaSenseError as exc:
            show_error(exc)

    # Delete consumption record
    def delete(self, rid):

        if confirm_delete(
            f"Delete consumption record #{rid}?"
        ):

            try:
                self.core.consumption.delete(rid)
                self.refresh()

            except AquaSenseError as exc:
                show_error(exc)
