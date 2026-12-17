"""Deterministic procedural sound, using integer phase and envelope synthesis."""
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256

class Sound(str,Enum):
    STEP='step'
    SPARK='spark'
    CHIME='chime'

@dataclass(frozen=True,slots=True)
class SoundSpec:
    kind: Sound
    seed: int=0
    duration_ms: int=240
    rate: int=22050
    def __post_init__(self) -> None:
        if type(self.rate) is not int or not isinstance(self.kind,Sound) or type(self.seed) is not int or not 0<=self.seed<2**64 or type(self.duration_ms) is not int or not 20<=self.duration_ms<=4000 or self.rate not in (22050,44100):
            raise ValueError('Invalid audio request')

@dataclass(frozen=True,slots=True)
class Audio:
    spec: SoundSpec
    pcm: bytes
    def __post_init__(self) -> None:
        if not isinstance(self.spec,SoundSpec) or type(self.pcm) is not bytes or len(self.pcm)!=2*(self.spec.rate*self.spec.duration_ms//1000):
            raise ValueError('Invalid PCM payload')

def synthesize(spec: SoundSpec) -> Audio:
    n=spec.rate*spec.duration_ms//1000
    base={Sound.STEP:95,Sound.SPARK:440,Sound.CHIME:660}[spec.kind]
    seed=spec.seed.to_bytes(8,'little');noise=0
    samples=bytearray()
    def triangle(frequency: int,index: int) -> int:
        phase=(frequency*index*65536//spec.rate)%65536
        return 32767-2*abs(phase-32768)
    for i in range(n):
        if i%16==0:
            noise=int.from_bytes(sha256(seed+(i//16).to_bytes(4,'little')).digest()[:2],'little')-32768
        attack=min(1024,i*1024//max(1,n//20));decay=(n-i)*1024//n
        fundamental=triangle(base,i)
        overtone=triangle(base*3//2 if spec.kind is Sound.CHIME else base*2,i)
        signal=((fundamental*45+noise*45) if spec.kind is Sound.STEP else
                (fundamental*55+overtone*22+noise*10) if spec.kind is Sound.SPARK else
                (fundamental*65+overtone*20))//100
        sample=signal*attack*decay*decay//(1024**3)
        samples.extend(sample.to_bytes(2,'little',signed=True))
    return Audio(spec,bytes(samples))
