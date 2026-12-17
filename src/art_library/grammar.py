"""Execute immutable SAL drawing programs through the semantic painter port."""
from dataclasses import dataclass
from pgf.domain.art import Stage
from pgf.domain.drawing import Painter2D
from pgf.domain.model import ArtPlan

@dataclass(frozen=True, slots=True)
class CharacterIllustration:
    def body(self, painter: Painter2D, plan: ArtPlan) -> None:
        for patch in plan.candidates[plan.selected].patches:
            if patch.stage is not Stage.IDENTITY:
                painter.paint_patch(patch)

    def head(self, painter: Painter2D, plan: ArtPlan) -> None:
        for patch in plan.candidates[plan.selected].patches:
            if patch.stage is Stage.IDENTITY:
                painter.paint_patch(patch)
