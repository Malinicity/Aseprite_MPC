# Characters, creatures and animation | production runbook

## 0. Character identity contract

Record reference, character id and silhouette signature; top-down 3/4 camera yaw, heights (`head_y`, `shoulder_y`, `hip_y`, `feet_y`), head/body ratio, shoulder width, cape/hair silhouette, equipment, handedness, dominant material and color accent. Define a single **foot anchor** for all poses and explicit z-order of torso, head, near/far limbs and held items. Four and eight directions are separate artistic tasks, not mirrored pixels.

## 1. Master pose before rotations

- Draw one three-quarter pose (South) complete in grayscale then color. Distinguish torso and legs with air gaps and value separation. Establish pose graph and pixel-map landmarks.
- Construct N/S/E/W by re-projecting volumes, not flipping the whole character blindly. Back view shows back of head/cape, front view face/torso, side view near arm and far limb foreshortening. Save these four as named visual anchors.
- NE/SE/SW/NW, when requested, require genuine three-quarter geometry. Only mirror left/right when costume is visually symmetric and handedness permits; inspect side-specific accessories.
- Keep consistent skull dimensions, shoulder widths, height of boots and foot anchor across all frames. Review side-by-side filmstrip at 1x.

## 2. Original animation design

An **idle** means breath/weight, blink or swaying cloth, with floor contact stable. Duplicating a cel and moving it down one pixel is useful as scaffolding, but does NOT constitute complete polished idle.

A **walk** requires contact → down → pass → up → other contact/down/pass/up for a typical 8-frame cycle (variable by top-down view and speed). Every pose must have changed limb positions and center-of-mass progression; not eight copies with a vertical offset. One leg supports while the other passes; feet on planted contact frames must not skate. Keep torso height and volume physically consistent. Use `make_8_direction_walk_template` only to create slots/tags; author each direction's limbs and weights.

An **attack** requires anticipation → primary acceleration → hit/contact → recovery. Prefer clarity of hit moment over dense frames. Enemy attacks telegraph danger early and distinguish range/direction; omit repeated frames unless a true hold with explicit duration.

**Quadrupeds:** four legs have front/back phase offsets, weight transfer, separate spine flex, tail inertia and foot contact; do not apply human pelvis walk. Test gait references from Saint11's quadruped tutorials and validate silhouette profiles.

**Flying/non-humanoid:** do not fake a humanoid rig. Build creature-specific appendage groups and motion model (wing downstroke, tentacle phase offsets, body inertia). Animate shadows/ground anchor separately.

## 3. Aseprite/Malloy methods

1. `create_sprite` or `create_character_sprite(with_placeholder=False)`; build editable layers such as `body`, `head`, `arm_far`, `leg_far`, `arm_near`, `leg_near`, `cape`, `fx` using `add_layer` and `add_group_layer`.
2. `generate_ramp`, `set_palette` before detailed work; manual `draw_pixel_map`, `draw_pixels`, `draw_polyline`, `fill_area`, `outline_smart`. `get_pixels(format="map")` for inspection of precise areas. Watch clipping fields.
3. `make_8_direction_walk_template` for timeline only or `add_frame` and `add_tag` for custom directions; `copy_cel`/`link_cels` only for truly static components. Set timing using `set_frame_duration` or `apply_timing_curve` where appropriate.
4. For each tag: `validate_loop(filename, tag=..., loops=true|false)`, `export_motion_trail`, inspect key poses via `render_preview`. `validate_loop` warnings are observations when intentional; annotate waivers rather than blind passes.
5. Before export, check `get_sprite_info` frames/tags/layers and `assess_sprite` for each distinct pose, not only frame 1.

## 4. Anti-slide/volume checks

- For each frame, compare opaque bbox/centroid of head/torso to master; a moving arm changes silhouette but should not randomly resize skull.
- During contact frames, exact sole positions (against ground) or intended controlled root motion; “no root motion” and “animated displacement” are different conventions.
- Pixel stepping: when needed, encode subpixel motion through color/shape pattern without fractional raster transforms; preserve nearest filtering.
- Test loop seam: last-to-first should be continuous yet avoid duplicating the exact first image at end (unless intentional hold). For one-shot, do not force wrap.
- No cross-frame palette drift, outline weight drift, disappearing accessories or duplicate cloned frames masquerading as action.

## 5. Filmstrip review protocol

Make an 8–16px gap between rendered poses for visual review. At 1x, answer: same individual? direction correct? readable near/far limbs? contact? consistent size? No accessory flips? In animation at real frame duration: weight, tempo, acceleration, hit feel. If the model cannot see previews, do not claim human-level review.

## 6. Shipping contract

Source `.aseprite` with editable layers, palette, tags & durations; per-direction previews; sprite sheet+JSON+`SpriteFrames.tres`; slice metadata for foot pivot/hit/hurt; `gameplay` placeholder hooks optional, never labeled collision-ready unless Godot is actually configured. Record technical QA and art director approval separately.
