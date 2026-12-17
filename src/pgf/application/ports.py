"""Outbound ports owned by the application, not by infrastructure."""
from typing import Protocol
from pgf.domain.model import ArtPlan, Artifact, Frame, Request
from .publication import Publication

class KnowledgePort(Protocol):
    def formulate(self, request: Request) -> ArtPlan: ...

class RenderPort(Protocol):
    def render(self, plan: ArtPlan) -> Frame: ...

class EvidencePort(Protocol):
    def publish(self, artifacts: tuple[Artifact, ...]) -> Publication: ...


class BatchPort(Protocol):
    def execute(self, requests: tuple[Request, ...]) -> Publication: ...
