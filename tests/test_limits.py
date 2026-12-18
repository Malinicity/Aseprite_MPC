"""Pure-Python tests for the per-call work limits (DoS guard), with no Aseprite.

The caps are enforced before any path resolution or Aseprite launch, so the
tool-level cases raise without a real Aseprite (the check fires first).

Two groups:

* **collection limits**: how many items one call may carry;
* **scalar limits**: the loop bounds and repetition counts that buy the same work
  from a single integer (a region's width, an outline's thickness, curve steps, a
  palette size reached through an index).

Where a cap is checked *at* its ceiling the Lua runner is stubbed out (the `lua`
fixture), so the at-the-cap call genuinely succeeds instead of merely failing for a
different reason.
"""

import pytest

from aseprite_mcp.core import limits, oplib
from aseprite_mcp.core.errors import AsepriteMCPError, ValidationFailed
from aseprite_mcp.tools import brushes, drawing, effects, palette, tilemap


@pytest.fixture
def lua(monkeypatch):
    """Capture Lua bodies/args instead of launching Aseprite.

    Every tool below routes through `run_lua`; `brushes`/`effects` go via
    `drawing._draw`, which reads `drawing.run_lua`.
    """
    calls = []

    def fake_run_lua(body, args=None, timeout=None):
        calls.append({"body": body, "args": args or {}})
        return {"ok": True, "size": 0}

    for mod in (brushes, drawing, effects, palette):
        monkeypatch.setattr(mod, "run_lua", fake_run_lua)
    return calls


# --------------------------------------------------------- check_list_length
def test_at_limit_is_allowed():
    limits.check_list_length("x", [0] * 10, 10)  # exactly the max: no raise


def test_over_limit_message_has_all_parts():
    with pytest.raises(ValidationFailed) as excinfo:
        limits.check_list_length(
            "operations", [0] * 731, 500, remedy="Split the edit into multiple batches."
        )
    msg = str(excinfo.value)
    assert "operations" in msg  # field
    assert "731" in msg         # received count
    assert "500" in msg         # maximum
    assert "Split the edit into multiple batches." in msg  # remedy


def test_default_remedy_present():
    with pytest.raises(ValidationFailed, match="smaller calls"):
        limits.check_list_length("colors", [0] * 2, 1)


# ------------------------------------------------------- wired call sites
def test_set_palette_color_cap():
    colors = ["#000000"] * (limits.MAX_COLOR_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"colors has \d+ items; maximum is 256"):
        palette.set_palette("w/x.aseprite", colors)


def test_draw_pixels_cap():
    pixels = [{"x": 0, "y": 0}] * (limits.MAX_PIXEL_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"pixels has \d+ items; maximum is 65536"):
        drawing.draw_pixels("w/x.aseprite", pixels, color="#ffffff")


def test_draw_polyline_cap():
    points = [{"x": 0, "y": 0}] * (limits.MAX_PIXEL_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"points has \d+ items; maximum is 65536"):
        drawing.draw_polyline("w/x.aseprite", points, color="#ffffff")


def test_set_tiles_cap():
    tiles = [{"column": 0, "row": 0, "index": 0}] * (limits.MAX_TILE_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"tiles has \d+ items; maximum is 65536"):
        tilemap.set_tiles("w/x.aseprite", "tiles", tiles)


def test_paint_tile_pixels_cap():
    pixels = [{"x": 0, "y": 0}] * (limits.MAX_PIXEL_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"pixels has \d+ items; maximum is 65536"):
        tilemap.paint_tile_pixels("w/x.aseprite", "tiles", 1, pixels, color="#ffffff")


def test_oplib_batch_cap_reexposed():
    ops = [{"op": "add_layer", "args": {"name": "x"}}] * (limits.MAX_BATCH_OPERATIONS + 1)
    with pytest.raises(ValidationFailed, match="Split the edit into multiple batches"):
        oplib.validate_operations(ops)


# ============================================================ check_count
def test_check_count_at_the_cap_is_allowed():
    assert limits.check_count("thickness", 64, 64) == 64


def test_check_count_message_has_all_parts():
    with pytest.raises(ValidationFailed) as excinfo:
        limits.check_count("thickness", 4096, 64, remedy="Outline in several calls.")
    msg = str(excinfo.value)
    assert "thickness" in msg          # field
    assert "4096" in msg               # received value
    assert "64" in msg                 # cap
    assert "Outline in several calls." in msg


def test_check_count_enforces_a_minimum():
    with pytest.raises(ValidationFailed, match="is 0; minimum is 1"):
        limits.check_count("count", 0, 10, minimum=1)


def test_check_count_rejects_non_numbers():
    with pytest.raises(ValidationFailed, match="whole number"):
        limits.check_count("steps", "lots", 10)


