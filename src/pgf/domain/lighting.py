"""Discrete palette-index illumination. No alpha, blur or subpixel geometry."""
from dataclasses import dataclass
from .art import Cell, PixelPatch
from .assets import AssetProgram
from .semantics import Region, Shade

@dataclass(frozen=True, slots=True)
class Light:
    origin: Cell
    radius: int
    strength: int
    def __post_init__(self) -> None:
        if type(self.origin) is not tuple or len(self.origin)!=2 or any(type(v) is not int or not 0<=v<96 for v in self.origin) or type(self.radius) is not int or not 1<=self.radius<=96 or type(self.strength) is not int or not 1<=self.strength<=2:
            raise ValueError('Invalid native light')

def illuminate(program: AssetProgram,light: Light) -> AssetProgram:
    """Shift existing authored shade indices in local Manhattan light bands."""
    patches: list[PixelPatch]=[]
    tones: tuple[Shade,...]=(0,1,2,3,4)
    for patch in program.patches:
        if patch.region in (Region.EYE,Region.BROW,Region.NOSE,Region.MOUTH,Region.OUTLINE):
            patches.append(patch)
            continue
        groups: dict[Shade,list[Cell]]={}
        for x,y in patch.cells:
            distance=abs(x-light.origin[0])+abs(y-light.origin[1])
            gain=max(0,light.strength-distance*light.strength//light.radius) if distance<light.radius else 0
            shade=tones[min(4,patch.shade+gain)]
            groups.setdefault(shade,[]).append((x,y))
        for tone,cells in groups.items():
            patches.append(PixelPatch(patch.region,patch.material,tone,tuple(cells),patch.stage,patch.within))
    return AssetProgram(program.spec,program.recipe,tuple(patches))
