"""Native pixel rendering adapter; the artistic program is injected."""
from dataclasses import dataclass

from pgf.domain.drawing import IllustrationPort
from pgf.domain.model import ArtPlan, Frame, Size, Technique

from .canvas import Canvas


@dataclass(frozen=True, slots=True)
class Native2D:
    illustration: IllustrationPort

    def render(self, plan: ArtPlan) -> Frame:
        if not isinstance(plan, ArtPlan):
            raise TypeError('Expected ArtPlan')
        canvas = Canvas(plan.request.size, plan.recipe)
        silhouette = canvas.silhouette(plan.candidates[plan.selected])
        for technique in plan.techniques:
            if technique in (Technique.INTENT, Technique.PROPORTION, Technique.GESTURE, Technique.SILHOUETTE, Technique.PALETTE):
                # Consumed by the SAL when formulating the immutable recipe.
                continue
            if technique is Technique.BODY:
                self.illustration.body(canvas, plan)
            elif technique is Technique.FACE:
                self.illustration.head(canvas, plan)
            elif technique is Technique.CLUSTER:
                canvas.verify_silhouette(silhouette)
                return finish_frame(canvas)
            else:
                raise ValueError(f'Unsupported technique: {technique}')
        raise ValueError('No final raster operator')


def finish_frame(canvas: Canvas) -> Frame:
    image, raster = canvas.finish()
    if not raster.validate(image):
        raise ValueError('Invalid semantic raster')
    return Frame(
        size=Size(canvas.size),
        rgba=image.tobytes(),
        region=raster.region.astype('u1').tobytes(),
        material=raster.material.astype('u1').tobytes(),
        layer=raster.layer.astype('<u2').tobytes(),
        value=raster.value.astype('i1').tobytes(),
        protected=raster.protected.astype('u1').tobytes(),
        instance=raster.instance.astype('<u2').tobytes(),
    )
