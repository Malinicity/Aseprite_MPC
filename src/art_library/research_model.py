"""Immutable research metadata. These records are not executable techniques."""
from dataclasses import dataclass
from enum import Enum
import re


class ResearchId(str):
    __slots__ = ()

    def __new__(cls, value: str) -> 'ResearchId':
        if type(value) is not str or not re.fullmatch(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+', value):
            raise ValueError('Invalid research identity')
        return super().__new__(cls, value)


class ResearchKind(str, Enum):
    GENERATOR = 'generator'
    TRANSFORMER = 'transformer'
    CONSTRAINT = 'constraint'
    EVALUATOR = 'evaluator'


@dataclass(frozen=True, slots=True)
class ResearchUnit:
    id: ResearchId
    revision: int
    kind: ResearchKind
    historical_symbol: str
    principle: str
    applies: str
    preserves: str
    source: str
    evidence: str
    limitation: str
    dependencies: tuple[ResearchId, ...]
    declaration: str

    def __post_init__(self) -> None:
        if not isinstance(self.id, ResearchId) or type(self.revision) is not int or self.revision < 1:
            raise ValueError('Invalid research identity or revision')
        if not isinstance(self.kind, ResearchKind):
            raise TypeError('Expected research kind')
        if type(self.dependencies) is not tuple or not all(isinstance(d, ResearchId) for d in self.dependencies):
            raise TypeError('Expected immutable research dependencies')
        if self.id in self.dependencies or len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError('Invalid research dependencies')
        fields = (self.historical_symbol, self.principle, self.applies, self.preserves,
                  self.source, self.evidence, self.limitation, self.declaration)
        if not all(type(field) is str and field.strip() for field in fields):
            raise ValueError('Research provenance and limitations are required')
