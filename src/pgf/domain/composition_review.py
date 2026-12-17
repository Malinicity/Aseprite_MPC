"""Read-only native composition evidence, not an aesthetic pass/fail score."""
from dataclasses import dataclass
from .model import Frame
from .semantics import Region


@dataclass(frozen=True, slots=True)
class CompositionStudy:
    support_offset: float
    core_center_x: float
    support_left_x: int
    support_right_x: int
    face_highlight_share: float
    body_highlight_share: float


def measure_composition(frame: Frame) -> CompositionStudy:
    """Measure projected support and distribution of high values in the native image."""
    size = int(frame.size)
    core = tuple(i % size for i, r in enumerate(frame.region) if r in (Region.HEAD, Region.NECK, Region.TORSO, Region.PELVIS, Region.CHEST))
    feet = tuple(i % size for i, r in enumerate(frame.region) if r == Region.FOOT)
    if not core or not feet:
        raise ValueError('Composition study requires a torso and visible foot support')
    center = sum(core) / len(core)
    left, right = min(feet), max(feet)
    face = (Region.HEAD, Region.EAR, Region.EYE, Region.NOSE, Region.MOUTH, Region.BROW, Region.HAIR)
    face_cells = tuple(i for i, r in enumerate(frame.region) if r in face)
    body_cells = tuple(i for i, r in enumerate(frame.region) if r != Region.NONE and r != Region.OUTLINE and r not in face)
    def share(cells: tuple[int, ...]) -> float:
        return sum(frame.value[i] == 4 for i in cells) / max(1, len(cells))
    return CompositionStudy(max(0., left - center, center - right), center, left, right, share(face_cells), share(body_cells))
