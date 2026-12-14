"""Tests fuer die IdleKeeper 2.0 Assets, Theme-Aufloesung und Ring-Rendering."""

import os

import pytest

from core.paths import resource_path
from ui import theme
from ui.components.progress_ring import render_ring_image


@pytest.mark.parametrize(
    "parts",
    [
        ("assets", "icon.ico"),
        ("assets", "app_icon.png"),
        ("assets", "IdleKeeper_Assets", "backgrounds", "hero_room_cat.png"),
        ("assets", "icons", "power.png"),
        ("assets", "icons", "restart.png"),
        ("assets", "icons", "sleep.png"),
        ("assets", "icons", "hibernate.png"),
        ("assets", "icons", "gear.png"),
        ("assets", "icons", "paw.png"),
        ("assets", "icons", "moon.png"),
        ("assets", "icons", "sparkles.png"),
    ],
)
def test_runtime_assets_exist(parts):
    assert os.path.exists(resource_path(*parts))


def test_resolve_color_picks_light_and_dark():
    assert theme.resolve_color(("#111111", "#222222"), "Light") == "#111111"
    assert theme.resolve_color(("#111111", "#222222"), "Dark") == "#222222"
    assert theme.resolve_color("#ABCDEF", "Dark") == "#ABCDEF"


@pytest.mark.parametrize("progress", [0.0, 0.25, 0.75, 1.0])
def test_render_ring_image_returns_rgba(progress):
    img = render_ring_image(
        px_size=120,
        thickness=8,
        progress=progress,
        gradient_stops=theme.RING_GRADIENT,
        track_hex="#2A2145",
        track_alpha=180,
        glow=True,
    )
    assert img.mode == "RGBA"
    assert img.size == (120, 120)
