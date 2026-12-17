"""Continuous two-link pose mathematics only; no drawing operations."""
from math import hypot, sqrt
from pgf.domain.art import Vec

def add(a: Vec, b: Vec) -> Vec:
    return a[0]+b[0], a[1]+b[1]

def sub(a: Vec, b: Vec) -> Vec:
    return a[0]-b[0], a[1]-b[1]

def scale(a: Vec, s: float) -> Vec:
    return a[0]*s, a[1]*s

def bend_joint(start: Vec, end: Vec, first: float, second: float, side: float) -> Vec:
    """Analytic 2-link planar IK. Reject targets outside the reach envelope."""
    delta=sub(end,start); d=hypot(*delta)
    if not abs(first-second)<d<first+second:
        raise ValueError('Unreachable two-link target')
    along=(first*first-second*second+d*d)/(2*d)
    across=sqrt(max(0.,first*first-along*along))
    u=scale(delta,1/d); n=(-u[1],u[0])
    return add(start,add(scale(u,along),scale(n,across*side)))
