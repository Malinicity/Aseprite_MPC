"""Semantic direction and constrained planar anatomical landmarks."""
from pgf.domain.art import Intent, ShapeLanguage, Costume
from pgf.domain.model import Design, Role
from pgf.domain.semantics import Region as R

def intention(design: Design, variant: int) -> Intent:
    variation=(variant-1)*.65
    if design.role is Role.SCOUT:
        return Intent(ShapeLanguage.ANGULAR,Costume.TRAVEL,R.HEAD,.85,3.5+variation,-2.2+variation)
    if design.role is Role.ARTISAN:
        return Intent(ShapeLanguage.CURVED,Costume.WORKSHOP,R.HAND,1.0,1.8+variation,1.0+variation)
    return Intent(ShapeLanguage.BLOCK,Costume.GUARD,R.HEAD,1.12,2.4+variation,-.5+variation)

