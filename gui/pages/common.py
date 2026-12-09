"""Reusable widgets and helpers shared by AquaSense pages."""
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from .. import theme


def panel(parent, title=None):
    box = ctk.CTkFrame(parent, fg_color=theme.CARD_BG, border_width=1,
                       border_color=theme.CARD_BORDER, corner_radius=14)
    if title:
        ctk.CTkLabel(box, text=title, font=theme.font(16, True),
                     text_color=theme.TITLE).pack(anchor="w", padx=16, pady=(14, 8))
    return box


def button(parent, text, command, color=None, width=130):
    return ctk.CTkButton(parent, text=text, command=command, width=width,
                         height=36, corner_radius=9, fg_color=color or theme.ACCENT,
                         hover_color=theme.ACCENT_DARK, font=theme.font(13, True))


def entry(parent, placeholder="", width=150):
    return ctk.CTkEntry(parent, placeholder_text=placeholder, width=width, height=36)


def status(parent, text=""):
    label = ctk.CTkLabel(parent, text=text, text_color=theme.MUTED,
                         font=theme.font(12), wraplength=800, justify="left")
    return label


def table(parent, headers, widths=None, height=250):
    """Simple horizontally aligned table made from CTk widgets."""
    outer = ctk.CTkFrame(parent, fg_color="transparent")
    outer.pack(fill="both", expand=True, padx=12, pady=(4, 12))
    head = ctk.CTkFrame(outer, fg_color=theme.NAVY, corner_radius=8)
    head.pack(fill="x", pady=(0, 4))
    widths = widths or [1] * len(headers)
    for i, (h, w) in enumerate(zip(headers, widths)):
        head.grid_columnconfigure(i, weight=w, uniform="table")
        ctk.CTkLabel(head, text=h, text_color="white", font=theme.font(12, True),
                     anchor="w").grid(row=0, column=i, sticky="ew", padx=8, pady=9)
    body = ctk.CTkScrollableFrame(outer, height=height, fg_color="transparent")
    body.pack(fill="both", expand=True)
    for i, w in enumerate(widths):
        body.grid_columnconfigure(i, weight=w, uniform="table")
    return body, widths


def add_row(body, values, widths, row_index, action=None):
    bg = theme.CARD_BG if row_index % 2 == 0 else ("#f2f7fc", "#102a43")
    row = ctk.CTkFrame(body, fg_color=bg, corner_radius=6)
    row.pack(fill="x", pady=2)
    for i, w in enumerate(widths):
        row.grid_columnconfigure(i, weight=w, uniform="table")
    for i, value in enumerate(values):
        ctk.CTkLabel(row, text=str(value), text_color=theme.TITLE,
                     font=theme.font(11), anchor="w", justify="left",
                     wraplength=250).grid(row=0, column=i, sticky="ew", padx=8, pady=8)
    if action:
        action(row)
    return row


def parse_range(start_widget, end_widget):
    from datetime import datetime
    from aquasense.models import ValidationError
    def parse(w, name):
        raw = w.get().strip()
        if not raw:
            return None
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            raise ValidationError(f"{name} must use YYYY-MM-DD format.")
    start, end = parse(start_widget, "Start date"), parse(end_widget, "End date")
    if start and end and start > end:
        raise ValidationError("Start date must be on or before end date.")
    return start, end


def show_error(exc, title="AquaSense"):
    messagebox.showerror(title, str(exc))


def confirm_delete(message):
    return messagebox.askyesno("Confirm deletion", message)
