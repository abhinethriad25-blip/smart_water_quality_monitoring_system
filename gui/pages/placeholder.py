"""Temporary page for sections we have not built yet."""

import customtkinter as ctk

from .. import theme
from .base import BasePage


class PlaceholderPage(BasePage):
    def __init__(self, parent, core, title):
        self.title = title
        super().__init__(parent, core)

    def build(self):
        box = ctk.CTkFrame(self, fg_color=theme.CARD_BG, border_width=1,
                           border_color=theme.CARD_BORDER, corner_radius=16)
        box.pack(anchor="w", padx=28, pady=10)
        ctk.CTkLabel(box, text="🚧  Under construction", font=theme.font(20, True),
                     text_color=theme.TITLE).pack(anchor="w", padx=28, pady=(24, 4))
        ctk.CTkLabel(box, text=f"The {self.title} page is built in one of the next steps.",
                     text_color=theme.MUTED).pack(anchor="w", padx=28, pady=(0, 24))
