"""Asset generation, deterministic clips and bounded scene orchestration."""
from dataclasses import dataclass
from typing import Protocol
from pgf.domain.assets import AssetSpec, AssetProgram, Family, Motion, NativeAsset, Clip, Scene, Surface, Placement, Bundle
from pgf.domain.asset_review import assess_asset
from pgf.domain.model import Frame, Design
from pgf.domain.world import World, Terrain, WorldSpec, build_world
from pgf.domain.audio import Audio, Sound, SoundSpec, synthesize
from pgf.domain.lighting import Light, illuminate

class AssetKnowledge(Protocol):
    def formulate(self,spec: AssetSpec,motion: Motion | None=None,phase: int=0) -> AssetProgram: ...

class AssetRender(Protocol):
    def render(self,program: AssetProgram) -> Frame: ...

class SceneRender(Protocol):
    def render(self,scene: Scene) -> Surface: ...

@dataclass(frozen=True, slots=True)
class Produce:
    knowledge: AssetKnowledge
    renderer: AssetRender
    def execute(self,spec: AssetSpec,motion: Motion | None=None,phase: int=0) -> NativeAsset:
        program=self.knowledge.formulate(spec,motion,phase)
        if program.spec!=spec:
            raise ValueError('Knowledge changed asset identity')
        # The asset records the expression its program drew when that is not the character's
        # own (the blink), so every review of the frame judges it against what it shows.
        drawn=program.recipe.expression
        asset=NativeAsset(spec,self.renderer.render(program),None if drawn is spec.design.expression else drawn)
        review=assess_asset(asset)
        if not review.passed:
            raise ValueError('Native asset QA: '+str(review.findings))
        return asset
    def animate(self,spec: AssetSpec,motion: Motion,ticks_per_frame: int=6) -> Clip:
        if not isinstance(motion,Motion):
            raise TypeError('Expected Motion')
        if motion is Motion.IDLE and spec.family not in (Family.CHARACTER,Family.CREATURE):
            raise ValueError('Idle is reserved for living assets')
        frames=tuple(self.execute(spec,motion,phase) for phase in range(8))
        return Clip(motion,frames,ticks_per_frame)

    def world_scene(self,world: World) -> Scene:
        if world.spec.width>20 or world.spec.height>20:
            raise ValueError('Scene viewport limited to 20x20 native assets')
        # Deterministic per-cell seed; foreground uses the same authored asset library.
        placements: list[Placement]=[]
        for y in range(world.spec.height):
            for x in range(world.spec.width):
                seed=(world.spec.seed+((y*world.spec.width+x+1)*0x9E3779B97F4A7C15))%(2**64)
                terrain=world.terrain((x,y))
                origin=(x*80,y*80)
                ground=self.execute(AssetSpec(Family.TERRAIN,seed))
                placements.append(Placement(ground,origin,0))
                family={Terrain.WOODS:Family.FLORA,Terrain.ROCK:Family.ENVIRONMENT,Terrain.WATER:Family.ENVIRONMENT}.get(terrain)
                if family is not None:
                    placements.append(Placement(self.execute(AssetSpec(family,seed)),origin,1))
        return Scene((world.spec.width-1)*80+96,(world.spec.height-1)*80+96,tuple(placements))

class ProductionEvidence(Protocol):
    def publish_bundle(self,bundle: Bundle,audio: tuple[Audio,...]) -> str: ...

class ProductionPort(Protocol):
    def execute(self,seed: int,designs: tuple[Design,...]) -> str: ...

@dataclass(frozen=True,slots=True)
class Production:
    producer: Produce
    scene_renderer: SceneRender
    evidence: ProductionEvidence
    def execute(self,seed: int,designs: tuple[Design,...]) -> str:
        if not designs or not all(isinstance(d,Design) for d in designs):
            raise ValueError('Expected character design corpus')
        character_specs=tuple(AssetSpec(Family.CHARACTER,seed,d) for d in designs)
        other_specs=tuple(AssetSpec(f,seed) for f in Family if f is not Family.CHARACTER)
        specs=character_specs+other_specs
        assets=tuple(self.producer.execute(spec) for spec in specs)
        prop_spec=AssetSpec(Family.PROP,seed)
        lit=illuminate(self.producer.knowledge.formulate(prop_spec),Light((47,45),25,2))
        lit_asset=NativeAsset(prop_spec,self.producer.renderer.render(lit))
        if not assess_asset(lit_asset).passed:
            raise ValueError('Lit asset failed QA')
        clips=tuple(self.producer.animate(spec,motion) for spec in (*character_specs,AssetSpec(Family.CREATURE,seed)) for motion in (Motion.IDLE,Motion.WALK))
        clips+= (self.producer.animate(AssetSpec(Family.EFFECT,seed),Motion.PULSE),)
        world=build_world(WorldSpec(3,3,seed))
        scene=self.scene_renderer.render(self.producer.world_scene(world))
        bundle=Bundle((*assets,lit_asset),clips,scene,world.digest)
        audio=tuple(synthesize(SoundSpec(kind,seed)) for kind in Sound)
        return self.evidence.publish_bundle(bundle,audio)
