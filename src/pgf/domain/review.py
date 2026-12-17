"""Read-only diagnostics, independent of artistic generation and rasterization."""
from dataclasses import dataclass
from enum import Enum
from .model import Frame, ArtPlan, PIXEL_PALETTE_BUDGET
from .semantics import Region
from .advisory import observe
from .guidance import Observation
from .pixel_review import components, inspect_pixels, neighbors, orphan_neighbors

class Defect(Enum):
    FACIAL_VISIBILITY = 'facial_visibility'
    DISCONNECTED_MASS = 'disconnected_mass'
    ORPHAN_CLUSTER = 'orphan_cluster'
    PALETTE_BUDGET = 'palette_budget'
    FOCAL_CONTRAST = 'focal_contrast'
    HAND_READABILITY = 'hand_readability'
    FEATURE_OCCLUSION = 'feature_occlusion'
    CONTOUR_TOPOLOGY = 'contour_topology'

@dataclass(frozen=True, slots=True)
class Finding:
    category: Defect
    count: int
    correction: str

@dataclass(frozen=True, slots=True)
class Assessment:
    findings: tuple[Finding, ...]
    score: int
    observations: tuple[Observation, ...] = ()


def assess(plan: ArtPlan, frame: Frame) -> Assessment:
    n=int(frame.size); regions=frame.region; alpha=frame.rgba[3::4]
    occupied={i for i,a in enumerate(alpha) if a}
    sizes=tuple(map(len,components(occupied,n)))
    disconnected=sum(sizes)-max(sizes)
    missing=sum(1 for r in (Region.EYE,Region.MOUTH,Region.HEAD) if r not in regions)
    inspection=inspect_pixels(frame,plan.request.design.expression,plan.candidates[plan.selected].patches)
    missing += inspection.face
    extra=(Finding(Defect.HAND_READABILITY,inspection.hands,'Restore separate hand silhouettes and shade clusters'),Finding(Defect.FEATURE_OCCLUSION,inspection.occlusion,'Restore exact reserved feature cells'),Finding(Defect.CONTOUR_TOPOLOGY,inspection.contour,'Repair pre-outline connectivity, holes and spikes'))
    extra_score=1000*(inspection.hands+inspection.occlusion+inspection.contour)
    orphans=sum(bool(orphan_neighbors(i,n,regions,frame.protected,frame.instance,frame.rgba)) for i in occupied)
    colors={frame.rgba[4*i:4*i+3] for i in occupied}
    budget=PIXEL_PALETTE_BUDGET
    focal=plan.candidates[plan.selected].intent.focal
    focal_pixels=sum(1 for r in regions if r==focal)
    def luminance(i: int) -> float:
        r,g,b=frame.rgba[4*i:4*i+3]
        return (.2126*r+.7152*g+.0722*b)/255
    focal_edges: list[float]=[]; other_edges: list[float]=[]
    for i in occupied:
        if regions[i]==Region.OUTLINE: continue
        for j in neighbors(i,n):
            if j<=i or not alpha[j] or regions[j]==Region.OUTLINE: continue
            delta=abs(luminance(i)-luminance(j))
            if delta<.03: continue
            if regions[i]==focal or regions[j]==focal or (focal is Region.HEAD and (frame.protected[i] or frame.protected[j])):
                focal_edges.append(delta)
            else: other_edges.append(delta)
    contrast_deficit=int(not focal_pixels or not focal_edges or (bool(other_edges) and max(focal_edges)<max(other_edges)*.55))
    findings=(Finding(Defect.FACIAL_VISIBILITY,missing,'Revise face and hair visibility'),Finding(Defect.DISCONNECTED_MASS,disconnected,'Revise connectivity and attachment'),Finding(Defect.ORPHAN_CLUSTER,orphans,'Merge compatible shade clusters'),Finding(Defect.PALETTE_BUDGET,max(0,len(colors)-budget),'Reduce palette without destroying material identity'),Finding(Defect.FOCAL_CONTRAST,contrast_deficit,'Restore intended focal region'),*extra)
    observations=observe(plan,frame,disconnected,orphans)
    return Assessment(findings,missing*1000+disconnected*20+orphans*2+max(0,len(colors)-budget)*3+contrast_deficit*100+extra_score,observations)