# ==================================== palette: one cap, whichever tool (#57)
# MAX_COLOR_LIST_LENGTH used to bind only `set_palette`, the one tool taking a list.
# `resize_palette(size)` and `set_palette_color(index)` reach the same palette through
# a single integer and had no bound at all.
def test_resize_palette_at_the_palette_cap(lua):
    palette.resize_palette("w/x.aseprite", limits.MAX_COLOR_LIST_LENGTH)
    assert lua[0]["args"]["size"] == 256


def test_resize_palette_past_the_palette_cap(lua):
    with pytest.raises(ValidationFailed, match=r"size is 257; maximum is 256"):
        palette.resize_palette("w/x.aseprite", 257)
    assert not lua, "must be rejected before Aseprite is launched"


def test_resize_palette_realistic_size_still_works(lua):
    palette.resize_palette("w/x.aseprite", 16)
    assert lua[0]["args"]["size"] == 16


def test_set_palette_color_at_the_last_index(lua):
    palette.set_palette_color("w/x.aseprite", 255, "#ff0000")
    assert lua[0]["args"]["index"] == 255


def test_set_palette_color_past_the_last_index(lua):
    """index 256 grows the palette to 257 entries, past the documented ceiling."""
    with pytest.raises(ValidationFailed, match=r"index is 256; maximum is 255"):
        palette.set_palette_color("w/x.aseprite", 256, "#ff0000")
    assert not lua


def test_set_palette_color_rejects_a_negative_index(lua):
    with pytest.raises(ValidationFailed, match="minimum is 0"):
        palette.set_palette_color("w/x.aseprite", -1, "#ff0000")


def test_set_palette_is_unchanged_at_its_cap(lua):
    """The tool that was already capped keeps behaving exactly as before."""
    palette.set_palette("w/x.aseprite", ["#000000"] * limits.MAX_COLOR_LIST_LENGTH)
    assert len(lua[0]["args"]["colors"]) == 256


def test_generate_ramp_steps_cap():
    """Ramp steps are materialized in Python, so this one is spent before any launch."""
    with pytest.raises(ValidationFailed, match=r"steps is 100000; maximum is 256"):
        palette.generate_ramp("#3878c8", steps=100_000)


def test_generate_ramp_realistic_steps_still_work():
    assert len(palette.generate_ramp("#3878c8", steps=8)["colors"]) == 8


def test_extract_palette_max_colors_capped_when_it_becomes_a_palette(lua):
    with pytest.raises(ValidationFailed, match=r"max_colors is 100000; maximum is 256"):
        palette.extract_palette("w/x.aseprite", max_colors=100_000)


def test_extract_palette_may_still_count_colours_without_applying_them(lua):
    """Reporting that an image has 100k colours is a useful answer, not a palette."""
    palette.extract_palette("w/x.aseprite", max_colors=100_000, set_as_palette=False)
    assert lua[0]["args"]["max_colors"] == 100_000


# ================================ scalars that multiply into work (#58)
def test_draw_brush_row_count_cap(lua):
    brush = ["1"] * (limits.MAX_BRUSH_CELLS + 1)
    with pytest.raises(ValidationFailed, match=r"brush has \d+ items; maximum is 65536"):
        brushes.draw_brush("w/x.aseprite", brush, [{"x": 0, "y": 0}], "#ff0000")
    assert not lua


def test_draw_brush_point_count_cap(lua):
    points = [{"x": 0, "y": 0}] * (limits.MAX_PIXEL_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"points has \d+ items; maximum is 65536"):
        brushes.draw_brush("w/x.aseprite", ["1"], points, "#ff0000")
    assert not lua


def test_draw_brush_plots_at_the_product_cap(lua):
    """65,536 filled cells x 256 points is exactly the plot budget."""
    brush = ["1" * 256] * 256
    points = [{"x": 0, "y": 0}] * 256
    brushes.draw_brush("w/x.aseprite", brush, points, "#ff0000")
    assert (len(lua[0]["args"]["offsets"]) * len(lua[0]["args"]["points"])
            == limits.MAX_BRUSH_PLOTS)


def test_draw_brush_plots_past_the_product_cap(lua):
    """Neither list is over its own cap; the *product* is the work, and it is 16.8M."""
    brush = ["1" * 256] * 256
    points = [{"x": 0, "y": 0}] * 257
    with pytest.raises(ValidationFailed,
                       match=r"brush cells x points is 16842752; maximum is 16777216"):
        brushes.draw_brush("w/x.aseprite", brush, points, "#ff0000")
    assert not lua


