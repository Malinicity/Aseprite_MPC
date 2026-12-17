"""Immutable, optimistic world transactions; gameplay owns its own state."""
from dataclasses import dataclass
from .art import Cell
from .world import World, Terrain

@dataclass(frozen=True, slots=True)
class Snapshot:
    world: World
    tick: int = 0
    revision: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.world, World) or any(type(v) is not int or not 0 <= v < 2**64 for v in (self.tick, self.revision)):
            raise ValueError('Invalid world snapshot')

@dataclass(frozen=True, slots=True)
class EditTerrain:
    cell: Cell
    expected: Terrain
    replacement: Terrain

    def __post_init__(self) -> None:
        if type(self.cell) is not tuple or len(self.cell) != 2 or any(type(v) is not int or v < 0 for v in self.cell):
            raise ValueError('Expected native world cell')
        if not isinstance(self.expected, Terrain) or not isinstance(self.replacement, Terrain):
            raise TypeError('Expected terrain enum')

@dataclass(frozen=True, slots=True)
class Transaction:
    revision: int
    edits: tuple[EditTerrain, ...]

    def __post_init__(self) -> None:
        if type(self.revision) is not int or self.revision < 0 or type(self.edits) is not tuple or not self.edits or not all(isinstance(e, EditTerrain) for e in self.edits):
            raise ValueError('Invalid transaction')
        if len({e.cell for e in self.edits}) != len(self.edits):
            raise ValueError('Conflicting writes in transaction')


def apply(snapshot: Snapshot, transaction: Transaction) -> Snapshot:
    if transaction.revision != snapshot.revision:
        raise ValueError('Stale world revision')
    tiles = list(snapshot.world.tiles)
    for edit in transaction.edits:
        if snapshot.world.terrain(edit.cell) is not edit.expected:
            raise ValueError('Terrain precondition failed')
        x, y = edit.cell
        tiles[y * snapshot.world.spec.width + x] = edit.replacement
    return Snapshot(World(snapshot.world.spec, tuple(tiles)), snapshot.tick + 1, snapshot.revision + 1)
