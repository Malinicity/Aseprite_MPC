"""Expanded original semantic pixel grammars for monsters, NPCs, props, and biomes.

Uses only PGF's native integer-grid Grid/Stamp/rows/stroke/block tools and
NativeAssets renderer so every generated frame preserves semantic Regions,
binary alpha, <=32 color budget, and structural QA compatibility.
"""

from __future__ import annotations

from dataclasses import replace
from enum import Enum

from pgf.adapters.native2d.assets import NativeAssets
from pgf.domain.art import Stage
from pgf.domain.assets import AssetProgram, AssetSpec, Family, Motion, NativeAsset, View
from pgf.domain.model import Color, Design, Expression, Hair, Request, Role
from pgf.domain.semantics import MaterialSlot as M
from pgf.domain.semantics import Region as R

from .asset_art import AssetLibrary, block, rows, stroke
from .operators import formulate_recipe
from .pixel_tools import Grid, Stamp
from .views import mirror


class MonsterArchetype(str, Enum):
    BEAST = "beast"
    SLIME = "slime"
    GOLEM = "golem"
    WRAITH = "wraith"


class NpcArchetype(str, Enum):
    VILLAGER = "villager"
    GUARD = "guard"
    MAGE = "mage"
    MERCHANT = "merchant"


class BiomeArchetype(str, Enum):
    MEADOW = "meadow"
    FOREST = "forest"
    CAVERN = "cavern"
    RUINS = "ruins"
    VOLCANIC = "volcanic"


def _slime(g: Grid, spec: AssetSpec, phase: int, motion: Motion | None) -> None:
    squish = (0, 1, 2, 1, 0, -1, -2, -1)[phase] if motion is not None else 0
    y_off = squish
    # Translucent-style gelatinous body with inner core and highlight rim
    spans = (
        (10, 22),
        (7, 25),
        (5, 27),
        (3, 29),
        (2, 30),
        (1, 31),
        (0, 32),
        (0, 32),
        (0, 32),
        (1, 31),
        (2, 30),
        (4, 28),
    )
    rows(g, (32, 46 + y_off), spans, R.TORSO, M.GEM)
    # Base shadow / foot contact
    block(g, (34, 58 + y_off), (62, 61), R.FOOT, M.PANTS, 1)
    # Inner nucleus (head region for QA)
    rows(g, (40, 48 + y_off), ((2, 10), (1, 11), (0, 12), (1, 11), (2, 10)), R.HEAD, M.COAT)
    # Expressive eyes
    g.stamp(Stamp((" 00", "040", " 00")), (41, 51 + y_off), R.EYE, M.INK, Stage.IDENTITY)
    g.stamp(Stamp((" 00", "040", " 00")), (51, 51 + y_off), R.EYE, M.INK, Stage.IDENTITY)
    # Tail / droplet crest
    g.stamp(Stamp((" 4", "433", " 2")), (34 + (phase % 3), 42 + y_off), R.TAIL, M.CREAM)


def _golem(g: Grid, spec: AssetSpec, phase: int, motion: Motion | None) -> None:
    stride = (0, 2, 3, 2, 0, -2, -3, -2)[phase] if motion is Motion.WALK else 0
    bob = -1 if motion is Motion.IDLE and phase in (2, 3, 4) else 0
    # Heavy stone legs
    for x, delta, region in ((36, -stride, R.FAR_LEG), (56, stride, R.NEAR_LEG)):
        block(g, (x + delta, 56), (x + delta + 8, 76), region, M.PANTS, 2)
        block(g, (x + delta - 1, 74), (x + delta + 9, 78), R.FOOT, M.LEATHER, 1)
    # Massive boulder torso
    rows(
        g,
        (24, 28 + bob),
        (
            (8, 38),
            (5, 41),
            (3, 43),
            (1, 45),
            (0, 46),
            (0, 46),
            (0, 46),
            (1, 45),
            (2, 44),
            (3, 43),
            (5, 41),
            (7, 39),
            (9, 37),
            (11, 35),
        ),
        R.TORSO,
        M.LEATHER,
    )
    # Rune core on chest
    g.stamp(Stamp((" 44", "4334", "4334", " 22")), (46, 38 + bob), R.TRIM, M.GEM)
    # Broad arms
    for ax, region in ((18, R.FAR_ARM), (68, R.NEAR_ARM)):
        block(g, (ax, 34 + bob), (ax + 9, 58 + bob), region, M.COAT, 2)
    # Embedded head & glowing eyes
    block(g, (38, 18 + bob), (58, 31 + bob), R.HEAD, M.LEATHER, 3)
    g.stamp(Stamp(("444", "030")), (41, 23 + bob), R.EYE, M.GEM, Stage.IDENTITY)
    g.stamp(Stamp(("444", "030")), (51, 23 + bob), R.EYE, M.GEM, Stage.IDENTITY)
    # Back stone spike (tail slot for QA)
    g.stamp(Stamp((" 3", "233", "122")), (24, 42 + bob), R.TAIL, M.PANTS)


