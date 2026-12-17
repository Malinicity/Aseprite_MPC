"""Read-only structural lint for 96 px art; never an aesthetic certification."""
from dataclasses import dataclass
from .art import PixelPatch
from .model import Expression, Frame
from .semantics import Region, Material


def neighbors(index: int, size: int, diagonal: bool = False) -> tuple[int, ...]:
    x, y = index % size, index // size
    return tuple((y + dy) * size + x + dx for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                 if (dx or dy) and (diagonal or abs(dx) + abs(dy) == 1)
                 and 0 <= x + dx < size and 0 <= y + dy < size)


def components(pixels: set[int], size: int, diagonal: bool = False) -> tuple[frozenset[int], ...]:
    remaining = pixels.copy()
    groups: list[frozenset[int]] = []
    while remaining:
        seed = remaining.pop()
        component = {seed}
        pending = [seed]
        while pending:
            for cell in neighbors(pending.pop(), size, diagonal):
                if cell in remaining:
                    remaining.remove(cell)
                    component.add(cell)
                    pending.append(cell)
        groups.append(frozenset(component))
    return tuple(groups)


def dimensions(cells: frozenset[int], size: int) -> tuple[int, int]:
    xs = tuple(i % size for i in cells)
    ys = tuple(i // size for i in cells)
    return max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


@dataclass(frozen=True, slots=True)
class PixelInspection:
    face: int
    hands: int
    occlusion: int
    contour: int

    @property
    def defects(self) -> int:
        return self.face + self.hands + self.occlusion + self.contour


def inspect_pixels(frame: Frame, expression: Expression, operations: tuple[PixelPatch, ...] = (), rear: bool = False) -> PixelInspection:
    size = int(frame.size)
    regions = frame.region
    def groups(region: Region, diagonal: bool = True) -> tuple[frozenset[int], ...]:
        return components({i for i, r in enumerate(regions) if r == region}, size, diagonal)
    eyes = groups(Region.EYE, False)
    face = abs(len(eyes) - 2)
    for eye in eyes:
        width, height = dimensions(eye, size)
        dark = any(frame.material[i] == Material.INK and frame.value[i] <= 1 for i in eye)
        light = any(frame.material[i] == Material.CLOTH and frame.value[i] == 4 for i in eye)
        if expression is Expression.BLINK:
            face += int(width < 3 or height != 1 or not dark or light)
        else:
            face += int(width < 3 or height < 3 or len(eye) < 7 or not dark or not light)
    brows = groups(Region.BROW)
    face += abs(len(brows) - 2) + sum(len(brow) < 3 for brow in brows)
    nose = groups(Region.NOSE)
    face += int(len(nose) != 1 or not all(len(part) >= 3 and len({frame.value[i] for i in part}) >= 2 for part in nose))
    mouth = groups(Region.MOUTH)
    face += int(len(mouth) != 1 or not all(len(part) >= 3 for part in mouth))
    if rear:
        face = sum(len(groups(region)) for region in (Region.EYE,Region.BROW,Region.NOSE,Region.MOUTH))
    hands = groups(Region.HAND, False)
    hand_defects = abs(len(hands) - 2)
    for hand in hands:
        width, height = dimensions(hand, size)
        hand_defects += int(len(hand) < 22 or min(width, height) < 4 or len({frame.value[i] for i in hand}) < 3)
    expected: dict[int, Region] = {}
    for operation in operations:
        if operation.region in (Region.EYE, Region.BROW, Region.NOSE, Region.MOUTH):
            for x, y in operation.cells:
                if not 0 <= x < size or not 0 <= y < size:
                    raise ValueError('Expected feature cell outside frame')
                expected[y * size + x] = operation.region
    occlusion = sum(regions[index] != region for index, region in expected.items())
    mass = {i for i, region in enumerate(regions) if region not in (Region.NONE, Region.OUTLINE)}
    islands = components(mass, size)
    detached = sum(map(len, islands)) - max(map(len, islands), default=0)
    # A one-cell enclosed hole or isolated one-neighbor spike is a structural defect,
    # not a subjective opinion about every deliberate contour stair.
    holes = sum(1 for i, region in enumerate(regions) if region == Region.NONE and len(neighbors(i, size)) == 4 and all(j in mass for j in neighbors(i, size)))
    spikes = sum(1 for i in mass if sum(j in mass for j in neighbors(i, size, True)) <= 1)
    return PixelInspection(face, hand_defects, occlusion, detached + holes + spikes)


def orphan_neighbors(index: int, size: int, regions: bytes, protected: bytes, instances: bytes, rgba: bytes) -> tuple[int, ...]:
    """Single source of truth for the interior same-owner orphan criterion."""
    if protected[index] or regions[index] in (Region.NONE, Region.TRIM, Region.OUTLINE, Region.HAND):
        return ()
    owner = instances[2 * index:2 * index + 2]
    same = tuple(j for j in neighbors(index, size) if instances[2 * j:2 * j + 2] == owner)
    color = rgba[4 * index:4 * index + 3]
    if len(same) >= 3 and all(rgba[4 * j:4 * j + 3] != color for j in same):
        return same
    return ()
