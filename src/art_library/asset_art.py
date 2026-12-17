"""Original semantic pixel grammar for non-character assets and motion."""
from pgf.domain.art import Cell, Stage
from pgf.domain.assets import AssetProgram, AssetSpec, Family, Motion, View
from dataclasses import replace
from pgf.domain.model import Color, Design, Request
from pgf.domain.semantics import MaterialSlot as M, Region as R, Shade
from .catalog import SemanticArtLibrary
from .intent import intention
from .operators import formulate_recipe
from .pixel_grid import blink_if_due, compose_grid
from .views import axial_character, mirror
from .pixel_tools import Grid, Stamp, brush, line, rectangle

def rows(grid: Grid, origin: Cell, spans: tuple[tuple[int, int], ...], region: R, mat: M) -> None:
    """Paint native scanlines with clustered light/shadow; no contour sampling."""
    x0, y0 = origin
    marks: list[tuple[Cell, Shade]] = []
    for y, (left, right) in enumerate(spans):
        if left > right:
            raise ValueError('Invalid authored row')
        for x in range(left, right+1):
            width = right-left+1
            tone: Shade = 1 if x==right else 4 if y<3 and x-left < width//2 else 3 if x-left < width//3 else 2
            marks.append(((x0+x,y0+y),tone))
    grid.shaded(tuple(marks),region,mat,Stage.BODY)

def stroke(g: Grid, a: Cell, b: Cell, r: R, m: M, tone: Shade, width: int = 1) -> None:
    g.shaded(brush(line(a,b),Stamp(tuple(str(tone)*width for _ in range(width)))),r,m,Stage.APPAREL)

def block(g: Grid, a: Cell, b: Cell, r: R, m: M, tone: Shade) -> None:
    g.marks(tuple(sorted(rectangle(a,b))),r,m,tone,stage=Stage.BODY)

