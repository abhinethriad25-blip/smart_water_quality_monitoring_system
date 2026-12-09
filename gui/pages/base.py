"""Base class for every page. Each page gets the shared `core` object."""

import customtkinter as ctk

from .. import theme


class BasePage(ctk.CTkFrame):
    title = "Page"
    show_title = True          # a page can switch this off to draw its own header

    def __init__(self, parent, core):
        super().__init__(parent, fg_color="transparent")
        self.core = core
        if self.show_title:
            ctk.CTkLabel(self, text=self.title, font=theme.font(28, True),
                         text_color=theme.TITLE).pack(anchor="w", padx=28, pady=(22, 8))
        self.build()

    def build(self):
        """Create the widgets (called once)."""

    def refresh(self):
        """Reload data from the database (called every time the page is shown)."""
