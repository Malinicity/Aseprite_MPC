"""Discrete cross-sections: material-specific lighting and anatomical taper."""
from pgf.domain.semantics import MaterialSlot as M, Shade


def cross_width(start: int, end: int, step: int, steps: int) -> int:
    """Joint widths with a one-cell muscle belly, not a uniform tube."""
    base = start + ((end - start) * step + steps // 2) // steps
    return base + int(start >= 7 and steps // 4 <= step <= steps // 2 and step > 0)


def cross_value(index: int, width: int, material: M, near: bool) -> Shade:
    """Upper-left light: softer skin, broad cloth planes, sharp metal transitions."""
    if index == width - 1:
        return 1
    if not near:
        return 2 if index < width // 2 else 1
    if material is M.METAL:
        return 4 if index == 1 else 3 if index < width // 2 else 1
    if material is M.SKIN:
        return 3 if 0 < index <= width // 2 else 2
    if material is M.LEATHER:
        return 3 if index == 1 else 2
    return 3 if index < max(2, width // 3) else 2
