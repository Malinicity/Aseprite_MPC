"""Immutable semantic contracts; no IO, graphics or framework dependencies."""
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from hashlib import sha256
import re
from typing import Final, TypeAlias
from .semantics import Region, Material
from .art import Composition, CandidateRecord
from .guidance import Guidance

class Role(str, Enum):
    SCOUT = 'scout'
    ARTISAN = 'artisan'
    WARDEN = 'warden'

class Hair(str, Enum):
    SWEPT = 'swept'
    CROP = 'crop'
    BOB = 'bob'

class Expression(str, Enum):
    NEUTRAL = 'neutral'
    STERN = 'stern'
    SMILE = 'smile'
    BLINK = 'blink'

class Size(IntEnum):
    PX48 = 48
    PX64 = 64
    PX96 = 96
    PX128 = 128

ACTIVE_SIZE: Final[Size] = Size.PX96
PIXEL_PALETTE_BUDGET: Final[int] = 32

class ReviewState(str, Enum):
    REVIEW_REQUIRED = 'ReviewRequired'
    REJECTED = 'Rejected'
    APPROVED = 'Approved'

class Technique(str, Enum):
    INTENT = 'native2d.intent'
    PROPORTION = 'native2d.proportion'
    GESTURE = 'native2d.gesture'
    SILHOUETTE = 'native2d.silhouette'
    PALETTE = 'native2d.palette'
    BODY = 'native2d.body_apparel'
    FACE = 'native2d.face_hair'
    CLUSTER = 'native2d.cluster_outline'

class Color(str):
    __slots__ = ()

    def __new__(cls, value: str) -> 'Color':
        if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
            raise ValueError('Expected #RRGGBB')
        return super().__new__(cls, value.lower())

Ramp: TypeAlias = tuple[Color, Color, Color, Color, Color]

@dataclass(frozen=True, slots=True)
class Design:
    role: Role = Role.SCOUT
    hair_style: Hair = Hair.SWEPT
    expression: Expression = Expression.NEUTRAL
    heads: float = 3.55
    shoulder: float = .285
    skin: Color = Color('#d39770')
    hair: Color = Color('#65403f')
    cloth: Color = Color('#3e7775')
    trousers: Color = Color('#494558')
    leather: Color = Color('#86573d')
    accent: Color = Color('#d4a265')

    def __post_init__(self) -> None:
        if not isinstance(self.role, Role) or not isinstance(self.hair_style, Hair) or not isinstance(self.expression, Expression):
            raise TypeError('Use semantic enums')
        if type(self.heads) not in (int,float) or type(self.shoulder) not in (int,float) or not 3 <= self.heads <= 5 or not .20 <= self.shoulder <= .36:
            raise ValueError('Unsupported morphology')
        if not all(type(c) is Color for c in (self.skin,self.hair,self.cloth,self.trousers,self.leather,self.accent)):
            raise TypeError('Use Color values')

@dataclass(frozen=True, slots=True)
class Request:
    design: Design = Design()
    size: Size = Size.PX96
    cluster_cleanup: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.design, Design) or not isinstance(self.size, Size) or type(self.cluster_cleanup) is not bool:
            raise TypeError('Invalid generation request')
        if self.size is not ACTIVE_SIZE:
            raise ValueError('Only native 96 px authoring is active')

@dataclass(frozen=True, slots=True)
class Recipe:
    coat: Ramp
    hair: Ramp
    skin: Ramp
    scarf: Ramp
    pants: Ramp
    leather: Ramp
    cream: Ramp
    metal: Ramp
    gem: Ramp
    expression: Expression
    hair_style: Hair
    coverage: bool = False
    cluster_cleanup: bool = True

    def __post_init__(self) -> None:
        for ramp in (self.coat,self.hair,self.skin,self.scarf,self.pants,self.leather,self.cream,self.metal,self.gem):
            if type(ramp) is not tuple or len(ramp)!=5 or not all(type(c) is Color for c in ramp):
                raise TypeError('Invalid material ramp')
        if not isinstance(self.expression,Expression) or not isinstance(self.hair_style,Hair):
            raise TypeError('Invalid semantic recipe')
        if type(self.coverage) is not bool or type(self.cluster_cleanup) is not bool:
            raise TypeError('Invalid raster policy')
        if self.coverage:
            raise ValueError('Subpixel coverage is prohibited')

