"""Native art direction and perceptual material composition."""
from pgf.domain.model import Color, Recipe, Request, Role
from .color import ramp, coalesce


def formulate_recipe(request: Request) -> Recipe:
    d=request.design
    shadow=Color('#292235'); light=Color('#f4e1b8')
    metal=Color('#8799a7') if d.role is Role.WARDEN else Color('#bd9258')
    coat,hair,skin,scarf,pants,leather,cream,metal_ramp,gem=coalesce((
        ramp(d.cloth,shadow,light),
        ramp(d.hair,shadow,Color('#d5ad80')),
        ramp(d.skin,Color('#663b52'),Color('#ffe5b6')),
        ramp(d.accent,Color('#57354e'),light),
        ramp(d.trousers,shadow,Color('#b4b2c4')),
        ramp(d.leather,Color('#362439'),Color('#e0b382')),
        ramp(Color('#d4bc98'),Color('#604956'),Color('#fff4da')),
        ramp(metal,Color('#394653'),Color('#f3f3df')),
        ramp(Color('#4eafa7'),Color('#24495e'),Color('#dcffdb')),
    ))
    return Recipe(coat,hair,skin,scarf,pants,leather,cream,metal_ramp,gem,d.expression,d.hair_style,False,request.cluster_cleanup)
