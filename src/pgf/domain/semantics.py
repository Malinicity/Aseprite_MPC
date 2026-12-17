"""Stable semantic identifiers shared by all synthesis adapters."""
from enum import Enum, IntEnum
from typing import Literal, TypeAlias

class Region(IntEnum):
    NONE=0; TAIL=1; FAR_LEG=2; NEAR_LEG=3; FOOT=4; TORSO=5; FAR_ARM=6; NEAR_ARM=7; HAND=8; NECK=9; HEAD=10; HAIR=11; EYE=12; NOSE=13; MOUTH=14; EAR=15; WING=16; BILL=17; TRIM=18; OUTLINE=19; CHEST=20; PELVIS=21; BROW=22; GROUND=23; FOLIAGE=24; TRUNK=25; STRUCTURE=26; ROOF=27; PROP=28; WATER=29; EFFECT=30; STONE=31
class Material(IntEnum):
    NONE=0; SKIN=1; CLOTH=2; LEATHER=3; HAIR=4; FUR=5; FEATHER=6; HORN=7; EYE=8; METAL=9; INK=10; MARKING=11; TROUSERS=12

class MaterialSlot(str, Enum):
    HAIR='hair'
    SKIN='skin'
    COAT='coat'
    PANTS='pants'
    LEATHER='leather'
    CREAM='cream'
    SCARF='scarf'
    METAL='metal'
    GEM='gem'
    INK='ink'

Shade: TypeAlias = Literal[0, 1, 2, 3, 4]
