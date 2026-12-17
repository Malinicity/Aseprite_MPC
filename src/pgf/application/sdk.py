"""Typed facade for PGF consumers, with all infrastructure supplied through ports."""
from dataclasses import dataclass
from typing import Protocol
from pgf.domain.assets import AssetSpec, NativeAsset, Clip, Motion, Surface, View, Family
from dataclasses import replace
from pgf.domain.model import Frame
from pgf.domain.runtime import Snapshot, Transaction, apply
from pgf.domain.world import WorldSpec, build_world
from pgf.domain.motion import MotionGraph, MotionState
from .assets import Produce
from .world import CompileWorld

class SnapshotStore(Protocol):
    def save_snapshot(self, snapshot: Snapshot) -> None: ...
    def load_snapshot(self) -> Snapshot: ...

class FrameStore(Protocol):
    def put(self, frame: Frame) -> str: ...
    def get(self, digest: str) -> Frame: ...

@dataclass(frozen=True, slots=True)
class Framework:
    producer: Produce
    compiler: CompileWorld
    storage: SnapshotStore
    frames: FrameStore

    def asset(self, spec: AssetSpec) -> NativeAsset:
        return self.producer.execute(spec)

    def clip(self, spec: AssetSpec, motion: Motion, ticks_per_frame: int = 6) -> Clip:
        return self.producer.animate(spec,motion,ticks_per_frame)

    def locomotion(self, spec: AssetSpec, ticks_per_frame: int = 6) -> MotionState:
        graph = MotionGraph(tuple(self.clip(spec,m,ticks_per_frame) for m in (Motion.IDLE,Motion.WALK)),
                            ((Motion.IDLE,Motion.WALK),(Motion.WALK,Motion.IDLE)))
        return MotionState(graph,Motion.IDLE)

    def world(self, spec: WorldSpec) -> Snapshot:
        return Snapshot(build_world(spec))

    def transact(self, snapshot: Snapshot, transaction: Transaction) -> Snapshot:
        return apply(snapshot,transaction)

    def map(self, snapshot: Snapshot) -> Surface:
        return self.compiler.execute(snapshot)

    def save(self, snapshot: Snapshot) -> None:
        self.storage.save_snapshot(snapshot)

    def load(self) -> Snapshot:
        return self.storage.load_snapshot()

    def views(self, spec: AssetSpec) -> tuple[NativeAsset,...]:
        if spec.family is Family.CHARACTER:
            directions=tuple(View)
        elif spec.family is Family.CREATURE:
            directions=(View.RIGHT,View.LEFT)
        else:
            directions=(View.RIGHT,)
        return tuple(self.asset(replace(spec,view=view)) for view in directions)

    def cache(self, asset: NativeAsset) -> str:
        return self.frames.put(asset.frame)

    def restore(self, spec: AssetSpec, digest: str) -> NativeAsset:
        # Identity is supplied by the consumer; the store authenticates the frame only.
        from pgf.domain.asset_review import assess_asset
        asset=NativeAsset(spec,self.frames.get(digest))
        if not assess_asset(asset).passed:
            raise ValueError('Stored frame is not valid for the requested semantic asset')
        return asset
