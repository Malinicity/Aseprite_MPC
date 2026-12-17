"""Independent family-specific native QA, separate from PixelPremium."""
from dataclasses import dataclass
from enum import Enum
from .assets import NativeAsset, Family, View
from .model import PIXEL_PALETTE_BUDGET
from .pixel_review import components, inspect_pixels
from .semantics import Region as R

class AssetDefect(str, Enum):
    PALETTE = 'palette'
    MISSING_REGIONS = 'missing_regions'
    FRAGMENTATION = 'fragmentation'
    CHARACTER_FEATURES = 'character_features'

@dataclass(frozen=True, slots=True)
class AssetAssessment:
    findings: tuple[tuple[AssetDefect, int], ...]
    @property
    def passed(self) -> bool:
        return all(count==0 for _,count in self.findings)

def assess_asset(asset: NativeAsset) -> AssetAssessment:
    f=asset.frame
    visible={i for i,a in enumerate(f.rgba[3::4]) if a}
    colors={f.rgba[4*i:4*i+3] for i in visible}
    expected={
        Family.CHARACTER:(R.HEAD,R.EYE,R.HAND,R.TORSO,R.FOOT),
        Family.CREATURE:(R.HEAD,R.EYE,R.TORSO,R.TAIL,R.FOOT),
        Family.PROP:(R.PROP,),
        Family.FLORA:(R.TRUNK,R.FOLIAGE),
        Family.ARCHITECTURE:(R.STRUCTURE,R.ROOF,R.PROP),
        Family.TERRAIN:(R.GROUND,R.FOLIAGE),
        Family.ENVIRONMENT:(R.GROUND,R.STONE,R.WATER),
        Family.EFFECT:(R.EFFECT,),
    }[asset.spec.family]
    if asset.spec.family is Family.CHARACTER and asset.spec.view is View.BACK:
        expected=tuple(r for r in expected if r is not R.EYE)
    present=set(f.region)
    missing=sum(r not in present for r in expected)
    islands=components(visible,int(f.size),True)
    # Effects may contain explicitly disconnected particles.
    fragments=0 if asset.spec.family is Family.EFFECT else sum(len(part) for part in islands if len(part)<3)
    face=0
    if asset.spec.family is Family.CHARACTER:
        shown=asset.drawn_expression or asset.spec.design.expression
        inspection=inspect_pixels(f,shown,rear=asset.spec.view is View.BACK)
        face=inspection.defects
    return AssetAssessment(((AssetDefect.PALETTE,max(0,len(colors)-PIXEL_PALETTE_BUDGET)),
                            (AssetDefect.MISSING_REGIONS,missing),(AssetDefect.FRAGMENTATION,fragments),
                            (AssetDefect.CHARACTER_FEATURES,face)))
