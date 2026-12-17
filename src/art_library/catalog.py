"""Executable native grid knowledge, separate from frozen research declarations."""
from dataclasses import dataclass
from typing import Final
from pgf.domain.model import ArtPlan, Request, Technique
from .operators import formulate_recipe
from .intent import intention
from .pixel_grid import compose_grid

@dataclass(frozen=True, slots=True)
class KnowledgeUnit:
    id: Technique
    revision: int
    dependencies: tuple[Technique, ...]
    intent: str
    source: str
    preserves: str
    limitation: str

    def __post_init__(self) -> None:
        if not isinstance(self.id, Technique) or type(self.revision) is not int or self.revision < 1:
            raise ValueError('Invalid knowledge identity')
        if type(self.dependencies) is not tuple or not all(isinstance(t, Technique) for t in self.dependencies):
            raise TypeError('Expected immutable technique dependencies')
        if self.id in self.dependencies or len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError('Invalid knowledge dependencies')
        if not all(type(v) is str and v.strip() for v in (self.intent,self.source,self.preserves,self.limitation)):
            raise ValueError('Knowledge provenance and intent required')

UNITS: Final[tuple[KnowledgeUnit,...]] = (
    KnowledgeUnit(Technique.INTENT,2,(),'Role to shape language, costume and focal priority','Original PGF role profiles','Semantic design intent','Three role profiles'),
    KnowledgeUnit(Technique.PROPORTION,3,(Technique.INTENT,),'Native cell anchors and authored anatomical parts','PGF art bible','Discrete morphology','Limited profile variation'),
    KnowledgeUnit(Technique.GESTURE,2,(Technique.PROPORTION,),'Two-link pose solver with integer output pivots','Analytic planar IK','Segment lengths and end targets','Idle poses only'),
    KnowledgeUnit(Technique.SILHOUETTE,2,(Technique.GESTURE,),'Native stamp and brush silhouette','PGF pixel tools','Connected masses','One view'),
    KnowledgeUnit(Technique.PALETTE,3,(),'Perceptual material ramps','Ottosson OKLab','Five ordered material tones','Bounded color sharing'),
    KnowledgeUnit(Technique.BODY,2,(Technique.SILHOUETTE,Technique.PALETTE),'Discrete limbs, clothing and hands','Original PGF pixel stamps','Layer and material identity','Limited garment profiles'),
    KnowledgeUnit(Technique.FACE,2,(Technique.BODY,),'Authored skull, eyes, hair and facial marks','Original PGF pixel stamps','Reserved facial cells','Limited expression library'),
    KnowledgeUnit(Technique.CLUSTER,2,(Technique.FACE,),'Native orphan correction and outline','PGF pixel review','Semantic ownership','No aesthetic certification'),
)

class SemanticArtLibrary:
    def formulate(self, request: Request) -> ArtPlan:
        resolved: list[Technique] = []
        for unit in UNITS:
            if unit.id in resolved or not set(unit.dependencies).issubset(resolved):
                raise ValueError('Invalid SAL dependency graph')
            resolved.append(unit.id)
        candidates = tuple(compose_grid(request.design, intention(request.design, i), i) for i in range(3))
        return ArtPlan(request, formulate_recipe(request), tuple(resolved), candidates, 1)
