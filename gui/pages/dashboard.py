"""Dashboard: banner, latest reading, today's usage, active alerts and a usage chart."""

from datetime import date, timedelta

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from aquasense.models import AquaSenseError
from aquasense.reports import ChartBuilder

from .. import theme
from .base import BasePage


class StatCard(ctk.CTkFrame):
    """A box with a heading, a big value and a detail line."""

    def __init__(self, parent, heading, icon):
        super().__init__(parent, corner_radius=16, fg_color=theme.CARD_BG,
                         border_width=1, border_color=theme.CARD_BORDER)
        ctk.CTkLabel(self, text=f"{icon}  {heading}", text_color=theme.MUTED,
                     font=theme.font(13)).pack(anchor="w", padx=18, pady=(16, 0))
        self.value = ctk.CTkLabel(self, text="-", font=theme.font(30, True), text_color=theme.TITLE)
        self.value.pack(anchor="w", padx=18)
        self.detail = ctk.CTkLabel(self, text="", text_color=theme.MUTED, wraplength=270,
                                   justify="left", font=theme.font(12))
        self.detail.pack(anchor="w", padx=18, pady=(0, 16))

    def set(self, value, detail="", color=None):
        self.value.configure(text=value, text_color=color or theme.TITLE)
        self.detail.configure(text=detail)


class DashboardPage(BasePage):
    title = "Dashboard"
    show_title = False

    def build(self):
        self._build_banner()

        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(fill="x", padx=22, pady=(14, 0))
        cards.columnconfigure((0, 1, 2), weight=1, uniform="card")
        self.quality_card = StatCard(cards, "Latest water quality", "💧")
        self.usage_card = StatCard(cards, "Today's consumption", "🚰")
        self.alert_card = StatCard(cards, "Active alerts", "🔔")
        for col, card in enumerate((self.quality_card, self.usage_card, self.alert_card)):
            card.grid(row=0, column=col, padx=6, sticky="nsew")

        self.chart_box = ctk.CTkFrame(self, corner_radius=16, fg_color=theme.CARD_BG,
                                      border_width=1, border_color=theme.CARD_BORDER)
        self.chart_box.pack(fill="both", expand=True, padx=28, pady=16)
        self._chart_canvas = None

    def _build_banner(self):
        """Top banner. Uses gui/assets/banner.png if it exists, otherwise plain blue."""
        image = theme.load_image("banner.png", (1100, 150), cover=True)
        banner = ctk.CTkLabel(
            self, text="  Welcome to AquaSense\n  Smart water quality & consumption monitoring",
            image=image, compound="center", anchor="w", justify="left",
            fg_color=theme.ACCENT_DARK, text_color="white", corner_radius=16,
            font=theme.font(24, True), height=150)
        banner.pack(fill="x", padx=28, pady=(24, 0))

    def refresh(self):
        try:
            self._refresh_cards()
            self._refresh_chart()
        except AquaSenseError as exc:
            self.quality_card.set("Error", str(exc), theme.BAD_COLOR)

    def _refresh_cards(self):
        reading = self.core.quality.latest()
        if reading is None:
            self.quality_card.set("No data", "Add a reading on the Water Quality page")
        else:
            problems = self.core.quality.checker.check(reading)
            self.quality_card.set(
                "All safe" if not problems else f"{len(problems)} issue(s)",
                f"pH {reading.ph:g}  |  TDS {reading.tds:g}  |  Turbidity {reading.turbidity:g}  |  "
                f"{reading.temperature:g} C\n{reading.date_time:%d %b %Y, %H:%M}",
                theme.OK_COLOR if not problems else theme.BAD_COLOR)

        today = self.core.consumption.today()
        average = self.core.consumption.average()
        if today is None:
            self.usage_card.set("Not logged", f"Daily average: {average:,.0f} L")
        else:
            self.usage_card.set(f"{today.quantity:,.0f} L", f"Daily average: {average:,.0f} L")

        active = self.core.alerts.active_count()
        self.alert_card.set(str(active), "Need attention" if active else "Everything is fine",
                            theme.BAD_COLOR if active else theme.OK_COLOR)

    def _refresh_chart(self):
        df = self.core.analytics.consumption_df(date.today() - timedelta(days=13), date.today())
        fig = ChartBuilder.consumption_chart(df, "Water consumption - last 14 days", size=(8, 3.2))
        if self._chart_canvas is not None:
            self._chart_canvas.get_tk_widget().destroy()
        self._chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_box)
        self._chart_canvas.draw()
        self._chart_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