def _wraith(g: Grid, spec: AssetSpec, phase: int, motion: Motion | None) -> None:
    hover = (0, -1, -2, -1, 0, 1, 2, 1)[phase] if motion is not None else 0
    # Tattered floating cloak
    rows(
        g,
        (32, 34 + hover),
        (
            (8, 24),
            (6, 26),
            (4, 28),
            (3, 29),
            (2, 30),
            (1, 31),
            (0, 32),
            (0, 32),
            (1, 31),
            (2, 29),
            (4, 27),
            (6, 25),
            (8, 22),
            (10, 19),
        ),
        R.TORSO,
        M.COAT,
    )
    # Spectral wisps (tail + foot anchors)
    for wx in (38, 46, 54):
        stroke(g, (wx, 62 + hover), (wx - 2, 72 + hover), R.TAIL, M.GEM, 3, 2)
    block(g, (44, 70 + hover), (50, 73 + hover), R.FOOT, M.GEM, 2)
    # Hooded skull/head
    rows(
        g,
        (38, 16 + hover),
        ((4, 15), (2, 17), (1, 18), (0, 19), (0, 19), (1, 18), (2, 17), (4, 15)),
        R.HEAD,
        M.PANTS,
    )
    g.stamp(Stamp(("44", "43")), (43, 23 + hover), R.EYE, M.GEM, Stage.IDENTITY)
    g.stamp(Stamp(("44", "43")), (50, 23 + hover), R.EYE, M.GEM, Stage.IDENTITY)


def build_monster(
    archetype: str = "beast",
    seed: int = 0,
    view: str = "right",
    motion: str | None = None,
    phase: int = 0,
) -> NativeAsset:
    """Generate a monster NativeAsset from an expanded archetype."""
    arch = MonsterArchetype(archetype.lower())
    v = View(view.lower())
    m = Motion(motion.lower()) if motion is not None else None
    spec = AssetSpec(family=Family.CREATURE, seed=seed, view=v)

    if arch is MonsterArchetype.BEAST:
        prog = AssetLibrary().formulate(spec, motion=m, phase=phase)
        return NativeAsset(spec, NativeAssets().render(prog))

    palette_map = {
        MonsterArchetype.SLIME: ("#3c9d78", "#7cf0bd", "#245c4c"),
        MonsterArchetype.GOLEM: ("#6f6a63", "#5fd6e8", "#4f4a44"),
        MonsterArchetype.WRAITH: ("#3b3355", "#c882f5", "#262038"),
    }
    cloth, accent, pants = palette_map[arch]
    design = replace(
        Design(),
        cloth=Color(cloth),
        accent=Color(accent),
        trousers=Color(pants),
        leather=Color("#5c5650"),
    )
    spec = AssetSpec(family=Family.CREATURE, seed=seed, design=design, view=v)
    g = Grid()
    if arch is MonsterArchetype.SLIME:
        _slime(g, spec, phase, m)
    elif arch is MonsterArchetype.GOLEM:
        _golem(g, spec, phase, m)
    else:
        _wraith(g, spec, phase, m)
    patches = mirror(g.operations) if v is View.LEFT else g.operations
    prog = AssetProgram(spec, formulate_recipe(Request(design)), patches)
    return NativeAsset(spec, NativeAssets().render(prog))


def build_npc(
    archetype: str = "villager",
    seed: int = 0,
    view: str = "right",
    expression: str = "neutral",
    motion: str | None = None,
    phase: int = 0,
) -> NativeAsset:
    """Generate a role-styled NPC with archetype-appropriate palette and gear."""
    arch = NpcArchetype(archetype.lower())
    presets: dict[NpcArchetype, tuple[Role, Hair, str, str, str, str]] = {
        NpcArchetype.VILLAGER: (Role.ARTISAN, Hair.BOB, "#5f8c61", "#4f4852", "#8b5c3e", "#d8b16a"),
        NpcArchetype.GUARD: (Role.WARDEN, Hair.CROP, "#526982", "#3a404d", "#6e4e3a", "#c8cfd8"),
        NpcArchetype.MAGE: (Role.SCOUT, Hair.SWEPT, "#4d3e7a", "#32294d", "#63433a", "#6ee7e0"),
        NpcArchetype.MERCHANT: (Role.ARTISAN, Hair.SWEPT, "#9b4a3e", "#4e4444", "#8a5a36", "#e6c35c"),
    }
    role, hair_style, cloth, trousers, leather, accent = presets[arch]
    design = Design(
        role=role,
        hair_style=hair_style,
        expression=Expression(expression.lower()),
        cloth=Color(cloth),
        trousers=Color(trousers),
        leather=Color(leather),
        accent=Color(accent),
    )
    spec = AssetSpec(family=Family.CHARACTER, seed=seed, design=design, view=View(view.lower()))
    m = Motion(motion.lower()) if motion is not None else None
    prog = AssetLibrary().formulate(spec, motion=m, phase=phase)
    return NativeAsset(spec, NativeAssets().render(prog))


def build_biome_environment(
    biome: str = "meadow",
    seed: int = 0,
) -> NativeAsset:
    """Generate a biome-themed environment tile/feature study."""
    b = BiomeArchetype(biome.lower())
    biome_palettes: dict[BiomeArchetype, tuple[str, str, str, str]] = {
        BiomeArchetype.MEADOW: ("#567549", "#4f5666", "#7a5b3e", "#6ec2cc"),
        BiomeArchetype.FOREST: ("#2f5e3b", "#454a54", "#5c3f2e", "#4c96a8"),
        BiomeArchetype.CAVERN: ("#4d5466", "#3b3d4a", "#524640", "#5ad4e6"),
        BiomeArchetype.RUINS: ("#6b7454", "#666a75", "#7a6d5a", "#89b8b0"),
        BiomeArchetype.VOLCANIC: ("#4f3430", "#3a3238", "#473530", "#f07c3e"),
    }
    cloth, trousers, leather, accent = biome_palettes[b]
    design = Design(
        cloth=Color(cloth),
        trousers=Color(trousers),
        leather=Color(leather),
        accent=Color(accent),
    )
    spec = AssetSpec(family=Family.ENVIRONMENT, seed=seed, design=design, view=View.RIGHT)
    prog = AssetLibrary().formulate(spec)
    return NativeAsset(spec, NativeAssets().render(prog))