def test_draw_brush_realistic_stamp_still_works(lua):
    brushes.draw_brush("w/x.aseprite", ["010", "111", "010"],
                       [{"x": i, "y": i} for i in range(64)], "#ff0000")
    assert len(lua[0]["args"]["offsets"]) == 5 and len(lua[0]["args"]["points"]) == 64


def test_draw_symmetric_pixels_at_the_pixel_cap(lua):
    pixels = [{"x": 0, "y": 0}] * limits.MAX_PIXEL_LIST_LENGTH
    brushes.draw_symmetric_pixels("w/x.aseprite", pixels, "#ff0000", mode="both")
    assert len(lua[0]["args"]["points"]) == limits.MAX_PIXEL_LIST_LENGTH


def test_draw_symmetric_pixels_past_the_pixel_cap(lua):
    """Same list as draw_pixels, times up to 4 plots each, and it was uncapped."""
    pixels = [{"x": 0, "y": 0}] * (limits.MAX_PIXEL_LIST_LENGTH + 1)
    with pytest.raises(ValidationFailed, match=r"pixels has \d+ items; maximum is 65536"):
        brushes.draw_symmetric_pixels("w/x.aseprite", pixels, "#ff0000", mode="both")
    assert not lua


def test_add_outline_at_the_thickness_cap(lua):
    effects.add_outline("w/x.aseprite", "#000000", thickness=limits.MAX_OUTLINE_THICKNESS)
    assert lua[0]["args"]["thickness"] == 64


def test_add_outline_past_the_thickness_cap(lua):
    """Each unit of thickness is a full-canvas scan times 8 neighbours."""
    with pytest.raises(ValidationFailed, match=r"thickness is 65; maximum is 64"):
        effects.add_outline("w/x.aseprite", "#000000", thickness=65)
    assert not lua


def test_add_outline_realistic_thickness_still_works(lua):
    effects.add_outline("w/x.aseprite", "#000000", thickness=2)
    assert lua[0]["args"]["thickness"] == 2


def test_draw_curve_at_the_step_cap(lua):
    drawing.draw_curve("w/x.aseprite", 0, 0, 8, 8, 15, 15, "#ff0000",
                       steps=limits.MAX_CURVE_STEPS)
    assert lua[0]["args"]["steps"] == limits.MAX_CURVE_STEPS


def test_draw_curve_past_the_step_cap(lua):
    with pytest.raises(ValidationFailed, match=r"steps is 4097; maximum is 4096"):
        drawing.draw_curve("w/x.aseprite", 0, 0, 8, 8, 15, 15, "#ff0000", steps=4097)
    assert not lua


def test_draw_curve_realistic_steps_still_work(lua):
    drawing.draw_curve("w/x.aseprite", 0, 15, 8, 0, 15, 15, "#ff0000", steps=24)
    assert lua[0]["args"]["steps"] == 24


# --- region width/height: a canvas-shaped quantity, so bounded like a canvas ---
# The fill loops run `for yy = ry, ry + rh - 1` with only an inner on-canvas skip, so
# an oversized region iterates in full on a 16x16 sprite: width=1e9 is 1e9 iterations.
_REGIONS = [
    pytest.param(
        lambda w, h: effects.fill_gradient(
            "w/x.aseprite", ["#000000", "#ffffff"], width=w, height=h),
        id="fill_gradient"),
    pytest.param(
        lambda w, h: effects.fill_checkerboard(
            "w/x.aseprite", "#000000", "#ffffff", width=w, height=h),
        id="fill_checkerboard"),
    pytest.param(
        lambda w, h: brushes.stamp_pattern("w/x.aseprite", "w/t.png", width=w, height=h),
        id="stamp_pattern"),
]


@pytest.mark.parametrize("call", _REGIONS)
def test_region_at_the_canvas_cap(lua, call):
    call(4096, 4096)
    assert lua[0]["args"]["width"] == 4096


@pytest.mark.parametrize("call", _REGIONS)
def test_region_area_past_the_canvas_cap(lua, call):
    """Both axes are legal on their own; the area is one row over."""
    with pytest.raises(ValidationFailed, match=r"pixels; maximum is 16777216"):
        call(4096, 4097)
    assert not lua


@pytest.mark.parametrize("call", _REGIONS)
def test_region_single_axis_past_the_dimension_cap(lua, call):
    """One axis given, the other left to the canvas: the given axis is still bounded."""
    with pytest.raises(ValidationFailed, match=r"width is 1000000000; maximum is 16384"):
        call(10**9, None)
    assert not lua


@pytest.mark.parametrize("call", _REGIONS)
def test_region_single_axis_at_the_dimension_cap(lua, call):
    call(limits.MAX_CANVAS_DIMENSION, None)
    assert lua[0]["args"]["width"] == limits.MAX_CANVAS_DIMENSION


