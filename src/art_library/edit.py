"""Grid-native selection, shape and transactional edit tools."""
from dataclasses import dataclass, replace
from pgf.domain.art import Cell, PixelPatch
from pgf.domain.semantics import Region, MaterialSlot, Shade
from .history import ProgramHistory
from .pixel_tools import check_cell, flood, line, rectangle

PROTECTED = frozenset((Region.EYE,Region.BROW,Region.NOSE,Region.MOUTH))

def border(selection: frozenset[Cell]) -> frozenset[Cell]:
    return frozenset((x,y) for x,y in selection if any(p not in selection for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))))

def oval_cells(first: Cell,last: Cell,filled: bool=True) -> frozenset[Cell]:
    """Integer implicit ellipse tool within inclusive native bounds."""
    check_cell(first);check_cell(last)
    x0,x1=sorted((first[0],last[0]));y0,y1=sorted((first[1],last[1]))
    w=x1-x0+1;h=y1-y0+1
    cells=frozenset((x,y) for x,y in rectangle(first,last)
        if (2*x-x0-x1)**2*h*h+(2*y-y0-y1)**2*w*w<=w*w*h*h)
    return cells if filled else border(cells)

def lasso(points: tuple[Cell,...]) -> frozenset[Cell]:
    """Closed cell-edge selection with four-connected exterior fill."""
    if type(points) is not tuple or len(points)<3:
        raise ValueError('Lasso needs at least three native anchors')
    for p in points:check_cell(p)
    boundary=frozenset(cell for a,b in zip(points,points[1:]+points[:1]) for cell in line(a,b))
    xs=tuple(x for x,_ in boundary);ys=tuple(y for _,y in boundary)
    first=(min(xs)-1,min(ys)-1);last=(max(xs)+1,max(ys)+1)
    if last[0]-first[0]>96 or last[1]-first[1]>96:
        raise ValueError('Selection exceeds native canvas')
    area=rectangle(first,last)
    outside=flood(first,area-boundary)
    return area-outside

@dataclass(frozen=True,slots=True)
class PixelDocument:
    history: ProgramHistory=ProgramHistory()
    def __post_init__(self) -> None:
        if not isinstance(self.history,ProgramHistory):
            raise TypeError('Expected native history')
        self.visible()
    def visible(self) -> dict[Cell,PixelPatch]:
        result: dict[Cell,PixelPatch]={}
        for patch in self.history.current:
            for cell in patch.cells:
                if not all(2<=v<94 for v in cell):
                    raise ValueError('Pixel document bounds exceeded')
                prior=result.get(cell)
                if patch.within and (prior is None or prior.region not in patch.within):
                    raise ValueError('Edit violates semantic ownership')
                if prior is not None and prior.region in PROTECTED and prior.region is not patch.region:
                    raise ValueError('Edit overwrites protected feature')
                result[cell]=patch
        return result
    def draw(self,patch: PixelPatch) -> 'PixelDocument':
        return PixelDocument(self.history.commit((*self.history.current,patch)))
    def sample(self,cell: Cell) -> PixelPatch | None:
        check_cell(cell)
        return self.visible().get(cell)
    def wand(self,cell: Cell) -> frozenset[Cell]:
        check_cell(cell);visible=self.visible();seed=visible.get(cell)
        if seed is None:return frozenset()
        match=frozenset(p for p,v in visible.items() if (v.region,v.material,v.shade)==(seed.region,seed.material,seed.shade))
        return flood(cell,match)
    def erase(self,cells: frozenset[Cell]) -> 'PixelDocument':
        for cell in cells:check_cell(cell)
        if any(p.region in PROTECTED and cells.intersection(p.cells) for p in self.history.current):
            raise ValueError('Cannot erase protected feature')
        patches=tuple(replace(p,cells=kept) for p in self.history.current if (kept:=tuple(c for c in p.cells if c not in cells)))
        return PixelDocument(self.history.commit(patches))
    def move(self,cells: frozenset[Cell],delta: Cell) -> 'PixelDocument':
        check_cell(delta)
        for cell in cells:check_cell(cell)
        visible=self.visible()
        selected=cells.intersection(visible)
        destination={(x+delta[0],y+delta[1]) for x,y in selected}
        if destination.intersection(visible.keys()-selected):
            raise ValueError('Selection collides with unselected cells')
        if any(visible[c].region in PROTECTED for c in selected):
            raise ValueError('Protected feature movement requires reauthoring its semantic part')
        patches=tuple(replace(p,cells=tuple((x+delta[0],y+delta[1]) if (x,y) in selected else (x,y) for x,y in p.cells)) for p in self.history.current)
        return PixelDocument(self.history.commit(patches))
    def recolor(self,cells: frozenset[Cell],material: MaterialSlot,tone: Shade) -> 'PixelDocument':
        visible=self.visible()
        groups: dict[PixelPatch,list[Cell]]={}
        for cell in sorted(cells):
            check_cell(cell)
            if cell in visible:
                p=visible[cell];groups.setdefault(p,[]).append(cell)
        updates=tuple(PixelPatch(p.region,material,tone,tuple(group),p.stage,(p.region,)) for p,group in groups.items())
        return PixelDocument(self.history.commit((*self.history.current,*updates)))
    def undo(self) -> 'PixelDocument':
        return PixelDocument(self.history.undo())
    def redo(self) -> 'PixelDocument':
        return PixelDocument(self.history.redo())
