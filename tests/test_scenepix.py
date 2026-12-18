"""Pure tests of the terrain, scene and UI core (no Aseprite needed)."""

from __future__ import annotations

import numpy as np
import pytest

from aseprite_mcp.core import scenepix as sp
from aseprite_mcp.core import vectorpix as vp
from aseprite_mcp.core.errors import ValidationFailed

GRASS, DIRT, INK = (80, 200, 120), (200, 110, 80), (30, 20, 50)


def terrain(**kw) -> sp.Terrain:
    tex = sp.scatter_texture(16, GRASS, [((60, 160, 100), "tuft", 5)], seed=1)
    return sp.Terrain(tex, **kw)


def test_blob47_has_47_distinct_tiles():
    assert len(sp.BLOB47) == 47
    assert sp.reduce_mask(255) == 255 and sp.reduce_mask(0) == 0
    # a diagonal with a missing edge neighbour is folded away
    assert sp.reduce_mask(sp.NE) == 0 and sp.reduce_mask(sp.N | sp.E | sp.NE) == 7


def test_neighbour_mask_counts_the_map_edge_as_more_terrain():
    cells = np.array([[True, False], [True, True]])
    mask = sp.neighbour_mask(cells, 0, 0)
    assert mask & sp.N and mask & sp.W and mask & sp.NW   # off the map: same terrain
    assert not mask & sp.E                               # a real, empty neighbour
    assert mask & sp.S and mask & sp.SE
    assert sp.neighbour_mask(np.zeros((3, 3), bool), 1, 1) == 0


def test_scatter_texture_is_seamless_and_deterministic():
    a = sp.scatter_texture(16, GRASS, [(DIRT, "pebble", 4)], seed=3)
    b = sp.scatter_texture(16, GRASS, [(DIRT, "pebble", 4)], seed=3)
    assert (a == b).all()
    assert (a != sp.scatter_texture(16, GRASS, [(DIRT, "pebble", 4)], seed=4)).any()
    assert len(np.unique(a.reshape(-1, 4), axis=0)) == 2
    with pytest.raises(ValidationFailed):
        sp.scatter_texture(16, GRASS, [(DIRT, "nope", 1)])


def test_full_mask_tile_is_pure_texture_and_isolated_tile_has_an_edge():
    t = terrain(rim=(INK, DIRT), inset=2, rounding=3)
    full = sp.blob_tile(255, 16, t)
    assert (full[..., 3] == 255).all()
    assert not any(tuple(p[:3]) == INK for p in full.reshape(-1, 4))
    alone = sp.blob_tile(0, 16, t)
    assert (alone[..., 3] == 0).any()                       # the empty border
    assert any(tuple(p[:3]) == INK for p in alone.reshape(-1, 4))  # the outline


def test_tiles_continue_across_a_seam():
    t = terrain(rim=(INK,), inset=2, rounding=3)
    left = sp.blob_tile(sp.E, 16, t, origin=(0, 0))
    right = sp.blob_tile(sp.W, 16, t, origin=(0, 16))
    # the shared edge columns are both open (full alpha) so the join has no gap
    assert (left[3:13, -1, 3] == 255).all() and (right[3:13, 0, 3] == 255).all()


def test_atlas_lists_every_tile_once():
    atlas, where = sp.blob_atlas(8, terrain(rim=(INK,), inset=1, rounding=2), columns=8)
    assert atlas.shape == (6 * 8, 8 * 8, 4)
    assert len(where) == 47 and len(set(where.values())) == 47


def test_fringe_is_independent_of_where_the_tile_is_cut():
    t = terrain(rim=(INK,), inset=3, rounding=3, fringe=2, fringe_seed=1)
    cells = np.zeros((6, 6), bool)
    cells[1:5, 1:5] = True
    big = np.kron(cells, np.ones((8, 8), bool))
    whole = sp.draw_terrain(big, t)
    again = sp.draw_terrain(big, t)
    assert (whole == again).all()
    sub = sp.draw_terrain(big[8:40, 8:40], t, origin=(8, 8))
    # the interior of the cropped draw agrees with the whole where edge padding does not interfere
    assert (sub[12:20, 12:20] == whole[20:28, 20:28]).all()


