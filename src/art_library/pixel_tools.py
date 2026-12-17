"""Grid-native tools: pencil, line, brush, selection, fill and discrete transforms."""
from dataclasses import dataclass
from enum import Enum
from typing import Final
from pgf.domain.art import Cell, PixelPatch, Stage
from pgf.domain.semantics import MaterialSlot as M, Region as R, Shade
from .planes import cross_width, cross_value
from .history import ProgramHistory

TONES: Final[tuple[Shade, ...]] = (0, 1, 2, 3, 4)


def check_cell(cell: Cell) -> None:
    if type(cell) is not tuple or len(cell) != 2 or any(type(v) is not int for v in cell):
        raise TypeError('Pixel tools require integer cells')


def line(start: Cell, end: Cell) -> tuple[Cell, ...]:
    """Integer line with one cell per major-axis step, including both endpoints."""
    check_cell(start)
    check_cell(end)
    dx, dy = end[0] - start[0], end[1] - start[1]
    steps = max(abs(dx), abs(dy))
    if steps == 0:
        return (start,)
    return tuple((start[0] + (dx * i + steps // 2) // steps,
                  start[1] + (dy * i + steps // 2) // steps) for i in range(steps + 1))


def rectangle(first: Cell, last: Cell) -> frozenset[Cell]:
    """Inclusive rectangular selection, not a vector path."""
    check_cell(first)
    check_cell(last)
    x0, x1 = sorted((first[0], last[0]))
    y0, y1 = sorted((first[1], last[1]))
    return frozenset((x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))


def flood(seed: Cell, selection: frozenset[Cell]) -> frozenset[Cell]:
    """Four-connected bucket fill bounded by an explicit selection."""
    check_cell(seed)
    for cell in selection:
        check_cell(cell)
    if seed not in selection:
        return frozenset()
    visited = {seed}
    pending = [seed]
    while pending:
        x, y = pending.pop()
        for cell in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if cell in selection and cell not in visited:
                visited.add(cell)
                pending.append(cell)
    return frozenset(visited)


def _quarter(cell: Cell, turn: int) -> Cell:
    x, y = cell
    return ((x, y), (-y, x), (-x, -y), (y, -x))[turn % 4]


def transform(cell: Cell, width: int, height: int, origin: Cell, flip: bool = False, turn: int = 0) -> Cell:
    check_cell(cell)
    check_cell(origin)
    if type(width) is not int or type(height) is not int or not 0 <= cell[0] < width or not 0 <= cell[1] < height:
        raise ValueError('Cell outside transform extent')
    if type(flip) is not bool or type(turn) is not int or turn not in (0, 1, 2, 3):
        raise ValueError('Expected mirror flag and integer quarter turn')
    x, y = cell
    u = width - 1 - x if flip else x
    a, b = _quarter((u, y), turn)
    dx, dy = ((0, 0), (height - 1, 0), (width - 1, height - 1), (0, width - 1))[turn]
    return origin[0] + a + dx, origin[1] + b + dy


class SelectionMode(Enum):
    ADD = 'add'
    SUBTRACT = 'subtract'
    INTERSECT = 'intersect'


def combine_selection(left: frozenset[Cell], right: frozenset[Cell], mode: SelectionMode) -> frozenset[Cell]:
    if not isinstance(mode, SelectionMode):
        raise TypeError('Expected SelectionMode')
    for cell in left | right:
        check_cell(cell)
    if mode is SelectionMode.ADD:
        return left | right
    if mode is SelectionMode.SUBTRACT:
        return left - right
    return left & right


def pixel_perfect(stroke: tuple[Cell, ...]) -> tuple[Cell, ...]:
    """Remove only redundant single-cell right-angle corners of an 8-connected stroke."""
    result: list[Cell] = []
    for cell in stroke:
        check_cell(cell)
        if result and cell == result[-1]:
            continue
        if len(result) >= 2:
            a, b = result[-2:]
            if (abs(a[0]-b[0])+abs(a[1]-b[1]) == 1
                    and abs(b[0]-cell[0])+abs(b[1]-cell[1]) == 1
                    and abs(a[0]-cell[0]) == abs(a[1]-cell[1]) == 1):
                result.pop()
        result.append(cell)
    return tuple(result)


# Fixed-point shear coefficients, rounded to 1/1024 for integer angles 0..45.
# The coordinate transform itself is integer-only, one-to-one, with no sampling.
SHEARS: Final[tuple[tuple[int, int], ...]] = ((0, 0), (9, 18), (18, 36), (27, 54), (36, 71), (45, 89), (54, 107), (63, 125), (72, 143), (81, 160), (90, 178), (99, 195), (108, 213), (117, 230), (126, 248), (135, 265), (144, 282), (153, 299), (162, 316), (171, 333), (181, 350), (190, 367), (199, 384), (208, 400), (218, 416), (227, 433), (236, 449), (246, 465), (255, 481), (265, 496), (274, 512), (284, 527), (294, 543), (303, 558), (313, 573), (323, 587), (333, 602), (343, 616), (353, 630), (363, 644), (373, 658), (383, 672), (393, 685), (403, 698), (414, 711), (424, 724))


def _rounded(value: int) -> int:
    return (value + 512) // 1024 if value >= 0 else -((-value + 512) // 1024)


def rotate_cells(cells: tuple[Cell, ...], pivot: Cell, degrees: int) -> tuple[Cell, ...]:
    """Three reversible discrete shears plus a quarter turn; may change local connectivity."""
    check_cell(pivot)
    if type(degrees) is not int:
        raise TypeError('Use integer degrees')
    for cell in cells:
        check_cell(cell)
    if len(set(cells)) != len(cells):
        raise ValueError('Duplicate input cells')
    signed = (degrees + 180) % 360 - 180
    angle = abs(signed)
    quarter = (angle + 45) // 90
    residual = angle - quarter * 90
    a, b = SHEARS[abs(residual)]
    if residual < 0:
        a, b = -a, -b
    result: list[Cell] = []
    for x, y in cells:
        u, v = x - pivot[0], y - pivot[1]
        if signed < 0:
            u, v = _quarter((u, v), -quarter)
            u += _rounded(a * v)
            v -= _rounded(b * u)
            u += _rounded(a * v)
        else:
            u -= _rounded(a * v)
            v += _rounded(b * u)
            u -= _rounded(a * v)
            u, v = _quarter((u, v), quarter)
        result.append((u + pivot[0], v + pivot[1]))
    return tuple(result)


BAYER4: Final[tuple[tuple[int, ...], ...]] = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def dither_cells(selection: frozenset[Cell], dark: Shade, light: Shade, level: int) -> tuple[tuple[Cell, Shade], ...]:
    """Explicit ordered shading; never creates extra colors or partially covered pixels."""
    if type(level) is not int or not 0 <= level <= 16 or type(dark) is not int or type(light) is not int or dark not in TONES or light not in TONES or dark > light:
        raise ValueError('Invalid ordered shading')
    for cell in selection:
        check_cell(cell)
    return tuple((cell, light if BAYER4[cell[1] % 4][cell[0] % 4] < level else dark) for cell in sorted(selection))


@dataclass(frozen=True, slots=True)
class Stamp:
    """Local shade cells: space is transparent, 0..4 are material ramp indices."""
    rows: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.rows) is not tuple or not self.rows or any(type(row) is not str or set(row) - set(' 01234') for row in self.rows):
            raise ValueError('Invalid shade stamp')
        if not any(row.strip() for row in self.rows):
            raise ValueError('Empty stamp')

    def cells(self, origin: Cell, flip: bool = False, turn: int = 0) -> tuple[tuple[Cell, Shade], ...]:
        width = max(map(len, self.rows))
        height = len(self.rows)
        return tuple((transform((x, y), width, height, origin, flip, turn), TONES[int(ch)])
                     for y, row in enumerate(self.rows) for x, ch in enumerate(row) if ch != ' ')

    def edit(self, selection: frozenset[Cell], shade: Shade | None = None) -> 'Stamp':
        """Replace or erase selected existing cells, preserving the local origin."""
        if shade is not None and (type(shade) is not int or shade not in TONES):
            raise ValueError('Invalid shade')
        for cell in selection:
            check_cell(cell)
        current = frozenset(cell for cell, _ in self.cells((0, 0)))
        if not selection <= current:
            raise ValueError('Edit selection is outside the stamp')
        replacement = ' ' if shade is None else str(shade)
        return Stamp(tuple(''.join(replacement if (x, y) in selection else ch for x, ch in enumerate(row)) for y, row in enumerate(self.rows)))


def brush(stroke: tuple[Cell, ...], tip: Stamp, anchor: Cell = (0, 0)) -> tuple[tuple[Cell, Shade], ...]:
    """Discrete brush: last dab owns overlapping cells, without coverage blending."""
    check_cell(anchor)
    if not isinstance(tip, Stamp):
        raise TypeError('Expected Stamp brush tip')
    painted: dict[Cell, Shade] = {}
    for x, y in pixel_perfect(stroke):
        painted.update(tip.cells((x - anchor[0], y - anchor[1])))
    return tuple(sorted(painted.items(), key=lambda item: (item[0][1], item[0][0])))


class Grid:
    """Builder of typed semantic pixel commands, not a renderer or mutable frame."""
    def __init__(self) -> None:
        self._operations: list[PixelPatch] = []
        self._history = ProgramHistory()

    @property
    def operations(self) -> tuple[PixelPatch, ...]:
        return tuple(self._operations)

    def checkpoint(self) -> None:
        self._history = self._history.commit(self.operations)

    def undo(self) -> None:
        self.checkpoint()
        self._history = self._history.undo()
        self._operations = list(self._history.current)

    def redo(self) -> None:
        if self.operations != self._history.current:
            raise ValueError('Checkpoint or undo pending edits before redo')
        self._history = self._history.redo()
        self._operations = list(self._history.current)

    def marks(self, cells: tuple[Cell, ...], region: R, material: M, tone: Shade,
              within: tuple[R, ...] = (), stage: Stage = Stage.IDENTITY) -> None:
        self._operations.append(PixelPatch(region, material, tone, cells, stage, within))

    def pencil(self, cell: Cell, region: R, material: M, tone: Shade,
               within: tuple[R, ...] = (), stage: Stage = Stage.IDENTITY) -> None:
        self.marks((cell,), region, material, tone, within, stage)

    def bucket(self, seed: Cell, selection: frozenset[Cell], region: R, material: M, tone: Shade,
               within: tuple[R, ...] = (), stage: Stage = Stage.IDENTITY) -> None:
        cells = flood(seed, selection)
        if cells:
            self.marks(tuple(sorted(cells)), region, material, tone, within, stage)

    def shaded(self, cells: tuple[tuple[Cell, Shade], ...], region: R, material: M,
               stage: Stage, within: tuple[R, ...] = ()) -> None:
        # Base establishes one owner; shade planes inherit that semantic instance.
        self.marks(tuple(cell for cell, _ in cells), region, material, 2, within, stage)
        for tone in TONES:
            if tone == 2:
                continue
            selected = tuple(cell for cell, shade in cells if shade == tone)
            if selected:
                self.marks(selected, region, material, tone, (region,), stage)

    def stamp(self, stamp: Stamp, origin: Cell, region: R, material: M, stage: Stage = Stage.BODY,
              flip: bool = False, turn: int = 0, within: tuple[R, ...] = ()) -> None:
        self.shaded(stamp.cells(origin, flip, turn), region, material, stage, within)

    def limb(self, start: Cell, end: Cell, widths: tuple[int, int], region: R, material: M, near: bool) -> None:
        """Paint a variable-width brush along an integer joint chain."""
        path = line(start, end)
        steps = len(path) - 1
        if steps == 0 or any(type(w) is not int or w < 1 for w in widths):
            raise ValueError('Invalid limb pivots or brush widths')
        dx, dy = end[0] - start[0], end[1] - start[1]
        pixels: dict[Cell, Shade] = {}
        for i, (x, y) in enumerate(path):
            width = cross_width(widths[0], widths[1], i, steps)
            for offset in range(-((width - 1) // 2), width // 2 + 1):
                point = (x + offset, y) if abs(dy) >= abs(dx) else (x, y + offset)
                shade = cross_value(offset + (width - 1) // 2, width, material, near)
                pixels[point] = shade
        # Stable row-major ordering preserves deterministic operations and evidence.
        ordered = tuple(sorted(pixels.items(), key=lambda item: (item[0][1], item[0][0])))
        self.shaded(ordered, region, material, Stage.BODY)
