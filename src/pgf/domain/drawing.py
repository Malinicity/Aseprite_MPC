"""Native drawing port: immutable semantic paint operations cross the boundary."""
from typing import Protocol
from .art import PixelPatch
from .model import ArtPlan

class Painter2D(Protocol):
    def paint_patch(self, patch: PixelPatch) -> None: ...

class IllustrationPort(Protocol):
    def body(self, painter: Painter2D, plan: ArtPlan) -> None: ...
    def head(self, painter: Painter2D, plan: ArtPlan) -> None: ...
