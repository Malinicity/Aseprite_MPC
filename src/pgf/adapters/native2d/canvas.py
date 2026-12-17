from collections.abc import Mapping
from typing import Final
from types import MappingProxyType
import numpy as np
from PIL import Image
from pgf.domain.model import ACTIVE_SIZE, Color, Ramp, Recipe, Size
from pgf.domain.art import Composition, PixelPatch
from pgf.domain.semantics import MaterialSlot as Slot, Shade, Region as R, Material as M
from .raster import Raster, Mask, U8
from .clusters import remove_orphans

INK: Final[Ramp] = (Color('#29232d'),Color('#342b38'),Color('#443540'),Color('#635362'),Color('#887987'))
MATERIAL: Final[Mapping[Slot,M]] = MappingProxyType({Slot.HAIR:M.HAIR,Slot.SKIN:M.SKIN,Slot.COAT:M.CLOTH,Slot.PANTS:M.TROUSERS,Slot.LEATHER:M.LEATHER,Slot.CREAM:M.CLOTH,Slot.SCARF:M.CLOTH,Slot.METAL:M.METAL,Slot.GEM:M.MARKING,Slot.INK:M.INK})

def palette_for(recipe: Recipe, slot: Slot) -> Ramp:
    return {Slot.HAIR:recipe.hair,Slot.SKIN:recipe.skin,Slot.COAT:recipe.coat,Slot.PANTS:recipe.pants,Slot.LEATHER:recipe.leather,Slot.CREAM:recipe.cream,Slot.SCARF:recipe.scarf,Slot.METAL:recipe.metal,Slot.GEM:recipe.gem,Slot.INK:INK}[slot]

class Canvas:
    def __init__(self, native_size: Size, recipe: Recipe) -> None:
        if native_size is not ACTIVE_SIZE or recipe.coverage:
            raise ValueError('Only the 96 px native grid is active')
        size=int(native_size)
        self.size=size;self.recipe=recipe;self.clock=0;self.a: U8=np.zeros((size,size,4),np.uint8)
        shape=(size,size);self.r=Raster(np.zeros(shape,np.uint8),np.zeros(shape,np.uint8),np.zeros(shape,np.uint16),np.full(shape,-1,np.int8),np.zeros(shape,np.bool_),np.zeros(shape,np.uint16))
    def operation_mask(self, patch: PixelPatch) -> Mask:
        if not isinstance(patch, PixelPatch):
            raise TypeError('Only native pixel operations may be drawn')
        mask = np.zeros((self.size, self.size), dtype=np.bool_)
        for x, y in patch.cells:
            if not (0 <= x < self.size and 0 <= y < self.size):
                raise ValueError('Native cell outside frame')
            mask[y, x] = True
        return mask
    def paint(self, mask: Mask, region: R, mat: Slot, tone: Shade, instance: int | None=None) -> None:
        if not isinstance(region,R) or region is R.NONE or not isinstance(mat,Slot) or type(tone) is not int or not 0<=tone<=4:
            raise TypeError('Invalid semantic paint operation')
        if instance is not None and (type(instance) is not int or not 1<=instance<=65535): raise ValueError('Invalid instance')
        if mask.shape != (self.size,self.size) or mask.dtype != np.bool_:
            raise ValueError('Invalid native mask')
        if self.clock >= 65535:
            raise OverflowError('Semantic layer budget exhausted')
        self.clock+=1;palette=palette_for(self.recipe,mat); color=palette[tone]; self.a[mask]=(int(color[1:3],16),int(color[3:5],16),int(color[5:7],16),255);r=self.r
        r.region[mask]=region;r.material[mask]=MATERIAL[mat];r.layer[mask]=self.clock;r.value[mask]=tone;r.protected[mask]=region in (R.EYE,R.BROW,R.MOUTH,R.NOSE);r.instance[mask]=instance or int(region)*32+int(MATERIAL[mat])
    def paint_patch(self, patch: PixelPatch) -> None:
        mask=self.operation_mask(patch)
        if patch.within:
            allowed = (self.a[:,:,3]>0)&np.isin(self.r.region,patch.within)
            if np.any(mask & ~allowed):
                raise ValueError(f'Native {patch.region.name} stamp violates semantic ownership')
            mask &= allowed
        if np.any(mask & self.r.protected & (self.r.region != patch.region)):
            raise ValueError('Pixel operation overwrites a protected facial cell')
        # Base patches own distinct instances; same-region/material planes inherit their visible owner.
        inherited=mask&(self.r.region==patch.region)&(self.r.material==MATERIAL[patch.material]) if patch.within else np.zeros(mask.shape,dtype=np.bool_)
        previous=self.r.instance[inherited].copy()
        self.paint(mask,patch.region,patch.material,patch.shade,self.clock+1)
        self.r.instance[inherited]=previous

    def silhouette(self, composition: Composition) -> Mask:
        """Union of authored cells before value and material assignment."""
        return self.silhouette_patches(composition.patches)

    def silhouette_patches(self, patches: tuple[PixelPatch, ...]) -> Mask:
        result=np.zeros((self.size,self.size),dtype=np.bool_)
        for patch in patches:
            if not patch.within:
                result |= self.operation_mask(patch)
        return result

    def verify_silhouette(self, silhouette: Mask) -> None:
        if not np.array_equal(silhouette,self.a[:,:,3]>0):
            raise ValueError('Illustration changed the pre-color silhouette')

    def clean_clusters(self) -> int:
        return remove_orphans(self.a,self.r)

    def finish(self) -> tuple[Image.Image,Raster]:
        if self.recipe.cluster_cleanup:self.clean_clusters()
        # One outer silhouette edge only. Top rim uses a chromatic dark tone.
        m=self.a[:,:,3]>0; p=np.pad(m,1);adj=p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:];outer=adj&~m
        self.paint(outer,R.OUTLINE,Slot.INK,0)
        top=outer & p[2:,1:-1] & ~p[:-2,1:-1]
        self.paint(top,R.OUTLINE,Slot.INK,1)
        # Use existing material ramp colors only: no new colors at silhouette edges.
        groups: dict[Slot, Mask]={}
        for row in np.argwhere(outer & top):
            y,x=int(row[0]),int(row[1])
            yy,xx=y+1,x
            if yy>=self.size or not m[yy,xx]: continue
            rgb=tuple(int(v) for v in self.a[yy,xx,:3])
            for slot in Slot:
                if MATERIAL[slot]!=self.r.material[yy,xx]: continue
                palette=palette_for(self.recipe,slot)
                if any(rgb==(int(c[1:3],16),int(c[3:5],16),int(c[5:7],16)) for c in palette):
                    if slot not in groups: groups[slot]=np.zeros(m.shape,dtype=np.bool_)
                    groups[slot][y,x]=True
                    break
        for slot,mask in groups.items(): self.paint(mask,R.OUTLINE,slot,0)
        return Image.fromarray(self.a),self.r
