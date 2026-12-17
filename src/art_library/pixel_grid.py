"""Native pixel character composition: semantic parts on integer pivots."""
from dataclasses import dataclass, replace
from math import hypot
from pgf.domain.art import Cell, Composition, Costume, Intent, Stage
from pgf.domain.assets import Motion
from pgf.domain.model import Design, Expression, Hair, Role
from pgf.domain.semantics import MaterialSlot as M, Region as R
from .geometry import bend_joint
from .craft import eye, mouth
from .pixel_tools import Grid, Stamp, line, rectangle, combine_selection, SelectionMode, brush
from .pixel_parts import (SKULL, JAW_SCOUT, JAW_ARTISAN, JAW_WARDEN, CHEEK, NOSE,
    HAIR_BACK, HAIR_SWEPT, HAIR_CROP, HAIR_BOB, EAR, HAND, FIST, HAND_OPEN, HAND_GRIP, HAND_GUARD, HAND_FAR_GUARD, BOOT,
    COLLAR, ARMOR, APRON, BELT, COAT_TAIL, PAULDRON, BUCKLE, SATCHEL, EYES,
    TUNIC, WORK_COAT, CUIRASS, CAPE, TABARD, BRACER, GREAVE)

@dataclass(frozen=True, slots=True)
class Pivots:
    head: Cell
    shoulder_near: Cell
    shoulder_far: Cell
    elbow_near: Cell
    elbow_far: Cell
    wrist_near: Cell
    wrist_far: Cell
    hip_near: Cell
    hip_far: Cell
    knee_near: Cell
    knee_far: Cell
    ankle_near: Cell
    ankle_far: Cell


def pivots(design: Design, variant: int) -> Pivots:
    """Discrete pose parameters; variation changes contact points, never feature sampling."""
    shift = variant - 1
    broad = round((design.shoulder - .24) * 20)
    head_y = 7 + round((design.heads - 3.35) * 2)
    if design.role is Role.ARTISAN:
        near_wrist, far_wrist = (40 + shift, 54), (54 - shift, 51)
    elif design.role is Role.WARDEN:
        near_wrist, far_wrist = (31 - broad + shift, 59), (66 + broad - shift, 58)
    else:
        near_wrist, far_wrist = (33 + shift, 58), (58 - shift, 49)
    sn, sf = (37 - broad, 34), (55 + broad, 35)
    hn, hf = (42 - broad, 56), (53 + broad, 56)
    if design.role is Role.WARDEN:
        an, af = (38 - shift - broad, 84), (59 + shift + broad, 82)
    elif design.role is Role.ARTISAN:
        an, af = (42 - shift - broad, 84), (56 + shift + broad, 81)
    else:
        an, af = (40 - shift - broad, 84), (57 + shift + broad, 80)
    def joint(start: Cell, end: Cell, first: float, second: float, side: float) -> Cell:
        x, y = bend_joint(start, end, first, second, side)
        return round(x), round(y)
    def support(start: Cell, end: Cell, slack: float, side: float) -> Cell:
        length = hypot(end[0] - start[0], end[1] - start[1])
        return joint(start, end, length * .49 + slack, length * .51 + slack, side)
    return Pivots((36 + shift, head_y), sn, sf,
                  joint(sn, near_wrist, 13., 14., 1.), joint(sf, far_wrist, 13., 14., -1.), near_wrist, far_wrist,
                  hn, hf, support(hn, an, .04, 1.), support(hf, af, .18, 1.), an, af)


