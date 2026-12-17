"""Read-only artistic measurements. They do not determine aesthetic acceptance."""
from .guidance import Metric, Observation
from .model import ArtPlan, Frame
from .semantics import Region


def _linear(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def _negative_space(frame: Frame) -> float:
    """Background cells between visible left/right leg spans on shared rows."""
    n = int(frame.size)
    empty = total = 0
    for y in range(n):
        start = y * n
        row = frame.region[start:start+n]
        near = tuple(x for x, r in enumerate(row) if r == Region.NEAR_LEG)
        far = tuple(x for x, r in enumerate(row) if r == Region.FAR_LEG)
        if not near or not far:
            continue
        lo, hi = min(near[0], far[0]), max(near[-1], far[-1])
        total += hi - lo + 1
        empty += row[lo:hi+1].count(Region.NONE)
    return empty / total if total else 0.0


def observe(plan: ArtPlan, frame: Frame, disconnected: int, orphans: int) -> tuple[Observation, ...]:
    if not plan.guidance:
        return ()
    regions = frame.region
    occupied = sum(1 for r in regions if r)
    cranial = (Region.HEAD, Region.EAR, Region.EYE, Region.BROW, Region.NOSE, Region.MOUTH)
    face = sum(regions.count(r) for r in cranial)
    head = face + regions.count(Region.HAIR)
    colors = {tuple(frame.rgba[4*i:4*i+3]) for i, r in enumerate(regions) if r}
    luminances = tuple(.2126*_linear(rgb[0]) + .7152*_linear(rgb[1]) + .0722*_linear(rgb[2]) for rgb in colors)
    values: dict[Metric, float] = {
        Metric.EYE_PIXELS: regions.count(Region.EYE),
        Metric.MOUTH_PIXELS: regions.count(Region.MOUTH),
        Metric.BROW_PIXELS: regions.count(Region.BROW),
        Metric.FACE_SHARE: face / head if head else 0.,
        Metric.HAND_PIXELS: regions.count(Region.HAND),
        Metric.FOOT_PIXELS: regions.count(Region.FOOT),
        Metric.NEGATIVE_SPACE: _negative_space(frame),
        Metric.PALETTE_COUNT: len(colors),
        Metric.OUTLINE_SHARE: regions.count(Region.OUTLINE) / occupied,
        Metric.TRIM_SHARE: regions.count(Region.TRIM) / occupied,
        Metric.VALUE_RANGE: max(luminances) - min(luminances),
        Metric.DISCONNECTED_PIXELS: disconnected,
        Metric.ORPHAN_PIXELS: orphans,
    }
    return tuple(Observation(item, values[item.metric]) for item in plan.guidance)
