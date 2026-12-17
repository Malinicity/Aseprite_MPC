"""Native seamless 16-cell tile authoring with symmetric shared boundaries."""
from pgf.domain.tiles import TileEdges, TileProgram
from pgf.domain.world import Terrain
from .pixel_tools import Stamp

SIZE = 16


def tile_stamp(edges: TileEdges, terrain: Terrain) -> Stamp | None:
    """One material mask per terrain, including canonical four-tile corners."""
    rows: list[str] = []
    for y in range(SIZE):
        row = ''
        for x in range(SIZE):
            if y == 0:
                owner = edges.nw if x == 0 else edges.ne if x == SIZE-1 else edges.north
            elif y == SIZE-1:
                owner = edges.sw if x == 0 else edges.se if x == SIZE-1 else edges.south
            else:
                owner = edges.west if x == 0 else edges.east if x == SIZE-1 else edges.center
            tone = '2' if x in (0,SIZE-1) or y in (0,SIZE-1) else '3' if (x//4+y//4)%3==0 else '2'
            row += tone if owner is terrain else ' '
        rows.append(row)
    return Stamp(tuple(rows)) if any(r.strip() for r in rows) else None


class TileLibrary:
    def formulate(self, edges: TileEdges) -> TileProgram:
        cells: dict[tuple[int,int],tuple[Terrain,int]] = {}
        for terrain in Terrain:
            stamp = tile_stamp(edges, terrain)
            if stamp is not None:
                for cell, shade in stamp.cells((0,0)):
                    if cell in cells:
                        raise ValueError('Overlapping tile material')
                    cells[cell] = terrain, shade
        return TileProgram(tuple(cells[(x,y)] for y in range(SIZE) for x in range(SIZE)))
