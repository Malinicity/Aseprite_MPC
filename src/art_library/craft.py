"""Native facial cluster grammar: shaped eyelids and iris placement."""
from pgf.domain.art import Cell, Stage
from pgf.domain.model import Expression
from pgf.domain.semantics import MaterialSlot as M, Region as R
from .pixel_tools import Grid, Stamp, line


def eye(grid: Grid, origin: Cell, width: int, expression: Expression) -> None:
    """Three-quarter eye with a shaped upper lid, iris, and recessed lower rim."""
    x, y = origin
    if width not in (3, 5):
        raise ValueError('Unsupported eye cluster width')
    if expression is Expression.BLINK:
        grid.marks(line(origin, (x + width - 1, y)), R.EYE, M.INK, 0, (R.HEAD,))
        return
    rows = (' 000 ', '01110', ' 111 ') if width == 5 else ('000', '111', ' 1 ')
    if expression is Expression.STERN and width == 5:
        rows = ('0000 ', '01110', ' 111 ')
    grid.stamp(Stamp(rows), origin, R.EYE, M.INK, stage=Stage.IDENTITY, within=(R.HEAD,))
    grid.pencil((x + (1 if width == 5 else 0), y + 1), R.EYE, M.CREAM, 4, (R.EYE,))
    grid.pencil((x + width - 2, y + 1), R.EYE, M.HAIR, 1, (R.EYE,))


def mouth(grid: Grid, origin: Cell, expression: Expression) -> None:
    """Connected lip silhouettes and a separate lower-lip value plane."""
    rows = {
        Expression.NEUTRAL: ('    ', '0000', ' 11 '),
        Expression.STERN: ('0   ', ' 000', ' 11 '),
        Expression.SMILE: ('   0', '0001', ' 11 '),
        Expression.BLINK: ('    ', '0000', ' 11 '),
    }[expression]
    grid.stamp(Stamp(rows), origin, R.MOUTH, M.SKIN, Stage.IDENTITY, within=(R.HEAD,))