def test_compose_scene_layers_snap_and_limits():
    base = terrain()
    path = terrain(rim=(INK,), inset=2, rounding=3, shadow=INK, shadow_width=1)
    sprite = np.zeros((6, 6, 4), np.uint8)
    sprite[1:6, 1:5] = (*DIRT, 255)
    ground, props = sp.compose_scene(["....", ".PP.", "..S."], 8, base, {"P": path},
                                     {"S": sp.Prop(sprite, (3, 5))}, prop_shadow=INK)
    assert ground.shape == props.shape == (24, 32, 4)
    assert (ground[..., 3] == 255).all() and (props[..., 3] > 0).any()
    pal = [GRASS, DIRT, INK, (60, 160, 100)]
    assert set(sp.colours_in(sp.snap_to_palette(ground, pal))) <= set(pal)
    with pytest.raises(ValidationFailed):
        sp.compose_scene(["..", "."], 8, base, {})
    with pytest.raises(ValidationFailed):
        sp.compose_scene(["?"], 8, base, {})
    with pytest.raises(ValidationFailed):
        sp.compose_scene(["." * 200] * 100, 8, base, {})


def test_decor_is_deterministic_and_validated():
    base = terrain()
    sprite = np.zeros((4, 4, 4), np.uint8)
    sprite[:] = (*DIRT, 255)
    props = {"R": sp.Prop(sprite, (2, 3))}
    rows = ["." * 6] * 6
    one = sp.compose_scene(rows, 8, base, {}, props, decor=[sp.Decor("R", None, 0.4, 1)])
    two = sp.compose_scene(rows, 8, base, {}, props, decor=[sp.Decor("R", None, 0.4, 1)])
    assert (one[1] == two[1]).all() and (one[1][..., 3] > 0).any()
    with pytest.raises(ValidationFailed):
        sp.compose_scene(rows, 8, base, {}, props, decor=[sp.Decor("X", None, 0.4)])
    with pytest.raises(ValidationFailed):
        sp.compose_scene(rows, 8, base, {}, props, decor=[sp.Decor("R", None, 2.0)])


def test_ui_panel_and_slots():
    c = {"fill": (90, 60, 50), "border": (140, 90, 70), "light": (200, 150, 110),
         "shade": (50, 30, 30), "ink": INK}
    panel = sp.ui_panel(40, 30, radius=2, **c)
    assert panel.shape == (30, 40, 4)
    assert tuple(panel[0, 0]) == (0, 0, 0, 0)               # rounded corner is open
    assert tuple(panel[15, 0][:3]) == INK                   # outline on the edge
    assert tuple(panel[15, 20][:3]) == c["fill"]
    slotted = sp.ui_slots(panel, 2, 1, 10, 2, 6, 8, fill=c["shade"], border=INK, shade=INK)
    assert (slotted != panel).any()
    with pytest.raises(ValidationFailed):
        sp.ui_slots(panel, 9, 9, 10, 2, 6, 8, fill=INK, border=INK, shade=INK)
    with pytest.raises(ValidationFailed):
        sp.ui_panel(8, 8, radius=1, **c)


def test_ramp_goes_dark_to_light_with_the_hue_moving():
    r = sp.ramp((200, 110, 80), 5)
    lums = [sum(c) for c in r]
    assert lums == sorted(lums) and len(set(r)) == 5


def _flat_blob_svg() -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
            '<circle cx="20" cy="20" r="17" fill="#c9a070"/></svg>')


def test_shade_adds_bands_and_stays_inside_a_locked_palette():
    plain = vp.pixelize_svg(_flat_blob_svg(), 40, 40, colors=4, shade=0.0)
    shaded = vp.pixelize_svg(_flat_blob_svg(), 40, 40, colors=4, shade=0.7)
    assert plain.stats["shaded_pixels"] == 0 and shaded.stats["shaded_pixels"] > 0
    assert shaded.stats["colors_used"] > plain.stats["colors_used"]
    locked = [(201, 160, 112), (150, 110, 90), (230, 200, 150), (36, 26, 46)]
    held = vp.pixelize_svg(_flat_blob_svg(), 40, 40, palette=locked, shade=0.7, outline="none")
    assert set(held.palette) <= set(locked)
    with pytest.raises(ValidationFailed):
        vp.pixelize_svg(_flat_blob_svg(), 40, 40, shade=2.0)
    with pytest.raises(ValidationFailed):
        vp.pixelize_svg(_flat_blob_svg(), 40, 40, shade=0.5, light="below")


