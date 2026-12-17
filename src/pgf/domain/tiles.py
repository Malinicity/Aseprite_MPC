"""Shared-edge terrain rules, independent of rendering and filesystem."""
from dataclasses import dataclass
from .art import Cell
from .world import Terrain, World

@dataclass(frozen=True, slots=True)
class TileEdges:
    center: Terrain
    north: Terrain
    east: Terrain
    south: Terrain
    west: Terrain
    nw: Terrain
    ne: Terrain
    se: Terrain
    sw: Terrain


def tile_edges(world: World, cell: Cell) -> TileEdges:
    center = world.terrain(cell)
    x, y = cell
    def shared(offsets: tuple[Cell, ...]) -> Terrain:
        return max(world.terrain((x+a,y+b)) for a,b in ((0,0),*offsets)
                   if 0 <= x+a < world.spec.width and 0 <= y+b < world.spec.height)
    return TileEdges(center, shared(((0,-1),)), shared(((1,0),)), shared(((0,1),)), shared(((-1,0),)),
                     shared(((-1,0),(0,-1),(-1,-1))), shared(((1,0),(0,-1),(1,-1))),
                     shared(((1,0),(0,1),(1,1))), shared(((-1,0),(0,1),(-1,1))))

@dataclass(frozen=True, slots=True)
class TileProgram:
    """Each native cell has exactly one terrain material and palette index."""
    cells: tuple[tuple[Terrain, int], ...]

    def __post_init__(self) -> None:
        if type(self.cells) is not tuple or len(self.cells) != 256 or any(not isinstance(t, Terrain) or type(v) is not int or not 0 <= v <= 4 for t,v in self.cells):
            raise ValueError('Invalid tile program')
