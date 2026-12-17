"""Native tile presentation: no outlines or filtering at shared boundaries."""
from pgf.domain.assets import Surface
from pgf.domain.tiles import TileProgram
from pgf.domain.world import Terrain

# Original restrained five-value ramps, shared across every tile of a terrain.
RAMPS: dict[Terrain,tuple[str,...]] = {
    Terrain.MEADOW: ('253831','3b5336','597745','789453','a5b86e'),
    Terrain.WOODS: ('20332f','30483a','426345','577b4a','849c5c'),
    Terrain.ROCK: ('343443','50505d','74747b','93918b','bcb7a8'),
    Terrain.WATER: ('203b55','31566d','3d7890','5c9fa8','98c6bc'),
}

class NativeTiles:
    def render(self, tile: TileProgram) -> Surface:
        return Surface(16,16,b''.join(bytes.fromhex(RAMPS[t][shade])+b'\xff' for t,shade in tile.cells))