@dataclass(frozen=True, slots=True)
class ArtPlan:
    request: Request
    recipe: Recipe
    techniques: tuple[Technique, ...]
    candidates: tuple[Composition, ...]
    selected: int = 0
    guidance: tuple[Guidance, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.request,Request) or not isinstance(self.recipe,Recipe):
            raise TypeError('Invalid artistic plan')
        if not isinstance(self.techniques,tuple) or not all(isinstance(t,Technique) for t in self.techniques):
            raise TypeError('Expected semantic technique sequence')
        if type(self.candidates) is not tuple or not 1 <= len(self.candidates) <= 4 or not all(isinstance(c,Composition) for c in self.candidates):
            raise ValueError('Missing immutable compositions')
        if self.request.size is not ACTIVE_SIZE:
            raise ValueError('Active art must be authored at 96 px')
        if any(not (2 <= x < int(self.request.size)-2 and 2 <= y < int(self.request.size)-2) for c in self.candidates for p in c.patches for x,y in p.cells):
            raise ValueError('Pixel program exceeds native drawing bounds')
        if tuple(c.variant for c in self.candidates) != tuple(range(len(self.candidates))):
            raise ValueError('Candidate identities must be ordered and unique')
        if type(self.selected) is not int or not 0 <= self.selected < len(self.candidates):
            raise ValueError('Invalid candidate selection')
        if type(self.guidance) is not tuple or not all(isinstance(g, Guidance) for g in self.guidance):
            raise TypeError('Expected immutable artistic guidance')
        if len({g.rule for g in self.guidance}) != len(self.guidance):
            raise ValueError('Duplicate artistic guidance')
        if self.techniques != tuple(Technique):
            raise ValueError('Unsupported artistic operator sequence')
        if self.recipe.expression is not self.request.design.expression or self.recipe.hair_style is not self.request.design.hair_style or self.recipe.cluster_cleanup != self.request.cluster_cleanup:
            raise ValueError('Recipe contradicts request')

@dataclass(frozen=True, slots=True)
class Frame:
    """Immutable native pixels and semantic buffers, little-endian for u16."""
    size: Size
    rgba: bytes
    region: bytes
    material: bytes
    layer: bytes
    value: bytes
    protected: bytes
    instance: bytes

    def __post_init__(self) -> None:
        if not isinstance(self.size,Size):
            raise TypeError('Use native Size')
        n = int(self.size) ** 2
        for buf, length in ((self.rgba,4*n),(self.region,n),(self.material,n),(self.layer,2*n),(self.value,n),(self.protected,n),(self.instance,2*n)):
            if type(buf) is not bytes or len(buf) != length:
                raise ValueError('Invalid frame buffer')
        if any(a not in (0,255) for a in self.rgba[3::4]):
            raise ValueError('Pixel art requires binary alpha')
        if not any(self.rgba[3::4]):
            raise ValueError('Empty frame')
        width = int(self.size)
        alpha = self.rgba[3::4]
        if any(alpha[i] for i in range(n) if i < width or i >= n-width or i % width in (0,width-1)):
            raise ValueError('Clipped native frame')
        regions=frozenset(int(x) for x in Region)
        materials=frozenset(int(x) for x in Material)
        for i,a in enumerate(self.rgba[3::4]):
            if self.region[i] not in regions or self.material[i] not in materials:
                raise ValueError('Unknown semantic identifier')
            if (a and self.value[i] not in (0,1,2,3,4)) or (not a and self.value[i]!=255):
                raise ValueError('Invalid shade index')
            if bool(a) != bool(self.region[i]) or bool(a) != bool(self.material[i]) or bool(a) != bool(self.layer[2*i:2*i+2] != b'\0\0') or bool(a) != bool(self.instance[2*i:2*i+2] != b'\0\0'):
                raise ValueError('Semantic ownership mismatch')
            if self.protected[i] != int(self.region[i] in (Region.EYE,Region.BROW,Region.MOUTH,Region.NOSE)):
                raise ValueError('Invalid feature protection')

    @property
    def digest(self) -> str:
        return sha256(b'PGF-frame-v1\0' + int(self.size).to_bytes(2,'little') + self.rgba + self.region + self.material + self.layer + self.value + self.protected + self.instance).hexdigest()

@dataclass(frozen=True, slots=True)
class Artifact:
    plan: ArtPlan
    frame: Frame
    state: ReviewState = field(default=ReviewState.REVIEW_REQUIRED,init=False)
    exploration: tuple[CandidateRecord,...] = ()
    alternatives: tuple[Frame,...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.plan,ArtPlan) or not isinstance(self.frame,Frame):
            raise TypeError('Invalid artifact')
        if type(self.exploration) is not tuple or not all(isinstance(r,CandidateRecord) for r in self.exploration):
            raise TypeError('Invalid immutable exploration trace')
        if type(self.alternatives) is not tuple or not all(isinstance(f,Frame) and f.size is self.frame.size for f in self.alternatives):
            raise TypeError('Invalid immutable alternative frames')
        if tuple(r.digest for r in self.exploration) != tuple(f.digest for f in self.alternatives):
            raise ValueError('Alternative hashes do not match exploration trace')
        if self.exploration and tuple(r.index for r in self.exploration) != tuple(range(len(self.plan.candidates))):
            raise ValueError('Incomplete candidate trace')
        if self.exploration and not any(r.index==self.plan.selected and r.digest==self.frame.digest for r in self.exploration):
            raise ValueError('Selected frame not present in candidate trace')
        if self.plan.request.size is not self.frame.size:
            raise ValueError('Artifact size mismatch')