def creature(g: Grid, spec: AssetSpec, phase: int, motion: Motion | None) -> None:
    # A horned, feather-crested quadruped; far limbs are behind the barrel.
    stride = (0,3,5,3,0,-3,-5,-3)[phase] if motion is Motion.WALK else 0
    for x, delta, region in ((35,-stride,R.FAR_LEG),(59,stride,R.FAR_LEG)):
        g.limb((x,54),(x+delta,72),(7,5),region,M.PANTS,False)
    stroke(g,(29,53),(15,43),R.TAIL,M.COAT,2,6)
    stroke(g,(15,43),(11,31),R.TAIL,M.COAT,3,4)
    rows(g,(22,34),((13,33),(8,38),(5,42),(2,45),(1,47),(0,48),(0,49),(0,49),(0,49),(0,48),(1,47),(1,46),(2,46),(3,45),(4,44),(6,43),(8,41),(10,39),(12,37),(15,34),(18,30)),R.TORSO,M.COAT)
    for x, delta, region in ((31,stride,R.NEAR_LEG),(56,-stride,R.NEAR_LEG)):
        g.limb((x,50),(x+delta+2,65),(10,7),region,M.COAT,True)
        g.limb((x+delta+2,65),(x+delta,75),(7,5),region,M.COAT,True)
        g.stamp(Stamp((' 2222','133331','111111')), (x+delta-2,75),R.FOOT,M.LEATHER)
    bob = -1 if motion is Motion.IDLE and phase in (2,3,4) else 0
    rows(g,(54,22+bob),((8,15),(5,18),(3,21),(2,23),(1,24),(0,25),(0,26),(0,27),(0,27),(0,26),(1,25),(1,24),(2,23),(3,22),(4,20),(5,17),(7,15)),R.HEAD,M.COAT)
    g.stamp(Stamp((' 1',' 11',' 123',' 1233','12332','1232','122')), (59,15+bob),R.EAR,M.LEATHER)
    g.stamp(Stamp(('  11',' 123','1233','1232','122')), (69,16+bob),R.EAR,M.LEATHER)
    g.stamp(Stamp((' 333','34443','33332',' 2222')), (72,30+bob),R.BILL,M.CREAM)
    g.stamp(Stamp((' 000','0430',' 11')), (68,27+bob),R.EYE,M.INK,Stage.IDENTITY)
    for i in range(4):
        x=35+i*5
        g.stamp(Stamp(('  4',' 443','4432',' 32')), (x,37+i//2),R.WING,M.SCARF)
    if spec.choice('crest',2):
        g.stamp(Stamp(('  4',' 443','4432',' 32')), (58,21+bob),R.TRIM,M.SCARF)

def prop(g: Grid, spec: AssetSpec) -> None:
    # Brass lantern, glass chamber, cap, cage and curved carrying loop.
    stroke(g,(35,24),(39,15),R.PROP,M.METAL,2,3)
    stroke(g,(39,15),(54,15),R.PROP,M.METAL,4,3)
    stroke(g,(54,15),(60,24),R.PROP,M.METAL,2,3)
    rows(g,(25,24),((14,30),(10,34),(7,37),(4,40),(2,42),(0,44),(0,44),(1,43),(3,41)),R.PROP,M.METAL)
    block(g,(33,33),(61,65),R.PROP,M.LEATHER,1)
    block(g,(37,35),(57,63),R.PROP,M.SCARF,3)
    g.stamp(Stamp(('  4',' 444','44443','34443',' 333')), (45,45),R.PROP,M.CREAM)
    for x in (33,59):
        stroke(g,(x,33),(x,66),R.PROP,M.METAL,3,3)
    if spec.choice('cage',2):
        stroke(g,(46,34),(46,65),R.PROP,M.METAL,2,2)
    rows(g,(25,66),((4,40),(2,42),(0,44),(0,44),(2,42),(5,39),(9,35)),R.PROP,M.METAL)

def flora(g: Grid, spec: AssetSpec) -> None:
    g.limb((46,79),(46,42),(14,9),R.TRUNK,M.LEATHER,True)
    for x,y in ((30,38),(62,32),(29,53),(62,50)):
        stroke(g,(46,53),(x,y),R.TRUNK,M.LEATHER,2,5)
    # Deliberately overlapping authored canopy lobes, not noise.
    spans=((10,18),(6,23),(3,26),(1,29),(0,30),(0,31),(0,31),(0,30),(1,29),(3,27),(6,25),(9,21))
    for x,y in ((14,26),(38,18),(53,35),(21,44),(35,34)):
        rows(g,(x,y),spans,R.FOLIAGE,M.COAT)
        g.stamp(Stamp(('  44',' 4443','4433',' 33')), (x+8,y+2),R.FOLIAGE,M.COAT,within=(R.FOLIAGE,))
    for i in range(3+spec.choice('fruit',3)):
        x=28+spec.choice(f'fruit-x-{i}',33); y=35+spec.choice(f'fruit-y-{i}',9)
        # Only author on known central canopy, not scattered noise.
        g.stamp(Stamp((' 4','433',' 2')), (x,y),R.TRIM,M.SCARF)
    for x in (36,47,55):
        stroke(g,(46,77),(x,81),R.TRUNK,M.LEATHER,2,4)

def architecture(g: Grid, spec: AssetSpec) -> None:
    # Right-facing masonry cottage, stepped roof and inset door/window.
    block(g,(24,39),(70,77),R.STRUCTURE,M.CREAM,2)
    for y in range(42,77,6):
        stroke(g,(25,y),(69,y),R.STRUCTURE,M.CREAM,1)
        for x in range(28+(y//6%2)*5,69,12):
            stroke(g,(x,y),(x,y+4),R.STRUCTURE,M.CREAM,1)
    for i in range(18):
        block(g,(24-i//2,38-i),(71-i,38-i),R.ROOF,M.SCARF,3 if i%5<2 else 2)
    stroke(g,(17,39),(72,39),R.ROOF,M.SCARF,1,3)
    block(g,(57,18),(63,29),R.STRUCTURE,M.LEATHER,2)
    block(g,(40,56),(53,77),R.PROP,M.LEATHER,1)
    block(g,(43,58),(50,75),R.PROP,M.LEATHER,3)
    g.pencil((49,68),R.PROP,M.METAL,4)
    for x in (29,57):
        block(g,(x,47),(x+9,55),R.PROP,M.LEATHER,1)
        block(g,(x+2,49),(x+7,53),R.PROP,M.GEM,3)
        stroke(g,(x+4,48),(x+4,54),R.PROP,M.LEATHER,2)
    if spec.choice('sign',2):
        block(g,(55,61),(64,64),R.TRIM,M.METAL,3)

def terrain(g: Grid, spec: AssetSpec) -> None:
    # 3/4 terrain tile with integer top and thickness, and explicit clumps.
    for y in range(20,72):
        inset=abs(y-45)//2
        block(g,(10+inset,y),(85-inset,y),R.GROUND,M.COAT,3 if y<46 else 2)
    for y in range(72,80):
        inset=(y-45)//2
        block(g,(10+inset,y),(85-inset,y),R.GROUND,M.LEATHER,2 if y<75 else 1)
    for i in range(10):
        x=24+spec.choice(f'grass-x-{i}',45)
        y=29+spec.choice(f'grass-y-{i}',32)
        g.stamp(Stamp(('4 3','443',' 2')), (x,y),R.FOLIAGE,M.COAT)

def environment(g: Grid, spec: AssetSpec) -> None:
    terrain(g,spec)
    # Stepped cliffs behind a native waterfall.
    for j in range(3):
        x=17+j*17; y=29-j*4
        rows(g,(x,y),((3,12),(1,15),(0,17),(0,17),(0,17),(0,17),(0,17),(0,17),(0,17),(0,17),(0,17),(1,16),(2,15)),R.STONE,M.PANTS)
    block(g,(45,37),(58,63),R.WATER,M.GEM,3)
    for x in (47,52,56):
        stroke(g,(x,39),(x,59),R.WATER,M.GEM,4)
    g.stamp(Stamp(('  44444',' 4433334','443333344',' 3333333','  22222')), (43,61),R.WATER,M.GEM)

def effect(g: Grid, spec: AssetSpec, phase: int) -> None:
    radius=(8,11,14,17,20,17,14,11)[phase]
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
        tip=(48+dx*radius,48+dy*radius)
        start=(48+dx*3,48+dy*3)
        stroke(g,start,tip,R.EFFECT,M.SCARF,3,2)
        g.stamp(Stamp((' 4','444',' 4')), (tip[0]-1,tip[1]-1),R.EFFECT,M.CREAM)
    g.stamp(Stamp(('  4',' 444','44444',' 444','  4')), (46,46),R.EFFECT,M.CREAM)
    if spec.choice('spark',2):
        g.stamp(Stamp((' 4','444',' 4')), (31,31),R.EFFECT,M.GEM)

class AssetLibrary:
    def formulate(self, spec: AssetSpec, motion: Motion | None = None, phase: int = 0) -> AssetProgram:
        if not isinstance(spec, AssetSpec) or type(phase) is not int or not 0<=phase<8:
            raise ValueError('Invalid asset request')
        if motion is not None and not isinstance(motion, Motion):
            raise TypeError('Use semantic motion')
        if motion is Motion.WALK and spec.family not in (Family.CHARACTER,Family.CREATURE):
            raise ValueError('Walk requires an articulated asset')
        if motion is Motion.PULSE and spec.family is not Family.EFFECT:
            raise ValueError('Pulse requires an effect')
        palettes={Family.CREATURE:('#667b46','#bc9256'),Family.PROP:('#44555d','#d59c46'),
                  Family.FLORA:('#44643e','#c47b43'),Family.ARCHITECTURE:('#697884','#a25344'),
                  Family.TERRAIN:('#597c43','#d2bd6f'),Family.ENVIRONMENT:('#567549','#8acac1'),
                  Family.EFFECT:('#615a8f','#b37ddd')}
        design=spec.design
        if design==Design() and spec.family in palettes:
            cloth,accent=palettes[spec.family]
            design=replace(design,cloth=Color(cloth),accent=Color(accent))
        request=Request(design)
        if spec.family is Family.CHARACTER:
            if spec.view in (View.FRONT,View.BACK):
                patches=axial_character(design,spec.view,motion,phase)
            elif motion is None:
                plan=SemanticArtLibrary().formulate(request)
                patches=plan.candidates[plan.selected].patches
            else:
                patches=compose_grid(spec.design,intention(spec.design,1),1,motion,phase).patches
            # The recipe names the expression this frame draws. A blink is the one pose whose
            # eyes are meant to be shut, and the review judges a frame against what it drew.
            drawn=Request(blink_if_due(design,motion,phase))
            return AssetProgram(spec,formulate_recipe(drawn),mirror(patches) if spec.view is View.LEFT else patches)
        g=Grid()
        if spec.family is Family.CREATURE:
            creature(g,spec,phase,motion)
        elif spec.family is Family.PROP:
            prop(g,spec)
        elif spec.family is Family.FLORA:
            flora(g,spec)
        elif spec.family is Family.ARCHITECTURE:
            architecture(g,spec)
        elif spec.family is Family.TERRAIN:
            terrain(g,spec)
        elif spec.family is Family.ENVIRONMENT:
            environment(g,spec)
        elif spec.family is Family.EFFECT:
            effect(g,spec,phase)
        else:
            raise ValueError('Unsupported family')
        return AssetProgram(spec,formulate_recipe(request),mirror(g.operations) if spec.view is View.LEFT else g.operations)
