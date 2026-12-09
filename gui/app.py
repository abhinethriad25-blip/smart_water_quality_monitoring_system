"""Main window: blue sidebar navigation + one page shown at a time."""

import customtkinter as ctk

from . import theme
from .pages.dashboard import DashboardPage
from .pages.quality import QualityPage
from .pages.consumption import ConsumptionPage
from .pages.analytics import AnalyticsPage
from .pages.alerts import AlertsPage
from .pages.reports import ReportsPage

NAV = (("Dashboard", "🏠"), ("Water Quality", "💧"), ("Consumption", "🚰"),
       ("Analytics", "📊"), ("Alerts", "🔔"), ("Reports", "📄"))


class AquaSenseApp(ctk.CTk):
    def __init__(self, core):
        super().__init__(fg_color=theme.PAGE_BG)
        self.core = core
        self.title("AquaSense - Water Quality and Consumption Monitor")
        self.geometry("1150x740")
        self.minsize(950, 650)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_sidebar()
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")

        # name -> page. Replace a PlaceholderPage with the real page as we build it.
        self.pages = {
            "Dashboard": DashboardPage(self.content, core),
            "Water Quality": QualityPage(self.content, core),
            "Consumption": ConsumptionPage(self.content, core),
            "Analytics": AnalyticsPage(self.content, core),
            "Alerts": AlertsPage(self.content, core),
            "Reports": ReportsPage(self.content, core),
        }
        self.show("Dashboard")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_sidebar(self):
        bar = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=theme.NAVY)
        bar.grid(row=0, column=0, sticky="ns")
        bar.grid_propagate(False)

        logo = theme.load_image("logo.png", (72, 72))     # gui/assets/logo.png (optional)
        if logo:
            ctk.CTkLabel(bar, text="", image=logo).pack(pady=(28, 4))
        else:
            ctk.CTkLabel(bar, text="💧", font=theme.font(40)).pack(pady=(28, 0))
        ctk.CTkLabel(bar, text="AquaSense", font=theme.font(26, True), text_color="white").pack()
        ctk.CTkLabel(bar, text="Water monitor", text_color="#7fb4ea").pack(pady=(0, 26))

        self.nav = {}
        for name, icon in NAV:
            btn = ctk.CTkButton(bar, text=f"  {icon}   {name}", anchor="w", height=44,
                                corner_radius=10, fg_color="transparent", text_color="white",
                                hover_color="#16407a", font=theme.font(15),
                                command=lambda n=name: self.show(n))
            btn.pack(fill="x", padx=14, pady=3)
            self.nav[name] = btn

        self.mode = ctk.CTkOptionMenu(bar, values=["System", "Light", "Dark"], fg_color=theme.ACCENT,
                                      button_color=theme.ACCENT_DARK, button_hover_color="#0f5aa8",
                                      command=ctk.set_appearance_mode)
        self.mode.pack(side="bottom", padx=14, pady=22)

    def show(self, name):
        for page in self.pages.values():
            page.pack_forget()
        for key, btn in self.nav.items():
            btn.configure(fg_color=theme.ACCENT if key == name else "transparent")
        page = self.pages[name]
        page.refresh()
        page.pack(fill="both", expand=True)

    def _on_close(self):
        self.core.close()
        self.destroy()
