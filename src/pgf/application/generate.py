"""One-way candidate generation with a fail-closed native technical gate."""
from collections.abc import Callable
from dataclasses import dataclass, replace
from pgf.domain.art import CandidateRecord
from pgf.domain.model import ArtPlan, Artifact, Frame, Request
from pgf.domain.review import Assessment, assess
from .ports import KnowledgePort, RenderPort, EvidencePort
from .publication import Publication

@dataclass(frozen=True, slots=True)
class Generate:
    knowledge: KnowledgePort
    renderer: RenderPort
    reviewer: Callable[[ArtPlan, Frame], Assessment] = assess

    def execute(self, request: Request) -> Artifact:
        if not isinstance(request, Request):
            raise TypeError('Expected Request')
        plan = self.knowledge.formulate(request)
        if not isinstance(plan, ArtPlan) or plan.request != request:
            raise ValueError('Knowledge adapter violated the request contract')
        candidates: list[tuple[Artifact, Assessment]] = []
        for index in range(len(plan.candidates)):
            candidate = replace(plan, selected=index)
            frame = self.renderer.render(candidate)
            if not isinstance(frame, Frame) or frame.size != request.size:
                raise ValueError('Renderer violated native size')
            candidates.append((Artifact(candidate, frame), self.reviewer(candidate, frame)))
        passing = tuple((artifact, result) for artifact, result in candidates if all(f.count == 0 for f in result.findings))
        if not passing:
            diagnostics = '; '.join(f'{a.plan.selected}: ' + ', '.join(f'{f.category.value}={f.count}' for f in result.findings if f.count) for a, result in candidates)
            raise ValueError(f'No candidate passed native pixel lint: {diagnostics}')
        winner = min(passing, key=lambda item: (item[1].score, abs(item[0].plan.selected-plan.selected)))[0]
        trace = tuple(CandidateRecord(a.plan.selected, a.frame.digest, result.score) for a, result in candidates)
        return replace(winner, exploration=trace, alternatives=tuple(a.frame for a, _ in candidates))

@dataclass(frozen=True, slots=True)
class GenerateBatch:
    generator: Generate
    evidence: EvidencePort

    def execute(self, requests: tuple[Request, ...]) -> Publication:
        if not isinstance(requests, tuple) or not all(isinstance(r, Request) for r in requests):
            raise TypeError('Expected immutable request batch')
        if not requests:
            raise ValueError('Empty batch')
        results = tuple(self.generator.execute(r) for r in requests)
        receipt = self.evidence.publish(results)
        if not isinstance(receipt, Publication) or receipt.frame_digests != tuple(a.frame.digest for a in results):
            raise ValueError('Evidence adapter violated publication contract')
        return receipt
