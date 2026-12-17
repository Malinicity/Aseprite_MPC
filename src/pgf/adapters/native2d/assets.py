"""Raster adapter for every native asset family; no independent drawing engine."""
from pgf.domain.assets import AssetProgram, Scene, Surface
from pgf.domain.model import ACTIVE_SIZE, Frame
from .canvas import Canvas
from .renderer import finish_frame

class NativeAssets:
    def render(self, program: AssetProgram) -> Frame:
        canvas = Canvas(ACTIVE_SIZE, program.recipe)
        silhouette=canvas.silhouette_patches(program.patches)
        for patch in program.patches:
            canvas.paint_patch(patch)
        canvas.verify_silhouette(silhouette)
        return finish_frame(canvas)

class NativeScene:
    def render(self, scene: Scene) -> Surface:
        target = bytearray(scene.width*scene.height*4)
        ordered = sorted(enumerate(scene.placements), key=lambda p: (p[1].depth, p[1].origin[1], p[0]))
        for _, placement in ordered:
            frame = placement.asset.frame
            size = int(frame.size)
            x0, y0 = placement.origin
            for y in range(size):
                for x in range(size):
                    source = 4*(y*size+x)
                    if frame.rgba[source+3]:
                        dest = 4*((y0+y)*scene.width+x0+x)
                        target[dest:dest+4] = frame.rgba[source:source+4]
        return Surface(scene.width, scene.height, bytes(target))
