"""Lädt Vektor-Icon-Masken und färbt sie dynamisch für Light/Dark-Themes ein."""

from __future__ import annotations

import os
from functools import lru_cache

import customtkinter as ctk
from PIL import Image

from core.paths import resource_path


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    return tuple(int(cleaned[i : i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=32)
def _load_alpha_mask(name: str) -> Image.Image | None:
    path = resource_path("assets", "icons", f"{name}.png")
    if not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    return img.getchannel("A")


def _tint_icon(name: str, hex_color: str, pixel_size: int) -> Image.Image:
    mask = _load_alpha_mask(name)
    if mask is None:
        return Image.new("RGBA", (pixel_size, pixel_size), (0, 0, 0, 0))
    rgb = _hex_to_rgb(hex_color)
    tinted = Image.new("RGBA", mask.size, (*rgb, 255))
    tinted.putalpha(mask)
    if tinted.size != (pixel_size, pixel_size):
        tinted = tinted.resize((pixel_size, pixel_size), Image.Resampling.LANCZOS)
    return tinted


@lru_cache(maxsize=128)
def get_ctk_icon(
    name: str,
    color_spec: str | tuple[str, str],
    size: int = 18,
) -> ctk.CTkImage:
    """Erzeugt ein gecachtes CTkImage aus einer Icon-Maske.

    Unterstützt einzelne Hex-Farben oder (Light, Dark)-Farbtupel und rendert
    mit doppelter Pixelauflösung für scharfe Darstellung unter Windows-DPI-Scaling.
    """
    if isinstance(color_spec, (tuple, list)):
        light_hex, dark_hex = color_spec[0], color_spec[1]
    else:
        light_hex = dark_hex = color_spec

    render_px = max(size * 2, 32)
    light_img = _tint_icon(name, light_hex, render_px)
    dark_img = _tint_icon(name, dark_hex, render_px)
    return ctk.CTkImage(light_image=light_img, dark_image=dark_img, size=(size, size))


@lru_cache(maxsize=8)
def get_app_logo(size: int = 34) -> ctk.CTkImage | None:
    """Lädt das gerundete IdleKeeper App-Icon als CTkImage."""
    path = resource_path("assets", "app_icon.png")
    if not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    render_px = max(size * 2, 64)
    resized = img.resize((render_px, render_px), Image.Resampling.LANCZOS)
    return ctk.CTkImage(light_image=resized, dark_image=resized, size=(size, size))
