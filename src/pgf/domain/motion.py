"""Deterministic motion transition graphs over native authored clips."""
from dataclasses import dataclass
from .assets import Clip, Motion, NativeAsset

@dataclass(frozen=True, slots=True)
class MotionGraph:
    clips: tuple[Clip, ...]
    links: tuple[tuple[Motion, Motion], ...]

    def __post_init__(self) -> None:
        if type(self.clips) is not tuple or not self.clips or not all(isinstance(c, Clip) for c in self.clips):
            raise ValueError('Expected immutable clip graph')
        if len({c.motion for c in self.clips}) != len(self.clips):
            raise ValueError('Duplicate motion state')
        if any(c.frames[0].spec != self.clips[0].frames[0].spec for c in self.clips):
            raise ValueError('Motion graph changed asset identity')
        if type(self.links) is not tuple or len(set(self.links)) != len(self.links):
            raise ValueError('Invalid transition graph')
        for source,target in self.links:
            if source is target:
                raise ValueError('Redundant self transition')
            a,b=self.clip(source),self.clip(target)
            if not {f.frame.digest for f in a.frames}.intersection(f.frame.digest for f in b.frames):
                raise ValueError('Transition has no shared authored contact pose')

    def clip(self, motion: Motion) -> Clip:
        for clip in self.clips:
            if clip.motion is motion:
                return clip
        raise ValueError('Unknown motion state')

@dataclass(frozen=True, slots=True)
class MotionState:
    graph: MotionGraph
    motion: Motion
    tick: int = 0
    queued: Motion | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.graph, MotionGraph) or type(self.tick) is not int or self.tick < 0:
            raise ValueError('Invalid motion state')
        self.graph.clip(self.motion)
        if self.queued is not None and (self.motion,self.queued) not in self.graph.links:
            raise ValueError('Unlinked motion transition')

    @property
    def frame(self) -> NativeAsset:
        return self.graph.clip(self.motion).at(self.tick)

    def request(self, target: Motion) -> 'MotionState':
        if target is self.motion:
            return MotionState(self.graph,self.motion,self.tick)
        if (self.motion,target) not in self.graph.links:
            raise ValueError('Transition not permitted')
        return MotionState(self.graph,self.motion,self.tick,target)

    def advance(self, ticks: int = 1) -> 'MotionState':
        if type(ticks) is not int or ticks < 0:
            raise ValueError('Expected nonnegative logical ticks')
        source = self.graph.clip(self.motion)
        if self.queued is None or ticks == 0:
            return MotionState(self.graph,self.motion,self.tick+ticks,self.queued)
        target = self.graph.clip(self.queued)
        target_frames = {frame.frame.digest: i for i,frame in reversed(tuple(enumerate(target.frames)))}
        period = len(source.frames)*source.ticks_per_frame
        for step in range(1,min(ticks,period)+1):
            tick = self.tick+step
            if tick%source.ticks_per_frame:
                continue
            match = target_frames.get(source.at(tick).frame.digest)
            if match is not None:
                return MotionState(self.graph,self.queued,match*target.ticks_per_frame+ticks-step)
        return MotionState(self.graph,self.motion,self.tick+ticks,self.queued)
