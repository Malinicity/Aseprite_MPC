"""Compile an immutable world snapshot to a seamless native tile surface."""
from dataclasses import dataclass
from typing import Protocol
from pgf.domain.assets import Surface
from pgf.domain.runtime import Snapshot
from pgf.domain.tiles import TileEdges, TileProgram, tile_edges

class TileKnowledge(Protocol):
    def formulate(self, edges: TileEdges) -> TileProgram: ...

class TileRender(Protocol):
    def render(self, tile: TileProgram) -> Surface: ...

@dataclass(frozen=True, slots=True)
class CompileWorld:
    knowledge: TileKnowledge
    renderer: TileRender

    def execute(self, snapshot: Snapshot) -> Surface:
        world = snapshot.world
        width, height = world.spec.width*16, world.spec.height*16
        target = bytearray(width*height*4)
        cache: dict[TileEdges,Surface] = {}
        for y in range(world.spec.height):
            for x in range(world.spec.width):
                edges = tile_edges(world,(x,y))
                if edges not in cache:
                    tile = self.renderer.render(self.knowledge.formulate(edges))
                    if (tile.width,tile.height) != (16,16) or any(a!=255 for a in tile.rgba[3::4]):
                        raise ValueError('Invalid opaque terrain tile')
                    cache[edges] = tile
                tile = cache[edges]
                for row in range(16):
                    dest = ((y*16+row)*width+x*16)*4
                    target[dest:dest+64] = tile.rgba[row*64:(row+1)*64]
        return Surface(width,height,bytes(target))
