"""Colours, fonts and picture loading. Change the look of the whole app HERE.

Every colour is (light mode, dark mode).
"""

from pathlib import Path

import customtkinter as ctk
from PIL import Image

ASSETS = Path(__file__).parent / "assets"

# ---- blues ----------------------------------------------------------------
NAVY = "#0b2545"                      # sidebar
ACCENT = "#1e90ff"                    # buttons, highlights
ACCENT_DARK = "#1570c8"
PAGE_BG = ("#eef6ff", "#0d1b2a")      # main background
CARD_BG = ("#ffffff", "#13314f")      # cards and panels
CARD_BORDER = ("#cfe3fa", "#1d4a75")
TITLE = ("#0b2545", "#e8f3ff")
MUTED = ("#5b7a99", "#8fb2d6")
OK_COLOR = "#1fa971"
BAD_COLOR = "#e5484d"


def font(size=14, bold=False):
    return ctk.CTkFont(size=size, weight="bold" if bold else "normal")


def load_image(filename, size, cover=False):
    """Load gui/assets/<filename> as a CTkImage, or None if the file is missing.

    cover=True crops the picture to fill `size` exactly (like a banner);
    cover=False just shrinks it to fit inside `size`.
    """
    path = ASSETS / filename
    if not path.exists():
        return None
    try:
        img = Image.open(path).convert("RGBA")
    except Exception:
        return None
    w, h = size
    if cover:
        scale = max(w / img.width, h / img.height)
        img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1))
        left, top = (img.width - w) // 2, (img.height - h) // 2
        img = img.crop((left, top, left + w, top + h))
    else:
        img.thumbnail((w, h))
        size = img.size
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)
