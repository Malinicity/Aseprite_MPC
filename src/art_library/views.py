"""Native integer axial views, sharing character construction and facial operators."""
from dataclasses import replace
from pgf.domain.art import Cell, PixelPatch, Stage
from pgf.domain.assets import Motion, View
from pgf.domain.model import Design, Hair, Role
from pgf.domain.semantics import MaterialSlot as M, Region as R
from .craft import eye, mouth
from .intent import intention
from .pixel_grid import Pivots, animate_patches, blink_if_due, body, pivots, motion_pose
from .pixel_parts import EAR, HAIR_SWEPT, HAIR_CROP, HAIR_BOB, NOSE
from .pixel_tools import Grid, Stamp

# Frontal cranial rows preserve the two eye boxes and the central nose plane.
FRONT_SKULL = (
    '       222222222', '    223333333333322', '   23334444333333322',
    '  2334444433333333322', ' 233344443333333333322', ' 233333333333333333322',
    ' 233333333333333333322', ' 233333333333333333322', ' 233333333333333333322',
    ' 233333333333333333322', ' 233333333333333333322', ' 233333333333333333322',
    ' 233333333333333333322', ' 233344333333333333322', ' 233344333333333333322',
    '  2333333333333333322', '   23333333333333322', '    233333333333322',
)
FRONT_JAWS = {
    Role.SCOUT: ('     2333333333322','      23333333322','       22333322','         2222'),
    Role.ARTISAN: ('    23333333333322','     2333333333322','      2233333322','        222222'),
    Role.WARDEN: ('    23333333333322','    23333333333322','     223333333322','      2222222222'),
}


def mirror(patches: tuple[PixelPatch, ...]) -> tuple[PixelPatch, ...]:
    return tuple(replace(p,cells=tuple((95-x,y) for x,y in p.cells)) for p in patches)


def axial_pose(design: Design, motion: Motion | None, phase: int, rear: bool = False) -> Pivots:
    p = pivots(design,1)
    broad = round((design.shoulder-.24)*20)
    # Axial views re-anchor the same anatomical parts rather than rotating a raster.
    p = replace(p, shoulder_near=(37-broad,34), shoulder_far=(58+broad,34),
                elbow_near=(33-broad,46), elbow_far=(62+broad,46),
                wrist_near=(32-broad,57), wrist_far=(63+broad,57),
                hip_near=(43-broad,56), hip_far=(53+broad,56),
                knee_near=(42-broad,70), knee_far=(54+broad,70),
                ankle_near=(41-broad,83), ankle_far=(55+broad,83))
    return motion_pose(p,motion,phase,axial=True,rear=rear)


def axial_head(g: Grid, origin: Cell, design: Design, rear: bool) -> None:
    x,y=origin
    stage=Stage.IDENTITY
    skull=Stamp(FRONT_SKULL+FRONT_JAWS[design.role])
    g.stamp(skull,(x,y+3),R.HEAD,M.SKIN,stage)
    g.stamp(EAR,(x-1,y+14),R.EAR,M.SKIN,stage)
    g.stamp(EAR,(x+20,y+14),R.EAR,M.SKIN,stage,flip=True)
    hair={Hair.SWEPT:HAIR_SWEPT,Hair.CROP:HAIR_CROP,Hair.BOB:HAIR_BOB}[design.hair_style]
    if rear:
        # The nape remains visible. Back hair is a shaded volume, not a hidden face.
        rows=tuple(''.join(' ' if c==' ' else '3' if c in '34' else '2' if c=='2' else '1' for c in row) for row in FRONT_SKULL[:16])
        g.stamp(Stamp(rows),(x,y+3),R.HAIR,M.HAIR,stage)
        g.stamp(hair,origin,R.HAIR,M.HAIR,stage)
        return
    g.stamp(hair,origin,R.HAIR,M.HAIR,stage)
    for ox in (7,15):
        g.marks(tuple((x+ox+i,y+11) for i in range(5)),R.BROW,M.HAIR,0,(R.HEAD,))
        eye(g,(x+ox,y+13),5,design.expression)
    g.stamp(NOSE,(x+11,y+16),R.NOSE,M.SKIN,stage,within=(R.HEAD,))
    mouth(g,(x+10,y+20),design.expression)


def axial_character(design: Design, view: View, motion: Motion | None, phase: int) -> tuple[PixelPatch, ...]:
    if view not in (View.FRONT,View.BACK):
        raise ValueError('Expected axial character view')
    g=Grid()
    rear=view is View.BACK
    p=axial_pose(design,motion,phase,rear)
    body(g,p,intention(design,1),rear=rear)
    axial_head(g,p.head,blink_if_due(design,motion,phase),rear)
    return animate_patches(g.operations,motion,phase)
