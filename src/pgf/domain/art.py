"""Immutable semantic drawing program on a native integer pixel grid."""
from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import TypeAlias
from .semantics import MaterialSlot, Region, Shade

Vec: TypeAlias = tuple[float, float]

class ShapeLanguage(Enum):
    ANGULAR = 'angular'
    CURVED = 'curved'
    BLOCK = 'block'

class Costume(Enum):
    TRAVEL = 'travel'
    WORKSHOP = 'workshop'
    GUARD = 'guard'

class Stage(Enum):
    BODY = 'body'
    APPAREL = 'apparel'
    IDENTITY = 'identity'

@dataclass(frozen=True, slots=True)
class Intent:
    language: ShapeLanguage
    costume: Costume
    focal: Region
    weight: float
    stride: float
    tilt: float

    def __post_init__(self) -> None:
        if not isinstance(self.language, ShapeLanguage) or not isinstance(self.costume, Costume) or not isinstance(self.focal, Region):
            raise TypeError('Invalid intent')
        if not all(type(v) in (float,int) and isfinite(v) for v in (self.weight, self.stride, self.tilt)):
            raise ValueError('Nonfinite intent')

Cell: TypeAlias = tuple[int, int]

@dataclass(frozen=True, slots=True)
class PixelPatch:
    """Exact native cells, not a sampled contour; coordinates are (x, y)."""
    region: Region
    material: MaterialSlot
    shade: Shade
    cells: tuple[Cell, ...]
    stage: Stage
    within: tuple[Region, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.region, Region) or self.region is Region.NONE or not isinstance(self.material, MaterialSlot) or not isinstance(self.stage, Stage):
            raise TypeError('Invalid pixel semantics')
        if type(self.shade) is not int or not 0 <= self.shade <= 4:
            raise ValueError('Invalid pixel shade')
        if type(self.cells) is not tuple or not self.cells or any(type(c) is not tuple or len(c) != 2 or any(type(v) is not int or v < 0 for v in c) for c in self.cells):
            raise ValueError('Expected nonnegative integer cells')
        if len(set(self.cells)) != len(self.cells):
            raise ValueError('Duplicate pixel cells')
        if type(self.within) is not tuple or not all(isinstance(r, Region) for r in self.within):
            raise TypeError('Invalid pixel ownership')

@dataclass(frozen=True, slots=True)
class Composition:
    intent: Intent
    patches: tuple[PixelPatch, ...]
    variant: int

    def __post_init__(self) -> None:
        if not isinstance(self.intent,Intent) or type(self.patches) is not tuple or not self.patches or not all(isinstance(p,PixelPatch) for p in self.patches):
            raise ValueError('Invalid artistic composition')
        if type(self.variant) is not int or self.variant < 0:
            raise ValueError('Invalid candidate identity')

@dataclass(frozen=True, slots=True)
class CandidateRecord:
    index: int
    digest: str
    penalty: int

    def __post_init__(self) -> None:
        if type(self.index) is not int or self.index < 0 or type(self.penalty) is not int or self.penalty < 0:
            raise ValueError('Invalid candidate diagnostic')
        if type(self.digest) is not str or len(self.digest)!=64 or any(c not in '0123456789abcdef' for c in self.digest):
            raise ValueError('Invalid candidate digest')