def test_patches_overlap_and_sit_under_the_small_marks():
    tex = sp.scatter_texture(
        32, GRASS, [((70, 180, 110), "patch-wide", 6), ((200, 110, 80), "dot", 6)], seed=2)
    colours = {tuple(p[:3]) for p in tex.reshape(-1, 4)}
    assert colours == {GRASS, (70, 180, 110), (200, 110, 80)}
    assert (tex == sp.scatter_texture(
        32, GRASS, [((70, 180, 110), "patch-wide", 6), ((200, 110, 80), "dot", 6)], seed=2)).all()


def test_prop_from_map_reads_a_hand_drawn_grid():
    prop = sp.prop_from_map(["oo", "o."], {"o": INK}, (0, 1))
    assert prop.pixels.shape == (2, 2, 4) and prop.pixels[1, 1, 3] == 0
    assert tuple(prop.pixels[0, 0][:3]) == INK
    with pytest.raises(ValidationFailed):
        sp.prop_from_map(["oo", "o"], {"o": INK}, (0, 0))      # ragged
    with pytest.raises(ValidationFailed):
        sp.prop_from_map(["ox"], {"o": INK}, (0, 0))           # unknown legend key
    with pytest.raises(ValidationFailed):
        sp.prop_from_map(["oo"], {"o": INK}, (5, 0))           # foot outside


def test_under_band_darkens_the_side_away_from_the_light():
    under = (10, 120, 90)
    t = terrain(rim=(INK,), under=under, under_width=2, lip=(230, 255, 240), inset=2, rounding=2)
    tile = sp.blob_tile(0, 16, t)
    colours = [tuple(p[:3]) for p in tile.reshape(-1, 4) if p[3]]
    assert under in colours and (230, 255, 240) in colours
    ys, _xs = np.nonzero((tile[..., :3] == under).all(-1) & (tile[..., 3] > 0))
    yl, _ = np.nonzero((tile[..., :3] == (230, 255, 240)).all(-1) & (tile[..., 3] > 0))
    assert ys.mean() > yl.mean()          # light from the top-left: the dark band is lower


def test_includes_keeps_a_terrain_continuous_under_another():
    base = sp.Terrain(sp.scatter_texture(16, DIRT, [], seed=0))
    grass = terrain()
    pond = sp.Terrain(sp.scatter_texture(16, (30, 80, 200), [], seed=0), inset=3)
    rows = ["GGG", "GWG", "GGG"]
    hole, _ = sp.compose_scene(rows, 8, base, {"G": grass, "W": pond}, order="GW")
    filled, _ = sp.compose_scene(rows, 8, base, {"G": grass, "W": pond}, order="GW",
                                 includes={"G": "W"})
    assert tuple(hole[9, 9][:3]) == DIRT                # a hole in the grass round the pond
    assert tuple(filled[9, 9][:3]) == GRASS             # grass runs on under the pond
    assert tuple(filled[12, 12][:3]) == (30, 80, 200)   # the pond itself is unchanged


def test_placements_put_a_prop_at_an_exact_pixel():
    sprite = np.zeros((4, 4, 4), np.uint8)
    sprite[:] = (*DIRT, 255)
    props = {"X": sp.Prop(sprite, (2, 3))}
    _, standing = sp.compose_scene(["..", ".."], 8, terrain(), {}, props, placements=[("X", 10, 12)])
    ys, xs = np.nonzero(standing[..., 3])
    assert (xs.min(), xs.max(), ys.min(), ys.max()) == (8, 11, 9, 12)
    with pytest.raises(ValidationFailed):
        sp.compose_scene(["."], 8, terrain(), {}, props, placements=[("Z", 1, 1)])


