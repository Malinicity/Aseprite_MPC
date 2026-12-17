"""Style profiles: what "SNES classic", "SNES premium" and "HD-2D" mean as numbers.

A profile is a named set of production budgets (canvas, colours, ramps, outline, frames,
palette depth, lighting) that a sprite can be planned and judged against. It is pure data
plus one pure comparison, so it needs no Aseprite and can be read before a pixel is drawn.

**Every figure says where it comes from**, because a number that sounds historical and is
really somebody's habit is how a tool ends up lying about art. Each profile carries a
`basis` list whose entries are tagged:

  * ``hardware``   - a limit of the real machine (the SNES sprite palette has 16 entries,
                     one of them transparent; colour is 15-bit).
  * ``reference``  - a figure read off shipped games by public write-ups (a Final Fantasy VI
                     party member is 16x24 px with about 12 colours).
  * ``convention`` - this project's own production budget. Reasonable, adjustable, and
                     **not** a claim about any particular game.

No profile claims to reproduce a studio's internal process. Capcom's palette and outline
policy, for one, is not publicly documented and nothing here pretends otherwise.

Severity: an ``error`` is a hard limit the profile declares (hardware, or a budget the
profile makes mandatory); a ``warning`` is a convention worth a look. Neither says the art
is good: this module counts and compares, and `render_preview` is where looking happens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .errors import ValidationFailed

HARDWARE = "hardware"
REFERENCE = "reference"
CONVENTION = "convention"


@dataclass(frozen=True)
class SubjectBudget:
    """Budgets for one kind of asset inside a profile."""

    sizes: tuple[tuple[int, int], ...]  # canvases this profile is meant for, w x h
    max_colors: int  # most colours the art may draw with
    min_colors: int = 3  # fewer than this is a flat fill, not a form
    ramps: tuple[int, int] = (2, 7)  # how many colour ramps the palette should form
    hard_colors: bool = False  # True: exceeding max_colors is an error, not a warning


@dataclass(frozen=True)
class AnimationBudget:
    walk_frames: tuple[int, int]
    idle_frames: tuple[int, int]
    fps: tuple[int, int]
    directions: tuple[int, ...]


@dataclass(frozen=True)
class StyleProfile:
    id: str
    title: str
    summary: str
    character: SubjectBudget
    prop: SubjectBudget
    tile: SubjectBudget
    animation: AnimationBudget
    outline: str  # the outline policy, in words, because it cannot be measured honestly
    palette_depth_bits: int | None  # 15 = snap to BGR555; None = free RGB
    max_isolated_pixels: int  # lone pixels tolerated before it reads as noise
    lighting: str  # "baked" (shading painted into the sprite) or "engine" (the engine lights it)
    companion_maps: tuple[str, ...]  # extra images the engine needs beside the colour sprite
    basis: tuple[tuple[str, str], ...] = field(default_factory=tuple)  # (kind, claim)
    workflow: tuple[str, ...] = field(default_factory=tuple)  # ordered tools to reach it

    def budget(self, subject: str) -> SubjectBudget:
        if subject not in ("character", "prop", "tile", "icon"):
            raise ValidationFailed(
                f"subject must be one of character, prop, tile, icon; got {subject!r}.")
        return {"character": self.character, "prop": self.prop, "icon": self.prop,
                "tile": self.tile}[subject]

    def to_dict(self) -> dict[str, Any]:
        def sub(b: SubjectBudget) -> dict[str, Any]:
            return {"sizes": [list(s) for s in b.sizes], "max_colors": b.max_colors,
                    "min_colors": b.min_colors, "ramps": list(b.ramps),
                    "hard_colors": b.hard_colors}
        return {
            "id": self.id, "title": self.title, "summary": self.summary,
            "character": sub(self.character), "prop": sub(self.prop), "tile": sub(self.tile),
            "animation": {"walk_frames": list(self.animation.walk_frames),
                          "idle_frames": list(self.animation.idle_frames),
                          "fps": list(self.animation.fps),
                          "directions": list(self.animation.directions)},
            "outline": self.outline,
            "palette_depth_bits": self.palette_depth_bits,
            "max_isolated_pixels": self.max_isolated_pixels,
            "lighting": self.lighting,
            "companion_maps": list(self.companion_maps),
            "basis": [{"kind": k, "claim": c} for k, c in self.basis],
            "workflow": list(self.workflow),
        }


# ------------------------------------------------------------------------------ profiles

SNES_CLASSIC = StyleProfile(
    id="snes_classic",
    title="SNES classic (16-bit JRPG field sprite)",
    summary=(
        "Small, readable, hand-placed field sprites in the manner of Final Fantasy VI and "
        "Chrono Trigger: a big-headed 3/4 figure, one 16-colour palette, selective outline."),
    character=SubjectBudget(sizes=((16, 24), (16, 32), (24, 32), (32, 32), (32, 48)),
                            max_colors=16, min_colors=6, ramps=(3, 5), hard_colors=True),
    prop=SubjectBudget(sizes=((8, 8), (16, 16), (16, 32), (32, 32)),
                       max_colors=16, min_colors=2, ramps=(1, 4), hard_colors=True),
    tile=SubjectBudget(sizes=((8, 8), (16, 16)), max_colors=16, min_colors=2,
                       ramps=(1, 4), hard_colors=True),
    animation=AnimationBudget(walk_frames=(2, 4), idle_frames=(1, 2), fps=(6, 10),
                              directions=(4,)),
    outline=("Selective outline: a near-black or dark-hue keyline on the silhouette, softened "
             "to a dark shade of the neighbouring colour where light hits. Pure black "
             "everywhere is the lazy version."),
    palette_depth_bits=15,
    max_isolated_pixels=6,
    lighting="baked",
    companion_maps=(),
    basis=(
        (HARDWARE, "A SNES sprite uses a 4bpp palette of 16 entries; colour 0 is transparent, "
                   "so 15 visible colours."),
        (HARDWARE, "Colour is 15-bit (5 bits per channel, 32,768 colours): each channel is a "
                   "multiple of 8 once expanded to 8 bits."),
        (REFERENCE, "A Final Fantasy VI party member is 16x24 px; battle sprites use about 12 "
                    "colours (jbahamon.github.io/jrpgs, Siliconera/Shibuya interview)."),
        (REFERENCE, "Chrono Trigger characters run about 32-36 px tall with about 12 colours."),
        (REFERENCE, "The proportions are chibi: the head is large, so in FFVI it is drawn "
                    "almost flat rather than as a sphere."),
        (CONVENTION, "2-4 walk frames and 4 directions are typical of field sprites of the era; "
                     "the budget is this project's, not a measured average."),
    ),
    workflow=("create_sprite", "set_palette", "draw_pixel_map", "shade_region_by_light",
              "outline_smart", "assess_sprite", "validate_sprite_against_style",
              "export_game_asset_bundle"),
)

SNES_PREMIUM = StyleProfile(
    id="snes_premium",
    title="SNES premium (late 16-bit, boss/hero detail)",
    summary=(
        "The most a 16-bit artist would put on a hero or a boss: a larger canvas built from "
        "more than one palette or layered sprites, richer ramps, anti-aliased by hand, "
        "colour-shifted shading."),
    character=SubjectBudget(sizes=((32, 48), (48, 64), (64, 64)), max_colors=32,
                            min_colors=12, ramps=(4, 7)),
    prop=SubjectBudget(sizes=((16, 16), (32, 32), (48, 48)), max_colors=24, min_colors=4,
                       ramps=(2, 5)),
    tile=SubjectBudget(sizes=((16, 16), (32, 32)), max_colors=24, min_colors=4, ramps=(2, 6)),
    animation=AnimationBudget(walk_frames=(6, 8), idle_frames=(2, 4), fps=(8, 12),
                              directions=(4, 8)),
    outline=("Selective, coloured outline of 1 px: dark hue-shifted shade of the material it "
             "borders, darkest where the form turns away from the light, lightest or absent "
             "on lit edges. Interior lines are the same shade family, never pure black."),
    palette_depth_bits=15,
    max_isolated_pixels=10,
    lighting="baked",
    companion_maps=(),
    basis=(
        (HARDWARE, "More than 16 colours on one figure means composing sprites that each use "
                   "their own 16-entry palette; this is how large bosses were built."),
        (REFERENCE, "Square's own Pixel Remaster redraws kept SNES restraint on detail "
                    "(Siliconera, Shibuya interview)."),
        (CONVENTION, "16-32 colours per character, 4-7 ramps of 3-5 steps, 1 px coloured "
                     "outline and an 8-frame walk are the MasterSkill SNES-HD budgets "
                     "(master_skill/references/snes-hd-style.md), kept here so the two agree."),
    ),
    workflow=("create_sprite", "set_palette", "generate_ramp", "draw_pixel_map",
              "shade_region_by_light", "specular_highlight", "outline_smart", "assess_sprite",
              "validate_sprite_against_style", "validate_loop", "export_game_asset_bundle"),
)

HD2D = StyleProfile(
    id="hd2d",
    title="Pixel HD / HD-2D (flat sprite lit by the engine)",
    summary=(
        "The Octopath Traveler approach: characters are still hand-placed pixel art, drawn "
        "flat like paper, and the 3D scene supplies light, shadow, depth of field and bloom. "
        "The sprite must therefore be lit well *by the engine*: clean silhouettes, a "
        "normal-friendly shading plan and companion maps."),
    character=SubjectBudget(sizes=((48, 64), (64, 96), (96, 96), (96, 128)), max_colors=48,
                            min_colors=16, ramps=(5, 9)),
    prop=SubjectBudget(sizes=((32, 32), (48, 48), (64, 64), (96, 96)), max_colors=32,
                       min_colors=6, ramps=(2, 6)),
    tile=SubjectBudget(sizes=((16, 16), (32, 32), (64, 64)), max_colors=32, min_colors=6,
                       ramps=(2, 7)),
    animation=AnimationBudget(walk_frames=(8, 12), idle_frames=(4, 8), fps=(10, 15),
                              directions=(4, 8)),
    outline=("Selective, coloured outline of 1 px, thinner or absent where the engine's "
             "rim light and contact shadow already separate the figure from the ground. "
             "Never rely on a soft glow baked into the sprite: bloom is the engine's job."),
    palette_depth_bits=None,
    max_isolated_pixels=16,
    lighting="engine",
    companion_maps=("normal", "emission"),
    basis=(
        (REFERENCE, "HD-2D places 2D pixel sprites in a 3D world; lighting, depth of field and "
                    "bloom come from the engine (Unreal Engine developer interview on "
                    "Octopath Traveler II; Wikipedia 'HD-2D')."),
        (REFERENCE, "The developers describe the characters as flat, 'like paper with no "
                    "thickness', and raised tile and colour density because sprites looked "
                    "sparse on a larger screen (Acquire / Nintendo Everything)."),
        (REFERENCE, "The sequel aimed for art that 'just barely' reads as pixel art."),
        (CONVENTION, "No studio has published per-character pixel sizes or colour counts, so "
                     "every size and colour figure in this profile is this project's budget. "
                     "96x96 is the native size of the PGF generators."),
    ),
    workflow=("create_sprite", "pgf_generate_character_views", "draw_pixel_map",
              "pgf_illuminate_asset", "surface_emission", "assess_sprite",
              "validate_sprite_against_style", "validate_loop", "export_game_asset_bundle",
              "export_godot_spriteframes"),
)

PROFILES: dict[str, StyleProfile] = {p.id: p for p in (SNES_CLASSIC, SNES_PREMIUM, HD2D)}


def get_profile(profile_id: str) -> StyleProfile:
    try:
        return PROFILES[profile_id]
    except KeyError:
        raise ValidationFailed(
            f"Unknown style profile {profile_id!r}. Choose from: {', '.join(PROFILES)}.") from None


def list_profiles() -> list[dict[str, Any]]:
    return [{"id": p.id, "title": p.title, "summary": p.summary,
             "character_sizes": [list(s) for s in p.character.sizes],
             "character_max_colors": p.character.max_colors} for p in PROFILES.values()]


# --------------------------------------------------------------------------- validation

def bgr555_off_grid(colors: list[str]) -> list[str]:
    """Colours that a 15-bit display could not show exactly.

    5 bits per channel expand to 8 bits as ``(v << 3) | (v >> 2)``, so the exact set per
    channel is 0, 8, 16 ... 255 only approximately: the representable values are
    ``{(v << 3) | (v >> 2) for v in range(32)}``. A colour that is not one of them was not
    chosen for the hardware and will shift when quantised.
    """
    valid = {(v << 3) | (v >> 2) for v in range(32)}
    off = []
    for c in colors:
        h = c.lstrip("#")
        if len(h) < 6:
            continue
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        if len(h) >= 8 and int(h[6:8], 16) == 0:
            continue  # a fully transparent entry is not a colour
        if r not in valid or g not in valid or b not in valid:
            off.append("#" + h[:6].lower())
    return off


def _check(name: str, ok: bool, level: str, detail: str) -> dict[str, Any]:
    return {"name": name, "ok": ok, "level": level, "detail": detail}


def compare(profile: StyleProfile, subject: str, info: dict[str, Any],
            metrics: dict[str, Any] | None, palette: list[str] | None) -> list[dict[str, Any]]:
    """Judge a sprite's measurements against a profile. Pure: no Aseprite, no I/O.

    `info` is `get_sprite_info`, `metrics` the `metrics` block of `assess_sprite` (or None
    when it was not run), `palette` the palette entries (or None).
    """
    budget = profile.budget(subject)
    checks: list[dict[str, Any]] = []
    width, height = int(info["width"]), int(info["height"])

    allowed = [list(s) for s in budget.sizes]
    on_size = [width, height] in allowed or (
        subject == "tile" and any(width % w == 0 and height % h == 0 for w, h in budget.sizes))
    checks.append(_check(
        "canvas_size", on_size, "warning",
        f"{width}x{height} is a {profile.id} {subject} size." if on_size else
        f"{width}x{height} is not a usual {profile.id} {subject} size "
        f"({', '.join(f'{w}x{h}' for w, h in allowed)}). Larger canvases invite more detail "
        "than the profile's colour budget can carry."))

    if info.get("color_mode") == "indexed" and profile.id != "hd2d":
        checks.append(_check("color_mode", True, "warning",
                             "Indexed colour matches the way the hardware held palettes."))

    if metrics is not None:
        colors = int(metrics.get("colors", 0))
        over = colors > budget.max_colors
        checks.append(_check(
            "color_budget", not over, "error" if budget.hard_colors else "warning",
            f"{colors} colours drawn; the {profile.id} {subject} budget is "
            f"{budget.max_colors}." if over else
            f"{colors} colours drawn, within the {budget.max_colors}-colour budget."))
        if colors < budget.min_colors:
            checks.append(_check(
                "color_floor", False, "warning",
                f"Only {colors} colours: under {budget.min_colors} a figure has no shading "
                "ramp to speak of and reads flat."))
        ramps = int(metrics.get("ramps", 0))
        lo, hi = budget.ramps
        checks.append(_check(
            "ramp_count", lo <= ramps <= hi, "warning",
            f"{ramps} ramps in use; {profile.id} aims for {lo}-{hi}."
            if not lo <= ramps <= hi else f"{ramps} ramps, inside {lo}-{hi}."))
        iso = int(metrics.get("isolated_pixels", 0))
        checks.append(_check(
            "noise", iso <= profile.max_isolated_pixels, "warning",
            f"{iso} isolated pixels (limit {profile.max_isolated_pixels}); lone pixels read as "
            "noise at 1x." if iso > profile.max_isolated_pixels else
            f"{iso} isolated pixels, inside the limit of {profile.max_isolated_pixels}."))

    # A deliberate palette, not the 256-entry default that nobody chose.
    if profile.palette_depth_bits == 15 and palette is not None and len(palette) <= 64:
        off = bgr555_off_grid(palette)
        checks.append(_check(
            "bgr555_palette", not off, "warning",
            f"{len(off)} palette colours are not exact 15-bit values "
            f"(e.g. {', '.join(off[:3])}); snap them or the hardware would shift them."
            if off else "Every palette colour is an exact 15-bit value."))

    tags = {t["name"].lower(): t for t in info.get("tags", [])}
    if subject == "character":
        for kind, (lo, hi) in (("walk", profile.animation.walk_frames),
                               ("idle", profile.animation.idle_frames)):
            found = [t for n, t in tags.items() if n.startswith(kind)]
            if not found:
                continue
            for t in found:
                n = int(t["to"]) - int(t["from"]) + 1
                checks.append(_check(
                    f"{kind}_frames:{t['name']}", lo <= n <= hi, "warning",
                    f"Tag '{t['name']}' has {n} frames; {profile.id} aims for {lo}-{hi}."
                    if not lo <= n <= hi else f"Tag '{t['name']}' has {n} frames."))
    return checks


def verdict(checks: list[dict[str, Any]]) -> dict[str, Any]:
    errors = [c["detail"] for c in checks if not c["ok"] and c["level"] == "error"]
    warnings = [c["detail"] for c in checks if not c["ok"] and c["level"] == "warning"]
    return {"passed": not errors, "checks": checks, "errors": errors, "warnings": warnings}