@pytest.mark.parametrize("call", _REGIONS)
def test_region_whole_canvas_default_still_works(lua, call):
    call(None, None)
    assert lua[0]["args"]["width"] is None


@pytest.mark.parametrize("call", _REGIONS)
def test_region_realistic_size_still_works(lua, call):
    call(32, 32)
    assert (lua[0]["args"]["width"], lua[0]["args"]["height"]) == (32, 32)


def test_region_height_only_is_bounded_too(lua):
    with pytest.raises(ValidationFailed, match=r"height is 1000000000; maximum is 16384"):
        effects.fill_checkerboard("w/x.aseprite", "#000", "#fff", height=10**9)


# ================= argument rejection is typed, not bare ValueError (#60) ===
# `ValueError` is not an `AsepriteMCPError`, so `except AsepriteError` missed these.
# One case per converted site in the five modules this workstream owns.
_REJECTIONS = [
    pytest.param(lambda: brushes.draw_brush("w/x.aseprite", [], [], "#fff"), id="brush-empty"),
    pytest.param(lambda: brushes.draw_brush("w/x.aseprite", ["..."], [{"x": 0, "y": 0}],
                                            "#fff"), id="brush-no-cells"),
    pytest.param(lambda: brushes.mirror_layer("w/x.aseprite", "body", direction="sideways"),
                 id="mirror-direction"),
    pytest.param(lambda: brushes.mirror_layer("w/x.aseprite", "body", source_side="middle"),
                 id="mirror-source-side"),
    pytest.param(lambda: brushes.draw_symmetric_pixels("w/x.aseprite", [{"x": 0, "y": 0}],
                                                       "#fff", mode="radial"),
                 id="symmetric-mode"),
    pytest.param(lambda: brushes.draw_symmetric_pixels("w/x.aseprite", [], "#fff"),
                 id="symmetric-empty"),
    pytest.param(lambda: drawing.draw_pixels("w/x.aseprite", []), id="pixels-empty"),
    pytest.param(lambda: drawing.draw_pixels("w/x.aseprite", [{"x": 0, "y": 0}]),
                 id="pixels-no-colour"),
    pytest.param(lambda: drawing.draw_polyline("w/x.aseprite", [{"x": 0, "y": 0}], "#fff"),
                 id="polyline-too-few"),
    pytest.param(lambda: effects.fill_gradient("w/x.aseprite", ["#000", "#fff"],
                                               gradient_type="spiral"), id="gradient-type"),
    pytest.param(lambda: effects.fill_gradient("w/x.aseprite", ["#000"]), id="gradient-stops"),
    pytest.param(lambda: effects.fill_gradient("w/x.aseprite", ["#000", "#fff", "#f00"],
                                               dither=True), id="gradient-dither"),
    pytest.param(lambda: effects.add_outline("w/x.aseprite", "#000", connectivity=6),
                 id="outline-connectivity"),
    pytest.param(lambda: effects.add_outline("w/x.aseprite", "#000", where="around"),
                 id="outline-where"),
    pytest.param(lambda: palette.set_palette("w/x.aseprite", []), id="palette-empty"),
    pytest.param(lambda: palette.sort_palette("w/x.aseprite", by="vibes"), id="palette-sort-by"),
    pytest.param(lambda: palette.generate_ramp("#fff", apply="prepend"), id="ramp-apply"),
    pytest.param(lambda: palette.generate_ramp("#fff", apply="append"), id="ramp-no-filename"),
]


@pytest.mark.parametrize("call", _REJECTIONS)
def test_argument_rejection_is_typed(call):
    """A rejected argument must land inside the hierarchy, whichever tool it reached."""
    with pytest.raises(AsepriteMCPError) as excinfo:
        call()
    assert not isinstance(excinfo.value, ValueError), "a bare ValueError escaped"


@pytest.mark.parametrize(("kwargs", "said"), [
    ({}, "one way"),
    ({"pixels": [{"x": 0, "y": 0}], "rows": ["a"], "legend": {"a": "red"}}, "one way"),
    ({"rows": ["a"]}, "needs its `legend`"),
    ({"rows": ["ab", "a"], "legend": {"a": "red", "b": "blue"}}, r"rows\[1\]"),
    ({"rows": ["az"], "legend": {"a": "red"}}, "does not define"),
    ({"rows": ["a"], "legend": {"a": "red"}, "color": "blue"}, "`color` goes with `pixels`"),
    ({"pixels": [{"x": 0, "y": 0}], "legend": {"a": "red"}}, "`legend` goes with `rows`"),
])
def test_a_tile_map_is_refused_as_draw_pixel_map_refuses_it(kwargs, said):
    with pytest.raises(ValidationFailed, match=said):
        tilemap.paint_tile_pixels("e/none.aseprite", "ground", 1, **kwargs)