def face(grid: Grid, origin: Cell, design: Design) -> None:
    x, y = origin
    stage = Stage.IDENTITY
    grid.stamp(HAIR_BACK, (x, y), R.HAIR, M.HAIR, stage)
    jaw = {Role.SCOUT: JAW_SCOUT, Role.ARTISAN: JAW_ARTISAN, Role.WARDEN: JAW_WARDEN}[design.role]
    grid.stamp(Stamp(SKULL.rows + jaw), (x + 2, y + 3), R.HEAD, M.SKIN, stage)
    grid.stamp(CHEEK, (x + 6, y + 16), R.HEAD, M.SKIN, stage, within=(R.HEAD,))
    grid.stamp(EAR, (x + 3, y + 14), R.EAR, M.SKIN, stage)
    hair = {Hair.SWEPT: HAIR_SWEPT, Hair.CROP: HAIR_CROP, Hair.BOB: HAIR_BOB}[design.hair_style]
    reserved: frozenset[Cell] = frozenset()
    for ox, width in EYES:
        reserved = combine_selection(reserved, rectangle((x + ox, y + 10), (x + ox + width - 1, y + 15)), SelectionMode.ADD)
    if reserved.intersection(cell for cell, _ in hair.cells(origin)):
        raise ValueError('Hair intrudes into reserved eye boxes')
    grid.stamp(hair, origin, R.HAIR, M.HAIR, stage)
    stern = design.expression is Expression.STERN
    smile = design.expression is Expression.SMILE
    for ox, width in EYES:
        brow = tuple((x + ox + i, y + 10 + int((stern and i >= width - 2) or (smile and i == 0))) for i in range(width))
        grid.marks(brow, R.BROW, M.HAIR, 0, (R.HEAD,))
        eye(grid, (x + ox, y + 13), width, design.expression)
    grid.stamp(NOSE, (x + 18, y + 16), R.NOSE, M.SKIN, stage, within=(R.HEAD,))
    mouth(grid, (x + 14, y + 19), design.expression)


def body(grid: Grid, p: Pivots, intent: Intent, rear: bool = False) -> None:
    armored = intent.costume is Costume.GUARD
    glove = M.LEATHER if armored else M.SKIN
    if intent.costume is Costume.TRAVEL:
        grid.stamp(CAPE, (30, 34), R.TRIM, M.SCARF, Stage.APPAREL)
    for near, hip, knee, ankle, region in ((False, p.hip_far, p.knee_far, p.ankle_far, R.FAR_LEG), (True, p.hip_near, p.knee_near, p.ankle_near, R.NEAR_LEG)):
        grid.limb(hip, knee, (9, 8), region, M.PANTS, near)
        grid.limb(knee, ankle, (8, 6), region, M.PANTS, near)
        if armored:
            grid.stamp(GREAVE, (ankle[0] - 3, ankle[1] - 10), region, M.METAL)
        grid.stamp(BOOT, (ankle[0] - 4, ankle[1] - 1), R.FOOT, M.LEATHER)
    grid.limb(p.shoulder_far, p.elbow_far, (9, 7), R.FAR_ARM, M.COAT, False)
    grid.limb(p.elbow_far, p.wrist_far, (6, 5), R.FAR_ARM, glove, False)
    grid.limb((48, 27), (48, 35), (8, 9), R.NECK, M.SKIN, True)
    torso = {Costume.TRAVEL: TUNIC, Costume.WORKSHOP: WORK_COAT, Costume.GUARD: CUIRASS}[intent.costume]
    grid.stamp(torso, (38 if not armored else 36, 32), R.TORSO, M.METAL if armored else M.COAT)
    if intent.costume is Costume.TRAVEL:
        grid.stamp(COAT_TAIL, (37, 53), R.TRIM, M.COAT, Stage.APPAREL)
    if rear:
        if intent.costume is Costume.TRAVEL:
            grid.stamp(Stamp(('   2333333222','  233333332221',' 23333333222221','2333333322222221','2333333322222221','2333333222222221','2333333222222221','2333332222222221','2333332222222221','2333322222222221','2333322222222221','2333222222222221','2333222222222221','2332222222222221','232222222222221',' 1222222222221')), (40,34), R.TRIM, M.SCARF, Stage.APPAREL)
        elif armored:
            grid.stamp(Stamp(('  23333333322',' 2334443333221','233333333333221','233333333332221',' 2333333333221','  23333333321','   233333322','    2222222')), (40,35), R.TORSO, M.METAL, Stage.APPAREL)
            grid.stamp(Stamp((' 23333332221',' 23333332221',' 23333332221','  222222222','  222222222','  222222222')), (42,48), R.TORSO, M.METAL, Stage.APPAREL)
            grid.stamp(PAULDRON, (p.shoulder_far[0] - 3, p.shoulder_far[1] - 2), R.FAR_ARM, M.METAL)
        else:
            grid.marks(line((46,37),(46,52)), R.TORSO, M.COAT, 1, (R.TORSO,), Stage.APPAREL)
    else:
        grid.stamp(COLLAR, (43, 32), R.CHEST, M.SCARF if not armored else M.METAL, Stage.APPAREL)
    if armored and not rear:
        grid.stamp(TABARD, (44, 46), R.TRIM, M.COAT, Stage.APPAREL)
        grid.stamp(ARMOR, (40, 38), R.CHEST, M.METAL, Stage.APPAREL)
        grid.stamp(PAULDRON, (p.shoulder_far[0] - 3, p.shoulder_far[1] - 2), R.FAR_ARM, M.METAL)
    elif not rear and intent.costume is Costume.WORKSHOP:
        grid.stamp(APRON, (43, 40), R.TRIM, M.LEATHER, Stage.APPAREL)
    elif not rear:
        grid.stamp(Stamp(('  33', '  332', ' 332', ' 332', '332', '332', '32', '32')), (44, 39), R.TRIM, M.SCARF, Stage.APPAREL)
        grid.shaded(brush(line((47, 39), (44, 45)), Stamp(('4',))), R.TRIM, M.SCARF, Stage.APPAREL)
    grid.stamp(BELT, (40, 53), R.PELVIS, M.LEATHER, Stage.APPAREL)
    if not rear:
        grid.stamp(BUCKLE, (49, 53), R.TRIM, M.METAL, Stage.APPAREL)
    if intent.costume is Costume.TRAVEL:
        grid.stamp(SATCHEL, (51, 54), R.TRIM, M.LEATHER, Stage.APPAREL)
    far_hand = {Costume.TRAVEL: FIST, Costume.WORKSHOP: HAND_GRIP, Costume.GUARD: HAND_FAR_GUARD}[intent.costume]
    grid.stamp(far_hand, (p.wrist_far[0] - 2, p.wrist_far[1] - 1), R.HAND, glove, flip=True)
    grid.limb(p.shoulder_near, p.elbow_near, (10, 7), R.NEAR_ARM, M.COAT, True)
    grid.limb(p.elbow_near, p.wrist_near, (7, 5), R.NEAR_ARM, glove, True)
    if armored:
        grid.stamp(PAULDRON, (p.shoulder_near[0] - 7, p.shoulder_near[1] - 2), R.NEAR_ARM, M.METAL)
        grid.stamp(BRACER, (p.wrist_near[0] - 3, p.wrist_near[1] - 7), R.NEAR_ARM, M.METAL)
    near_hand = {Costume.TRAVEL: HAND, Costume.WORKSHOP: HAND_OPEN, Costume.GUARD: HAND_GUARD}[intent.costume]
    grid.stamp(near_hand, (p.wrist_near[0] - 2, p.wrist_near[1] - 1), R.HAND, glove, turn=3 if intent.costume is Costume.WORKSHOP else 0)


