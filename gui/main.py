"""Run the app from the project folder with:   python -m gui.main"""

import customtkinter as ctk
from tkinter import messagebox

from aquasense.core import AquaSense
from aquasense.models import AquaSenseError

from .app import AquaSenseApp


def main():
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    try:
        core = AquaSense()
    except AquaSenseError as exc:
        messagebox.showerror("AquaSense", f"Could not start:\n\n{exc}")
        return
    AquaSenseApp(core).mainloop()


if __name__ == "__main__":
    main()
