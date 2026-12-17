"""Immutable procedural topology, navigation and world placement contracts."""
from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256
from .art import Cell

class Terrain(IntEnum):
    MEADOW=1
    WOODS=2
    ROCK=3
    WATER=4

@dataclass(frozen=True, slots=True)
class WorldSpec:
    width: int
    height: int
    seed: int
    def __post_init__(self) -> None:
        if any(type(v) is not int or not 1<=v<=128 for v in (self.width,self.height)) or type(self.seed) is not int or not 0<=self.seed<2**64:
            raise ValueError('Invalid bounded world')

@dataclass(frozen=True, slots=True)
class World:
    spec: WorldSpec
    tiles: tuple[Terrain,...]
    def __post_init__(self) -> None:
        if not isinstance(self.spec,WorldSpec) or type(self.tiles) is not tuple or len(self.tiles)!=self.spec.width*self.spec.height or not all(isinstance(t,Terrain) for t in self.tiles):
            raise ValueError('Invalid world topology')
    def terrain(self, cell: Cell) -> Terrain:
        x,y=cell
        if type(x) is not int or type(y) is not int or not 0<=x<self.spec.width or not 0<=y<self.spec.height:
            raise ValueError('Cell outside world')
        return self.tiles[y*self.spec.width+x]
    def neighbors(self,cell: Cell) -> tuple[Cell,...]:
        self.terrain(cell)
        x,y=cell
        return tuple((a,b) for a,b in ((x+1,y),(x,y+1),(x-1,y),(x,y-1)) if 0<=a<self.spec.width and 0<=b<self.spec.height)
    @property
    def digest(self) -> str:
        return sha256(b'PGF-world-v1\0'+self.spec.seed.to_bytes(8,'little')+bytes((self.spec.width,self.spec.height))+bytes(self.tiles)).hexdigest()

def build_world(spec: WorldSpec) -> World:
    if not isinstance(spec,WorldSpec):
        raise TypeError('Expected WorldSpec')
    def sample(x: int,y: int) -> int:
        key=spec.seed.to_bytes(8,'little')+bytes((x//3,y//3))
        return sha256(key).digest()[0]
    # Coherent discrete regions; a traversable central cross connects the borders.
    tiles=tuple(Terrain.MEADOW if x==spec.width//2 or y==spec.height//2 else
                Terrain.WATER if (value:=sample(x,y))<42 else Terrain.ROCK if value<84 else Terrain.WOODS if value<168 else Terrain.MEADOW
                for y in range(spec.height) for x in range(spec.width))
    return World(spec,tiles)

def route(world: World,start: Cell,goal: Cell) -> tuple[Cell,...]:
    """Deterministic shortest four-connected route with explicit blocked terrain."""
    if world.terrain(start) in (Terrain.WATER,Terrain.ROCK) or world.terrain(goal) in (Terrain.WATER,Terrain.ROCK):
        return ()
    previous: dict[Cell,Cell | None]={start:None}
    queue=[start]
    cursor=0
    while cursor<len(queue):
        cell=queue[cursor];cursor+=1
        if cell==goal:
            path=[cell]
            parent=previous[cell]
            while parent is not None:
                path.append(parent);parent=previous[parent]
            return tuple(reversed(path))
        for neighbor in world.neighbors(cell):
            if neighbor not in previous and world.terrain(neighbor) not in (Terrain.WATER,Terrain.ROCK):
                previous[neighbor]=cell;queue.append(neighbor)
    return ()