def motion_pose(p: Pivots, motion: Motion | None, phase: int) -> Pivots:
    if motion is None:
        return p
    if type(phase) is not int or not 0 <= phase < 8:
        raise ValueError('Expected one of eight logical motion phases')
    if motion is Motion.IDLE:
        bob = (0, 0, -1, -1, -1, 0, 0, 0)[phase]
        return replace(p, head=(p.head[0], p.head[1]+bob))
    if motion is not Motion.WALK:
        raise ValueError('Unsupported anatomical motion')
    stride = (0, 3, 5, 3, 0, -3, -5, -3)[phase]
    lift_near = (0, 2, 4, 2, 0, 0, 0, 0)[phase]
    lift_far = (0, 0, 0, 0, 0, 2, 4, 2)[phase]
    def move(cell: Cell, dx: int, dy: int) -> Cell:
        return (cell[0]+dx, cell[1]+dy)
    return replace(p, ankle_near=move(p.ankle_near, stride, -lift_near),
                   ankle_far=move(p.ankle_far, -stride, -lift_far),
                   knee_near=move(p.knee_near, stride//2, -lift_near//2),
                   knee_far=move(p.knee_far, -stride//2, -lift_far//2),
                   wrist_near=move(p.wrist_near, -stride//2, 0),
                   wrist_far=move(p.wrist_far, stride//2, 0),
                   elbow_near=move(p.elbow_near, -stride//3, 0),
                   elbow_far=move(p.elbow_far, stride//3, 0))


def compose_grid(design: Design, intent: Intent, variant: int, motion: Motion | None = None, phase: int = 0) -> Composition:
    grid = Grid()
    pose = motion_pose(pivots(design, variant), motion, phase)
    body(grid, pose, intent)
    face(grid, pose.head, design)
    return Composition(intent, grid.operations, variant)
