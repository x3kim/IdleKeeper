"""Zentrale Farb-, Schrift- und Maß-Definitionen für IdleKeeper (Cozy Night Theme).

Alle UI-Farben sind als (Light, Dark)-Tupel definiert, damit CustomTkinter
beim Umschalten zwischen Dark- und Light-Mode automatisch die passenden Werte
wählt. Canvas- und Pillow-Komponenten lösen das Tupel über
`_apply_appearance_mode` bzw. `resolve_color` passend zum Modus auf.
"""

from __future__ import annotations

# --- Fenster & Flächen ---
WINDOW_BG = ("#F3EFFB", "#100D20")
CARD_BG = ("#FFFFFF", "#1B1630")
CARD_BORDER = ("#DDD4F3", "#2E254D")
SURFACE_SUBTLE = ("#ECE6FA", "#151128")
SURFACE_HOVER = ("#E2D8F7", "#261F42")
PILL_BG = ("#EDE8FA", "#231B3D")
HERO_BORDER = ("#C4B5FD", "#3C2D68")

# --- Akzente (Cozy Night Purple & Pink) ---
ACCENT = ("#7C3AED", "#A855F7")
ACCENT_HOVER = ("#6D28D9", "#9333EA")
ACCENT_SOFT = ("#EDE9FE", "#2C1D4F")
ACCENT_PINK = ("#DB2777", "#EC70C9")
ACCENT_GLOW = ("#8B5CF6", "#9B5CFF")

# --- Statusfarben ---
SUCCESS = ("#059669", "#34D399")
WARNING = ("#D97706", "#FBBF24")
DANGER = ("#E11D48", "#F43F5E")
DANGER_HOVER = ("#BE123C", "#E11D48")

# --- Fortschrittsring ---
RING_TRACK = ("#DDD4F3", "#2A2145")
RING_GRADIENT = ("#9B5CFF", "#E879F9", "#F7A6D8")
RING_CRITICAL_GRADIENT = ("#F97316", "#F43F5E", "#FB7185")

# --- Text ---
TEXT_STRONG = ("#1E1538", "#F5EEFF")
TEXT_MUTED = ("#5C4F7D", "#B9A9D2")
TEXT_ON_ACCENT = ("#FFFFFF", "#FFFFFF")

# --- Schriften ---
FONT_FAMILY = "Segoe UI"
FONT_MONO = "Consolas"

FONT_TITLE = (FONT_FAMILY, 21, "bold")
FONT_BADGE = (FONT_FAMILY, 10, "bold")
FONT_SUB = (FONT_FAMILY, 12)
FONT_CARD_LABEL = (FONT_FAMILY, 12, "bold")
FONT_BODY = (FONT_FAMILY, 12)
FONT_BODY_BOLD = (FONT_FAMILY, 12, "bold")
FONT_ACTION_BTN = (FONT_FAMILY, 11, "bold")
FONT_BUTTON = (FONT_FAMILY, 15, "bold")
FONT_RING_TIME = (FONT_MONO, 30, "bold")
FONT_RING_SUB = (FONT_FAMILY, 12)

# --- Radien & Maße ---
CORNER_RADIUS = 14
HERO_RADIUS = 16
PILL_RADIUS = 10
RING_SIZE = 190
RING_THICKNESS = 11


def resolve_color(color_spec: str | tuple[str, str], mode: str) -> str:
    """Löst ein (Light, Dark)-Farbtupel anhand des Modusnamen auf."""
    if isinstance(color_spec, (tuple, list)):
        return color_spec[1] if mode.lower() == "dark" else color_spec[0]
    return color_spec
