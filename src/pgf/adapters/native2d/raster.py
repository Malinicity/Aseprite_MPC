"""Typed native scratch raster; semantic IDs are owned by the domain."""
from dataclasses import dataclass
from typing import TypeAlias
import numpy as np
from numpy.typing import NDArray
from PIL import Image
from pgf.domain.semantics import Region, Material

U8: TypeAlias = NDArray[np.uint8]
U16: TypeAlias = NDArray[np.uint16]
I8: TypeAlias = NDArray[np.int8]
Mask: TypeAlias = NDArray[np.bool_]

@dataclass(slots=True)
class Raster:
    region: U8
    material: U8
    layer: U16
    value: I8
    protected: Mask
    instance: U16

    def validate(self, im: Image.Image) -> bool:
        if im.mode != 'RGBA':
            return False
        a = np.frombuffer(im.tobytes(),dtype=np.uint8).reshape(im.height,im.width,4)
        if a.ndim != 3 or a.shape[-1] != 4 or a.dtype != np.uint8 or not np.isin(a[...,3],[0,255]).all():
            return False
        m = a[...,3] > 0
        fields = ((self.region,np.uint8),(self.material,np.uint8),(self.layer,np.uint16),(self.value,np.int8),(self.protected,np.bool_),(self.instance,np.uint16))
        if any(v.shape != m.shape or v.dtype != dtype for v,dtype in fields):
            return False
        if not np.isin(self.region,[int(x) for x in Region]).all() or not np.isin(self.material,[int(x) for x in Material]).all():
            return False
        if np.any((self.value < -1) | (self.value > 4)) or np.any(self.value[~m] != -1) or np.any(self.value[m] < 0):
            return False
        return bool(np.array_equal(m,self.region>0) and np.array_equal(m,self.material>0) and np.array_equal(m,self.layer>0) and np.array_equal(m,self.instance>0) and not (self.protected & ~m).any())
