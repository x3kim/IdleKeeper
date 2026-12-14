"""Hero-Banner mit Cozy-Night-Artwork und integriertem Live-Countdown-Ring."""

from __future__ import annotations

import os

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

from core.paths import resource_path
from ui import theme
from ui.components.progress_ring import render_ring_image

# Pixel-Koordinaten des runden Fensters in hero_room_cat.png (877x410)
SRC_W, SRC_H = 877.0, 410.0
WIN_CX, WIN_CY, WIN_R = 427.5, 177.0, 161.0


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    return tuple(int(cleaned[i : i + 2], 16) for i in (0, 2, 4))


class HeroTimerCard(ctk.CTkFrame):
    """Zeigt das Cozy-Room-Artwork mit abgerundeten Ecken und Live-Ring im Fenster."""

    def __init__(
        self,
        master,
        width: int = 590,
        height: int = 256,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.logical_w = width
        self.logical_h = height
        self._progress = 0.0
        self._critical = False
        self._last_render_key = None

        self._bg_photo: ImageTk.PhotoImage | None = None
        self._ring_photo: ImageTk.PhotoImage | None = None

        scale = self._get_widget_scaling()
        self._scale = scale
        self._px_w = max(200, int(round(width * scale)))
        self._px_h = max(100, int(round(height * scale)))

        # Berechne exakte Cover-Skalierung (centering y=0.42 damit Katze & Fenster perfekt sitzen)
        fit_scale = max(self._px_w / SRC_W, self._px_h / SRC_H)
        scaled_w = SRC_W * fit_scale
        scaled_h = SRC_H * fit_scale
        self._crop_x = (scaled_w - self._px_w) * 0.5
        self._crop_y = (scaled_h - self._px_h) * 0.42
        self._fit_scale = fit_scale

        self._cx = WIN_CX * fit_scale - self._crop_x
        self._cy = WIN_CY * fit_scale - self._crop_y
        self._r_win = WIN_R * fit_scale

        # Ring-Durchmesser inkl. Glow-Margin (14px * scale pro Seite)
        self._ring_px = int(round((self._r_win + 10 * scale) * 2))
        self._ring_thickness = max(5, int(round(8 * scale)))

        self.canvas = ctk.CTkCanvas(
            self,
            width=self._px_w,
            height=self._px_h,
            highlightthickness=0,
            borderwidth=0,
        )
        self.canvas.pack()

        self._bg_id = self.canvas.create_image(0, 0, anchor="nw")
        self._ring_id = self.canvas.create_image(
            self._cx, self._cy, anchor="center"
        )

        # Dezenter Schatten hinter der Uhrzeit für maximale Lesbarkeit vor dem Mond
        shadow_offset = max(1, int(round(2 * scale)))
        time_y = self._cy - int(round(10 * scale))
        sub_y = self._cy + int(round(20 * scale))

        self._time_shadow_id = self.canvas.create_text(
            self._cx,
            time_y + shadow_offset,
            text="--:--",
            font=theme.FONT_RING_TIME,
            fill="#0A0718",
        )
        self._time_id = self.canvas.create_text(
            self._cx,
            time_y,
            text="--:--",
            font=theme.FONT_RING_TIME,
            fill="#F5EEFF",
        )
        self._sub_shadow_id = self.canvas.create_text(
            self._cx,
            sub_y + 1,
            text="",
            font=theme.FONT_RING_SUB,
            fill="#0A0718",
        )
        self._sub_id = self.canvas.create_text(
            self._cx,
            sub_y,
            text="",
            font=theme.FONT_RING_SUB,
            fill="#D8C9F0",
        )

        self._apply_colors()

    # --- Öffentliche API ---

    def set_progress(self, value: float, color=None):
        """Setzt den Ring-Fortschritt (0.0 .. 1.0)."""
        self._progress = max(0.0, min(1.0, value))
        if color is not None:
            self._critical = color == theme.DANGER
        self._redraw_ring()

    def set_text(self, time_text: str, sub_text: str = ""):
        self.canvas.itemconfig(self._time_shadow_id, text=time_text)
        self.canvas.itemconfig(self._time_id, text=time_text)
        self.canvas.itemconfig(self._sub_shadow_id, text=sub_text)
        self.canvas.itemconfig(self._sub_id, text=sub_text)

    def reset(self):
        self.set_progress(0.0, theme.ACCENT)

    # --- Rendering ---

    def _build_hero_background(self, border_hex: str, window_bg_hex: str) -> Image.Image:
        """Lädt hero_room_cat.png, clippt runde Ecken und legt ein dezentes Glas-Backdrop ins Fenster."""
        hero_path = resource_path(
            "assets", "IdleKeeper_Assets", "backgrounds", "hero_room_cat.png"
        )
        if os.path.exists(hero_path):
            raw = Image.open(hero_path).convert("RGBA")
            scaled_size = (
                int(round(SRC_W * self._fit_scale)),
                int(round(SRC_H * self._fit_scale)),
            )
            resized = raw.resize(scaled_size, Image.Resampling.LANCZOS)
            cx0 = int(round(self._crop_x))
            cy0 = int(round(self._crop_y))
            art = resized.crop((cx0, cy0, cx0 + self._px_w, cy0 + self._px_h))
        else:
            art = Image.new("RGBA", (self._px_w, self._px_h), (27, 22, 48, 255))

        # Dezenter abgedunkelter Kreisschleier im Fenster für hohen Text-Kontrast
        veil = Image.new("RGBA", (self._px_w, self._px_h), (0, 0, 0, 0))
        d_veil = ImageDraw.Draw(veil)
        vr = self._r_win * 0.86
        d_veil.ellipse(
            (self._cx - vr, self._cy - vr, self._cx + vr, self._cy + vr),
            fill=(14, 10, 30, 118),
        )
        veil = veil.filter(ImageFilter.GaussianBlur(radius=max(6, int(14 * self._scale))))
        art = Image.alpha_composite(art, veil)

        # Anti-aliased abgerundete Ecken (2x Supersampling)
        s2 = 2
        radius_2x = int(round(theme.HERO_RADIUS * self._scale * s2))
        mask_hi = Image.new("L", (self._px_w * s2, self._px_h * s2), 0)
        ImageDraw.Draw(mask_hi).rounded_rectangle(
            (0, 0, self._px_w * s2 - 1, self._px_h * s2 - 1),
            radius=radius_2x,
            fill=255,
        )
        mask = mask_hi.resize((self._px_w, self._px_h), Image.Resampling.LANCZOS)

        # Hintergrundfarbe der Elternfläche unter die abgerundeten Ecken legen
        bg_rgb = _hex_to_rgb(window_bg_hex)
        composed = Image.new("RGBA", (self._px_w, self._px_h), (*bg_rgb, 255))
        composed.paste(art, (0, 0), mask)

        # Feiner 1px Rahmen rund um die Hero-Karte
        border_rgb = _hex_to_rgb(border_hex)
        border_hi = Image.new("RGBA", (self._px_w * s2, self._px_h * s2), (0, 0, 0, 0))
        ImageDraw.Draw(border_hi).rounded_rectangle(
            (1, 1, self._px_w * s2 - 2, self._px_h * s2 - 2),
            radius=radius_2x,
            outline=(*border_rgb, 210),
            width=s2,
        )
        border_img = border_hi.resize((self._px_w, self._px_h), Image.Resampling.LANCZOS)
        return Image.alpha_composite(composed, border_img)

    def _redraw_ring(self):
        # Rundung auf 1/360 vermeidet unnötige Neuberechnung bei identischem Winkel
        key = (round(self._progress, 3), self._critical, ctk.get_appearance_mode())
        if key == self._last_render_key:
            return
        self._last_render_key = key

        stops = theme.RING_CRITICAL_GRADIENT if self._critical else theme.RING_GRADIENT
        img = render_ring_image(
            self._ring_px,
            self._ring_thickness,
            self._progress,
            stops,
            "#2A2145",
            track_alpha=150,
            glow=True,
        )
        self._ring_photo = ImageTk.PhotoImage(img)
        self.canvas.itemconfig(self._ring_id, image=self._ring_photo)

    def _apply_colors(self):
        window_bg = self._apply_appearance_mode(theme.WINDOW_BG)
        border_hex = self._apply_appearance_mode(theme.HERO_BORDER)
        self.canvas.configure(bg=window_bg)

        bg_img = self._build_hero_background(border_hex, window_bg)
        self._bg_photo = ImageTk.PhotoImage(bg_img)
        self.canvas.itemconfig(self._bg_id, image=self._bg_photo)

        self._last_render_key = None
        self._redraw_ring()

    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        self._apply_colors()
