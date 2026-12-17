"""Code-first native asset and presentation contracts, independent of adapters."""
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
from .art import Cell, PixelPatch
from .model import ACTIVE_SIZE, Design, Expression, Frame, Recipe

class Family(str, Enum):
    CHARACTER = 'character'
    CREATURE = 'creature'
    PROP = 'prop'
    FLORA = 'flora'
    ARCHITECTURE = 'architecture'
    TERRAIN = 'terrain'
    ENVIRONMENT = 'environment'
    EFFECT = 'effect'

class View(str, Enum):
    RIGHT = 'right'
    LEFT = 'left'
    FRONT = 'front'
    BACK = 'back'

class Motion(str, Enum):
    IDLE = 'idle'
    WALK = 'walk'
    PULSE = 'pulse'

@dataclass(frozen=True, slots=True)
class AssetSpec:
    family: Family
    seed: int = 0
    design: Design = Design()
    view: View = View.RIGHT
    def __post_init__(self) -> None:
        if not isinstance(self.family, Family) or not isinstance(self.design, Design):
            raise TypeError('Expected typed asset definition')
        if not isinstance(self.view, View):
            raise TypeError('Expected semantic view')
        if self.view is not View.RIGHT and self.family is not Family.CHARACTER and not (self.family is Family.CREATURE and self.view is View.LEFT):
            raise ValueError('View is not supported by this asset family')
        if type(self.seed) is not int or not 0 <= self.seed < 2**64:
            raise ValueError('Seed must be an unsigned 64-bit integer')
    def choice(self, channel: str, count: int) -> int:
        if not channel or type(count) is not int or count < 1:
            raise ValueError('Invalid seed channel')
        payload = self.seed.to_bytes(8, 'little') + self.family.value.encode() + b'\0' + channel.encode()
        return int.from_bytes(sha256(payload).digest()[:8], 'little') % count

@dataclass(frozen=True, slots=True)
class AssetProgram:
    spec: AssetSpec
    recipe: Recipe
    patches: tuple[PixelPatch, ...]
    def __post_init__(self) -> None:
        if not isinstance(self.spec, AssetSpec) or not isinstance(self.recipe, Recipe):
            raise TypeError('Invalid asset program')
        if type(self.patches) is not tuple or not self.patches or not all(isinstance(p, PixelPatch) for p in self.patches):
            raise ValueError('Expected nonempty native operations')
        if any(not 2 <= v < int(ACTIVE_SIZE)-2 for p in self.patches for c in p.cells for v in c):
            raise ValueError('Program exceeds native authoring bounds')

@dataclass(frozen=True, slots=True)
class NativeAsset:
    spec: AssetSpec
    frame: Frame
    # The expression the frame was actually drawn with, when it differs from the design's:
    # the blink pose of an idle, whose eyes are shut on purpose. None means the design's own.
    drawn_expression: Expression | None = None
    def __post_init__(self) -> None:
        if not isinstance(self.spec, AssetSpec) or not isinstance(self.frame, Frame) or self.frame.size is not ACTIVE_SIZE:
            raise ValueError('Invalid native asset')
        if self.drawn_expression is not None and not isinstance(self.drawn_expression, Expression):
            raise ValueError('Invalid drawn expression')

@dataclass(frozen=True, slots=True)
class Clip:
    motion: Motion
    frames: tuple[NativeAsset, ...]
    ticks_per_frame: int
    def __post_init__(self) -> None:
        if not isinstance(self.motion, Motion) or type(self.frames) is not tuple or not self.frames or not all(isinstance(a, NativeAsset) for a in self.frames):
            raise ValueError('Invalid motion clip')
        if any(a.spec != self.frames[0].spec for a in self.frames):
            raise ValueError('Motion changed persistent asset identity')
        if type(self.ticks_per_frame) is not int or self.ticks_per_frame <= 0:
            raise ValueError('Invalid logical timing')
    def at(self, tick: int) -> NativeAsset:
        if type(tick) is not int or tick < 0:
            raise ValueError('Invalid tick')
        return self.frames[(tick // self.ticks_per_frame) % len(self.frames)]

@dataclass(frozen=True, slots=True)
class Placement:
    asset: NativeAsset
    origin: Cell
    depth: int = 0
    def __post_init__(self) -> None:
        if not isinstance(self.asset, NativeAsset) or type(self.origin) is not tuple or len(self.origin) != 2 or any(type(v) is not int or v < 0 for v in self.origin) or type(self.depth) is not int:
            raise ValueError('Expected native placement and integer depth')

@dataclass(frozen=True, slots=True)
class Scene:
    width: int
    height: int
    placements: tuple[Placement, ...]
    def __post_init__(self) -> None:
        if any(type(v) is not int or not 1 <= v <= 2048 for v in (self.width, self.height)):
            raise ValueError('Scene exceeds native pixel budget')
        if type(self.placements) is not tuple or not self.placements or not all(isinstance(p, Placement) for p in self.placements):
            raise ValueError('Invalid scene contents')
        if any(p.origin[0]+int(p.asset.frame.size)>self.width or p.origin[1]+int(p.asset.frame.size)>self.height for p in self.placements):
            raise ValueError('Scene would clip an asset')

@dataclass(frozen=True, slots=True)
class Surface:
    width: int
    height: int
    rgba: bytes
    def __post_init__(self) -> None:
        if any(type(v) is not int or not 1 <= v <= 2048 for v in (self.width, self.height)) or type(self.rgba) is not bytes or len(self.rgba) != 4*self.width*self.height:
            raise ValueError('Invalid native surface')
        if any(a not in (0, 255) for a in self.rgba[3::4]):
            raise ValueError('Fractional coverage is prohibited')
    @property
    def digest(self) -> str:
        return sha256(b'PGF-surface-v1\0'+self.width.to_bytes(2,'little')+self.height.to_bytes(2,'little')+self.rgba).hexdigest()

@dataclass(frozen=True, slots=True)
class Bundle:
    assets: tuple[NativeAsset,...]
    clips: tuple[Clip,...]
    scene: Surface
    world_digest: str
    def __post_init__(self) -> None:
        if type(self.assets) is not tuple or not self.assets or not all(isinstance(a,NativeAsset) for a in self.assets):
            raise ValueError('Invalid production assets')
        if type(self.clips) is not tuple or not self.clips or not all(isinstance(c,Clip) for c in self.clips):
            raise ValueError('Invalid production clips')
        if not isinstance(self.scene,Surface) or type(self.world_digest) is not str or len(self.world_digest)!=64 or any(c not in '0123456789abcdef' for c in self.world_digest):
            raise ValueError('Invalid production scene evidence')
