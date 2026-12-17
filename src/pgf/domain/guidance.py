"""Semantic, immutable contracts for evidence-driven artistic guidance."""
from dataclasses import dataclass
from enum import Enum
from math import isfinite
import re

class RuleId(str):
    __slots__ = ()

    def __new__(cls, value: str) -> 'RuleId':
        if type(value) is not str or not re.fullmatch(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+', value):
            raise ValueError('Invalid artistic rule identity')
        return super().__new__(cls, value)

class Metric(str, Enum):
    EYE_PIXELS = 'eye_pixels'
    MOUTH_PIXELS = 'mouth_pixels'
    BROW_PIXELS = 'brow_pixels'
    FACE_SHARE = 'face_share'
    HAND_PIXELS = 'hand_pixels'
    FOOT_PIXELS = 'foot_pixels'
    NEGATIVE_SPACE = 'leg_negative_space'
    PALETTE_COUNT = 'palette_count'
    OUTLINE_SHARE = 'outline_share'
    TRIM_SHARE = 'trim_share'
    VALUE_RANGE = 'value_range'
    DISCONNECTED_PIXELS = 'disconnected_pixels'
    ORPHAN_PIXELS = 'orphan_pixels'

class Bound(str, Enum):
    MINIMUM = 'minimum'
    MAXIMUM = 'maximum'

@dataclass(frozen=True, slots=True)
class Guidance:
    rule: RuleId
    metric: Metric
    bound: Bound
    limit: float

    def __post_init__(self) -> None:
        if type(self.rule) is not RuleId or not isinstance(self.metric, Metric) or not isinstance(self.bound, Bound):
            raise TypeError('Expected semantic guidance')
        if type(self.limit) not in (int, float) or not isfinite(self.limit) or self.limit < 0:
            raise ValueError('Invalid guidance threshold')

@dataclass(frozen=True, slots=True)
class Observation:
    guidance: Guidance
    observed: float

    def __post_init__(self) -> None:
        if not isinstance(self.guidance, Guidance) or type(self.observed) not in (int, float) or not isfinite(self.observed) or self.observed < 0:
            raise ValueError('Invalid artistic observation')

    @property
    def passes(self) -> bool:
        if self.guidance.bound is Bound.MINIMUM:
            return self.observed >= self.guidance.limit
        return self.observed <= self.guidance.limit
