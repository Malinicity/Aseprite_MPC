"""Perceptual palette operators. OKLab equations from Ottosson (2020)."""
from math import sqrt
from typing import TypeAlias
from pgf.domain.model import Color, Ramp

Lab: TypeAlias = tuple[float,float,float]

def linear(v: float) -> float:
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def srgb(v: float) -> float:
    v=max(0.,min(1.,v))
    return 12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055

def lab(color: Color) -> Lab:
    r,g,b=(linear(int(color[i:i+2],16)/255) for i in (1,3,5))
    l=(.4122214708*r+.5363325363*g+.0514459929*b)**(1/3)
    m=(.2119034982*r+.6806995451*g+.1073969566*b)**(1/3)
    s=(.0883024619*r+.2817188376*g+.6299787005*b)**(1/3)
    return .2104542553*l+.7936177850*m-.0040720468*s,1.9779984951*l-2.4285922050*m+.4505937099*s,.0259040371*l+.7827717662*m-.8086757660*s

def color(value: Lab) -> Color:
    L,a,b=value
    l=(L+.3963377774*a+.2158037573*b)**3
    m=(L-.1055613458*a-.0638541728*b)**3
    s=(L-.0894841775*a-1.2914855480*b)**3
    rgb=(4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.7076147010*s)
    return Color('#'+''.join(f'{round(srgb(v)*255):02x}' for v in rgb))

def blend(a: Lab,b: Lab,t: float) -> Lab:
    return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t,a[2]*(1-t)+b[2]*t)

def ramp(base: Color, shadow: Color, light: Color) -> Ramp:
    mid,lo,hi=lab(base),lab(shadow),lab(light)
    return color(blend(mid,lo,.72)),color(blend(mid,lo,.38)),base,color(blend(mid,hi,.32)),color(blend(mid,hi,.63))

def distance(a: Color,b: Color) -> float:
    left, right = lab(a), lab(b)
    dl, da, db = (left[0] - right[0], left[1] - right[1], left[2] - right[2])
    return sqrt(dl * dl + da * da + db * db)

def coalesce(ramps: tuple[Ramp,...], threshold: float=.035) -> tuple[Ramp,...]:
    """Greedy global sharing only between same-value slots. Preserve per-ramp ordering and uniqueness."""
    chosen: list[Ramp]=[]
    for source in ramps:
        values=list(source)
        for i,c in enumerate(source):
            candidates=tuple(r[i] for r in chosen if r[i] not in values)
            if not candidates: continue
            target=min(candidates,key=lambda v:distance(c,v))
            if distance(c,target)>threshold: continue
            L=lab(target)[0]
            if (i==0 or L>lab(values[i-1])[0]) and (i==4 or L<lab(values[i+1])[0]):
                values[i]=target
        chosen.append((values[0],values[1],values[2],values[3],values[4]))
    return tuple(chosen)
