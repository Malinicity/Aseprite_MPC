"""Grid-native orphan cleanup with the exact domain lint predicate."""
from collections import Counter
from pgf.domain.pixel_review import orphan_neighbors
from .raster import Raster, U8

def remove_orphans(rgba: U8, raster: Raster) -> int:
    """Resolve the same defect the domain reports, without changing semantic ownership.

    Each edit introduces at least one equal-color same-owner edge and destroys none,
    so the finite grid converges even when nearby clusters interact.
    """
    n = int(rgba.shape[0])
    regions = raster.region.tobytes()
    protected = raster.protected.tobytes()
    owners = raster.instance.astype('<u2').tobytes()
    occupied = tuple(i for i, region in enumerate(regions) if region)
    changes = 0
    while True:
        original = rgba.tobytes()
        candidates = tuple(i for i in occupied if orphan_neighbors(i, n, regions, protected, owners, original))
        if not candidates:
            return changes
        for i in candidates:
            current = rgba.tobytes()
            same = orphan_neighbors(i, n, regions, protected, owners, current)
            if not same:
                continue
            votes = Counter(current[4 * j:4 * j + 3] for j in same)
            color = min(votes, key=lambda rgb: (-votes[rgb], rgb))
            target = next(j for j in same if current[4 * j:4 * j + 3] == color)
            y, x = divmod(i, n)
            ty, tx = divmod(target, n)
            rgba[y, x] = rgba[ty, tx]
            raster.value[y, x] = raster.value[ty, tx]
            changes += 1
