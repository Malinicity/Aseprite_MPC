"""Immutable undo and redo of complete native pixel programs."""
from dataclasses import dataclass
from pgf.domain.art import PixelPatch


@dataclass(frozen=True, slots=True)
class ProgramHistory:
    """Immutable edit history; undo/redo never mutates a published composition."""
    past: tuple[tuple[PixelPatch, ...], ...] = ()
    current: tuple[PixelPatch, ...] = ()
    future: tuple[tuple[PixelPatch, ...], ...] = ()

    def __post_init__(self) -> None:
        if type(self.past) is not tuple or type(self.future) is not tuple:
            raise TypeError('Expected immutable history')
        if type(self.current) is not tuple:
            raise TypeError('Expected immutable current program')
        for snapshot in (*self.past, self.current, *self.future):
            if type(snapshot) is not tuple or not all(isinstance(p, PixelPatch) for p in snapshot):
                raise TypeError('Expected immutable pixel program')

    def commit(self, program: tuple[PixelPatch, ...]) -> 'ProgramHistory':
        if program == self.current:
            return self
        return ProgramHistory((*self.past, self.current), program)

    def undo(self) -> 'ProgramHistory':
        if not self.past:
            return self
        return ProgramHistory(self.past[:-1], self.past[-1], (self.current, *self.future))

    def redo(self) -> 'ProgramHistory':
        if not self.future:
            return self
        return ProgramHistory((*self.past, self.current), self.future[0], self.future[1:])
