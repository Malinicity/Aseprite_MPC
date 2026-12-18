"""Malformed list entries and endless paths are refused before Aseprite starts."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from aseprite_mcp.core import vectorpix
from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.tools import brushes, drawing, effects, reference, selection, slices, text, tilemap


@pytest.mark.parametrize("call", [
    lambda: drawing.draw_pixels("a.aseprite", [{}], "#ffffff"),
    lambda: drawing.draw_pixels("a.aseprite", [{"x": "left", "y": 1}], "#ffffff"),
    lambda: drawing.draw_polyline("a.aseprite", [{"x": 1}, {"x": 2, "y": 2}], "#ffffff"),
    lambda: drawing.draw_polyline("a.aseprite", [{"x": 0, "y": 0}, {"x": 10**9, "y": 0}], "#ffffff"),
    lambda: drawing.draw_curve("a.aseprite", 0, 0, 4, 4, 10**9, 0, "#ffffff"),
    lambda: brushes.draw_brush("a.aseprite", ["1"], [{"x": 1}], "#ffffff"),
    lambda: brushes.draw_symmetric_pixels("a.aseprite", [{"y": 1}], "#ffffff"),
    lambda: tilemap.paint_tile_pixels("a.aseprite", "map", 1, [{}], "#ffffff"),
    lambda: tilemap.create_tilemap_layer("a.aseprite", "map", rows=10**9),
    lambda: tilemap.set_tiles("a.aseprite", "map", [{"column": 0, "row": 0}]),
    lambda: selection.select_region("a.aseprite", "polygon", points=[{}, {}, {}]),
    lambda: slices.add_slice("a.aseprite", "s", 0, 0, 0, 4),
    lambda: slices.set_slice("a.aseprite", "s", x=0, y=0, width=4, height=0),
    lambda: text.draw_text("a.aseprite", "hi", 0, 0, "#ffffff", font_path="missing.ttf"),
    lambda: reference.import_reference_sequence("a.aseprite", ["a.png"], start_frame=10**9),
    lambda: effects.apply_color_curve("a.aseprite", [[0, 999]]),
])
def test_bad_entries_are_refused(call) -> None:
    with pytest.raises(ValidationFailed):
        call()


def test_a_flat_picture_says_the_background_was_removed() -> None:
    png = io.BytesIO()
    Image.new("RGB", (32, 32), (200, 40, 40)).save(png, "PNG")
    with pytest.raises(ValidationFailed, match="remove_background"):
        vectorpix.pixelize_png(png.getvalue(), 16, 16)
