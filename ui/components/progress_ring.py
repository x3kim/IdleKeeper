"""Anti-aliased, glowing Gradient-Fortschrittsring auf Basis von Pillow & CTkCanvas.

Kann sowohl eigenständig (z.B. im Warndialog) als auch als transparente
Ring-Grafik über dem Hero-Artwork eingesetzt werden.
"""

from __future__ import annotations

import math
from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk

from ui import theme


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    return tuple(int(cleaned[i : i + 2], 16) for i in (0, 2, 4))


def _lerp_color(
    c1: tuple[int, int, int], c2: tuple[int, int, int], t: float
) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _sample_gradient(stops: tuple[str, ...], t: float) -> tuple[int, int, int]:
    if len(stops) == 1:
        return _hex_to_rgb(stops[0])
    t = max(0.0, min(1.0, t))
    scaled = t * (len(stops) - 1)
    idx = min(int(scaled), len(stops) - 2)
    frac = scaled - idx
    return _lerp_color(_hex_to_rgb(stops[idx]), _hex_to_rgb(stops[idx + 1]), frac)


@lru_cache(maxsize=16)
def _build_ring_assets(
    px_size: int,
    thickness: int,
    gradient_stops: tuple[str, ...],
    track_hex: str,
    track_alpha: int,
    glow: bool,
) -> tuple[Image.Image, Image.Image, Image.Image]:
    """Erstellt gecachte 2x-Supersampling-Vorlagen (Track, Gradient-Ring, Glow-Ring)."""
    scale = 2
    s = px_size * scale
    t_px = max(2, thickness * scale)
    margin = (14 if glow else 4) * scale
    cx = cy = s / 2.0
    r_out = max(10.0, s / 2.0 - margin)
    r_in = max(4.0, r_out - t_px)

    # 1. Annulus-Maske (2x supersampled)
    annulus = Image.new("L", (s, s), 0)
    d_ann = ImageDraw.Draw(annulus)
    d_ann.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=255)
    d_ann.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), fill=0)

    # 2. Track-Ring
    track_rgb = _hex_to_rgb(track_hex)
    track = Image.new("RGBA", (s, s), (*track_rgb, track_alpha))
    track.putalpha(
        annulus.point(lambda a: (a * track_alpha) // 255)
    )

    # 3. Diagonaler / Winkelförmiger Farbverlauf für den Ring
    grad_small = Image.new("RGB", (64, 64))
    px_map = grad_small.load()
    for y in range(64):
        for x in range(64):
            # Sanfter Verlauf von oben-links (lila) über pink nach unten-rechts
            u = (x + y) / 126.0
            px_map[x, y] = _sample_gradient(gradient_stops, u)
    grad_full = grad_small.resize((s, s), Image.Resampling.BILINEAR).convert("RGBA")
    grad_full.putalpha(annulus)

    # 4. Weicher Neon-Glow aus dem Gradient-Ring
    if glow:
        glow_img = grad_full.filter(ImageFilter.GaussianBlur(radius=6 * scale))
    else:
        glow_img = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    return track, grad_full, glow_img


def render_ring_image(
    px_size: int,
    thickness: int,
    progress: float,
    gradient_stops: tuple[str, ...],
    track_hex: str,
    track_alpha: int = 255,
    glow: bool = True,
) -> Image.Image:
    """Rendert einen vollständigen transparenten Fortschrittsring als PIL RGBA-Bild."""
    progress = max(0.0, min(1.0, progress))
    track, grad_full, glow_img = _build_ring_assets(
        px_size, thickness, gradient_stops, track_hex, track_alpha, glow
    )
    s = px_size * 2
    scale = 2
    margin = (14 if glow else 4) * scale
    cx = cy = s / 2.0
    r_out = max(10.0, s / 2.0 - margin)
    r_in = max(4.0, r_out - max(2, thickness * scale))
    r_mid = (r_out + r_in) / 2.0
    cap_r = (r_out - r_in) / 2.0

    canvas_hi = track.copy()

    if progress > 0.002:
        if progress >= 0.998:
            sector_mask = Image.new("L", (s, s), 255)
        else:
            sector_mask = Image.new("L", (s, s), 0)
            d_mask = ImageDraw.Draw(sector_mask)
            start_deg = -90.0
            end_deg = start_deg + 360.0 * progress
            box_big = (cx - r_out - 4, cy - r_out - 4, cx + r_out + 4, cy + r_out + 4)
            d_mask.pieslice(box_big, start=start_deg, end=end_deg, fill=255)

            # Abgerundete Endkappen am Start (-90°) und aktuellen Fortschrittswinkel
            for deg in (start_deg, end_deg):
                rad = math.radians(deg)
                kx = cx + r_mid * math.cos(rad)
                ky = cy + r_mid * math.sin(rad)
                d_mask.ellipse(
                    (kx - cap_r, ky - cap_r, kx + cap_r, ky + cap_r), fill=255
                )

        if glow:
            # Glow auf Sektor beschränken (leicht weicher durch Sektor-Maske)
            glow_alpha = ImageChops.darker(glow_img.getchannel("A"), sector_mask)
            glow_clipped = glow_img.copy()
            glow_clipped.putalpha(glow_alpha)
            canvas_hi = Image.alpha_composite(canvas_hi, glow_clipped)

        arc_alpha = ImageChops.darker(grad_full.getchannel("A"), sector_mask)
        arc_clipped = grad_full.copy()
        arc_clipped.putalpha(arc_alpha)
        canvas_hi = Image.alpha_composite(canvas_hi, arc_clipped)

    return canvas_hi.resize((px_size, px_size), Image.Resampling.LANCZOS)


class ProgressRing(ctk.CTkFrame):
    """Eigenständiger Fortschrittsring (z.B. für den Warndialog)."""

    def __init__(
        self,
        master,
        size: int = theme.RING_SIZE,
        thickness: int = theme.RING_THICKNESS,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.logical_size = size
        self.logical_thickness = thickness
        self._progress = 0.0
        self._critical = False
        self._photo: ImageTk.PhotoImage | None = None

        scale = self._get_widget_scaling()
        self._px_size = max(60, int(round(size * scale)))
        self._px_thickness = max(4, int(round(thickness * scale)))

        self.canvas = ctk.CTkCanvas(
            self,
            width=self._px_size,
            height=self._px_size,
            highlightthickness=0,
            borderwidth=0,
        )
        self.canvas.pack()

        center = self._px_size / 2
        self._ring_img_id = self.canvas.create_image(center, center, anchor="center")
        self._time_id = self.canvas.create_text(
            center,
            center - int(10 * scale),
            text="--:--",
            font=theme.FONT_RING_TIME,
        )
        self._sub_id = self.canvas.create_text(
            center,
            center + int(22 * scale),
            text="",
            font=theme.FONT_RING_SUB,
        )

        self._apply_colors()

    # --- Öffentliche API ---

    def set_progress(self, value: float, color=None):
        """value: 0.0 bis 1.0. color darf theme.DANGER / theme.ACCENT sein."""
        self._progress = max(0.0, min(1.0, value))
        if color is not None:
            self._critical = color == theme.DANGER
        self._redraw_ring()

    def set_text(self, time_text: str, sub_text: str = ""):
        self.canvas.itemconfig(self._time_id, text=time_text)
        self.canvas.itemconfig(self._sub_id, text=sub_text)

    def reset(self):
        self.set_progress(0.0, theme.ACCENT)

    # --- Zeichnen ---

    def _redraw_ring(self):
        stops = theme.RING_CRITICAL_GRADIENT if self._critical else theme.RING_GRADIENT
        track_hex = self._apply_appearance_mode(theme.RING_TRACK)
        img = render_ring_image(
            self._px_size,
            self._px_thickness,
            self._progress,
            stops,
            track_hex,
            track_alpha=255,
            glow=True,
        )
        self._photo = ImageTk.PhotoImage(img)
        self.canvas.itemconfig(self._ring_img_id, image=self._photo)

    def _resolve_parent_bg(self):
        widget = self.master
        while widget is not None:
            try:
                color = widget.cget("fg_color")
            except (AttributeError, ValueError, TypeError):
                color = None
            if color is not None and color != "transparent":
                return color
            widget = getattr(widget, "master", None)
        return theme.WINDOW_BG

    def _apply_colors(self):
        self.canvas.configure(bg=self._apply_appearance_mode(self._resolve_parent_bg()))
        self.canvas.itemconfig(
            self._time_id, fill=self._apply_appearance_mode(theme.TEXT_STRONG)
        )
        self.canvas.itemconfig(
            self._sub_id, fill=self._apply_appearance_mode(theme.TEXT_MUTED)
        )
        self._redraw_ring()

    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        self._apply_colors()