def test_pixel_font_draws_and_refuses_unknown_glyphs():
    canvas = np.zeros((8, 30, 4), np.uint8)
    sp.draw_text(canvas, 1, 1, "AB 1", INK)
    assert (canvas[..., 3] > 0).any()
    assert sp.text_width("AB") == 9 and sp.text_width("") == 0
    assert canvas[1, 2, 3] == 255                       # the top bar of the A
    with pytest.raises(ValidationFailed):
        sp.draw_text(canvas, 0, 0, "a@", INK)


def test_relight_darkens_to_the_ambient_and_warms_the_pool():
    flat = np.full((40, 60, 4), 100, np.uint8)
    flat[..., 3] = 255
    out = sp.relight(flat, (128, 128, 255), [sp.Light(30, 20, 14, (255, 128, 0))])
    assert tuple(out[0, 0]) == (50, 50, 100, 255)
    assert out[20, 30, 0] > 100 and out[20, 30, 0] > out[20, 30, 1]
    assert (out[..., 3] == 255).all() and (flat[..., :3] == 100).all()


def test_choose_palette_keeps_a_small_accent():
    picture = np.zeros((32, 32, 4), np.uint8)
    picture[..., 3] = 255
    picture[..., 1] = np.arange(32)[:, None] + 60
    picture[4, 4, :3] = (250, 40, 200)
    chosen = sp.choose_palette([picture], 8)
    assert len(chosen) == 8 and (250, 40, 200) in chosen


def test_a_motif_is_stamped_whole_and_wraps():
    red = (200, 0, 0)
    tex = sp.scatter_texture(16, GRASS, [], seed=3, motifs=[([(0, 0, red), (1, 0, red), (0, 1, INK)], 4)])
    assert (tex[..., :3] == red).all(-1).sum() == 8 and (tex[..., :3] == INK).all(-1).sum() == 4


def test_flat_props_join_the_ground_and_standing_ones_cast():
    box = np.zeros((8, 4, 4), np.uint8)
    box[...] = (10, 20, 30, 255)
    base = sp.Terrain(sp.scatter_texture(16, (200, 200, 200), []))
    props = {"F": sp.Prop(box, (2, 7), flat=True), "S": sp.Prop(box, (2, 7))}
    ground, standing = sp.compose_scene(["...."], 16, base, {}, props,
                                        placements=[("F", 8, 12), ("S", 30, 12)],
                                        cast=sp.Cast((128, 128, 128), (1.0, 0.0)))
    assert tuple(ground[10, 8, :3]) == (10, 20, 30) and standing[10, 8, 3] == 0
    assert tuple(ground[12, 35, :3]) == (100, 100, 100) and standing[10, 30, 3] == 255


def test_haze_fades_the_far_rows_and_leaves_the_near_ones():
    base = sp.Terrain(sp.scatter_texture(16, (100, 100, 100), []))
    haze = sp.Haze((200, 200, 200), near=60, far=10, strength=0.5)
    ground, _ = sp.compose_scene(["..."] * 5, 16, base, {}, haze=haze)
    assert tuple(ground[0, 5, :3]) == (150, 150, 150) and tuple(ground[79, 5, :3]) == (100, 100, 100)


def test_drift_varies_the_ground_in_five_steps_and_repeats():
    base = sp.Terrain(sp.scatter_texture(16, (100, 100, 100), []))
    made = [sp.compose_scene(["." * 12] * 12, 16, base, {}, drift=sp.Drift(48, 0.2, 3))[0] for _ in range(2)]
    tones = {int(v) for v in made[0][..., 0].ravel()}
    assert 3 <= len(tones) <= 5 and (made[0] == made[1]).all()


def test_a_shaft_lights_only_its_polygon():
    image = np.full((40, 40, 4), 255, np.uint8)
    shaft = sp.Light(0, 0, 10, (100, 100, 100), 1.0, ((10, 0), (30, 0), (30, 39), (10, 39)))
    out = sp.relight(image, (60, 60, 60), [shaft])
    assert tuple(out[20, 20, :3]) == (160, 160, 160) and tuple(out[20, 2, :3]) == (60, 60, 60)
