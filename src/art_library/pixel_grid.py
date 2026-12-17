"""Native pixel character composition: semantic parts on integer pivots."""
from dataclasses import dataclass, replace
from math import hypot
from pgf.domain.art import Cell, Composition, Costume, Intent, PixelPatch, Stage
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


# A walk is eight distinct poses, and the planted foot slides back under the body while
# the other swings through, which is what makes a step read as a step and not as a march.
#
#   phase  0        1      2        3      4        5      6        7
#          contact  down   passing  up     contact  down   passing  up
#          (near    (near  (feet    (far   (far     (far   (feet    (near
#          forward) slides) cross)  reaches) forward) slides) cross) reaches)
#
# The old table was symmetric about its midpoint (phases 0 and 4, 1 and 3, 5 and 7 drew the
# same pixels), so an eight-frame walk held four poses, and the foot in the air was the
# one furthest forward: it stepped out and back instead of stepping through.
WALK_STRIDE = (5, 3, 0, -3, -5, -3, 0, 3)
WALK_LIFT_NEAR = (0, 0, 0, 0, 0, 2, 4, 2)
WALK_LIFT_FAR = (0, 2, 4, 2, 0, 0, 0, 0)
# The body is lowest as the weight lands and highest as the legs pass. Only ever pushed
# down, so the torso overlaps the hips and never opens a gap above them.
WALK_BOB = (1, 2, 1, 0, 1, 2, 1, 0)
# Breathing: the head rises first and the arms follow a beat later, then both settle
# below rest, so eight phases are eight different pixel layouts. Phase 4 is a blink.
IDLE_HEAD = (0, -1, -1, 0, 0, 1, 1, 0)
IDLE_ARMS = (0, 0, -1, -1, 0, 0, 1, 1)
IDLE_BLINK_PHASE = 4

HEAD_GROUP = frozenset({R.HEAD, R.HAIR, R.EYE, R.BROW, R.NOSE, R.MOUTH, R.EAR, R.NECK})
ARM_GROUP = frozenset({R.FAR_ARM, R.NEAR_ARM, R.HAND})
LEG_GROUP = frozenset({R.FAR_LEG, R.NEAR_LEG, R.FOOT})


def _round_joint(start: Cell, end: Cell, first: float, second: float, side: float) -> Cell:
    x, y = bend_joint(start, end, first, second, side)
    return round(x), round(y)


def _round_support(start: Cell, end: Cell, slack: float, side: float) -> Cell:
    length = hypot(end[0] - start[0], end[1] - start[1])
    return _round_joint(start, end, length * .49 + slack, length * .51 + slack, side)


def motion_pose(p: Pivots, motion: Motion | None, phase: int, *, axial: bool = False,
                rear: bool = False) -> Pivots:
    """Joint positions for one phase of a motion; `axial` is the front and back views.

    Idle moves no joint: it is a breath, applied to the drawn parts by `animate_patches`.
    """
    if motion is None:
        return p
    if type(phase) is not int or not 0 <= phase < 8:
        raise ValueError('Expected one of eight logical motion phases')
    if motion is Motion.IDLE:
        return p
    if motion is not Motion.WALK:
        raise ValueError('Unsupported anatomical motion')
    stride = WALK_STRIDE[phase]
    lift_near, lift_far = WALK_LIFT_NEAR[phase], WALK_LIFT_FAR[phase]
    if axial:
        # Seen from the front a step is toward the viewer (down the screen), seen from the
        # back it is away (up the screen). Spreading the feet sideways is a waddle.
        depth = (-1 if rear else 1) * round(stride * .6)
        ankle_near = (p.ankle_near[0], p.ankle_near[1] + depth - lift_near)
        ankle_far = (p.ankle_far[0], p.ankle_far[1] - depth - lift_far)
        knee_near = (p.knee_near[0], (p.hip_near[1] + ankle_near[1]) // 2)
        knee_far = (p.knee_far[0], (p.hip_far[1] + ankle_far[1]) // 2)
        swing = (-1 if rear else 1) * round(stride * .5)
        wrist_near = (p.wrist_near[0], p.wrist_near[1] - swing)
        wrist_far = (p.wrist_far[0], p.wrist_far[1] + swing)
        elbow_near = (p.elbow_near[0], p.elbow_near[1] - swing // 2)
        elbow_far = (p.elbow_far[0], p.elbow_far[1] + swing // 2)
    else:
        ankle_near = (p.ankle_near[0] + stride, p.ankle_near[1] - lift_near)
        ankle_far = (p.ankle_far[0] - stride, p.ankle_far[1] - lift_far)
        # A lifted leg folds at the knee, so the slack grows with the lift.
        knee_near = _round_support(p.hip_near, ankle_near, .04 + lift_near * .8, 1.)
        knee_far = _round_support(p.hip_far, ankle_far, .18 + lift_far * .8, 1.)
        # The arms hang and swing against the legs. The standing pose has the far hand on
        # its hip, which is a pose to hold and not one to walk in.
        reach = round(stride * .7)
        drop = round(abs(stride) * .2)
        wrist_near = (p.shoulder_near[0] + 1 - reach, 57 - drop)
        wrist_far = (p.shoulder_far[0] - 1 + reach, 57 - drop)
        # Segments sized to the actual reach: the standing pose's 13+14 px segments are
        # longer than a hanging arm and fold the elbow out into a hand on the hip.
        elbow_near = _round_support(p.shoulder_near, wrist_near, .3, 1.)
        elbow_far = _round_support(p.shoulder_far, wrist_far, .3, -1.)
    return replace(p, ankle_near=ankle_near, ankle_far=ankle_far, knee_near=knee_near,
                   knee_far=knee_far, wrist_near=wrist_near, wrist_far=wrist_far,
                   elbow_near=elbow_near, elbow_far=elbow_far)


def _shifted(patches: tuple[PixelPatch, ...], dy: int, regions: frozenset[R] | None = None,
             skip: frozenset[R] = frozenset()) -> tuple[PixelPatch, ...]:
    """The same patches with the chosen regions moved `dy` rows, in their original order."""
    if not dy:
        return patches
    return tuple(
        p if (regions is not None and p.region not in regions) or p.region in skip
        else replace(p, cells=tuple((x, y + dy) for x, y in p.cells))
        for p in patches)


def animate_patches(patches: tuple[PixelPatch, ...], motion: Motion | None,
                    phase: int) -> tuple[PixelPatch, ...]:
    """Whole-body motion that no single joint carries: the walk bob and the breath."""
    if motion is Motion.WALK:
        return _shifted(patches, WALK_BOB[phase], skip=LEG_GROUP)
    if motion is Motion.IDLE:
        return _shifted(_shifted(patches, IDLE_HEAD[phase], HEAD_GROUP), IDLE_ARMS[phase], ARM_GROUP)
    return patches


def blink_if_due(design: Design, motion: Motion | None, phase: int) -> Design:
    """The idle blinks on one phase; every other pose keeps the character's own expression."""
    if motion is Motion.IDLE and phase == IDLE_BLINK_PHASE:
        return replace(design, expression=Expression.BLINK)
    return design


def compose_grid(design: Design, intent: Intent, variant: int, motion: Motion | None = None, phase: int = 0) -> Composition:
    grid = Grid()
    pose = motion_pose(pivots(design, variant), motion, phase)
    body(grid, pose, intent)
    face(grid, pose.head, blink_if_due(design, motion, phase))
    return Composition(intent, animate_patches(grid.operations, motion, phase), variant)
