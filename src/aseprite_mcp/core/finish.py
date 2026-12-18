"""How worked a small character sprite is, against the measured quality target.

The bands come from seven finished 33 to 44 px RPG sprites measured with this same code
(`master_skill/references/visual-targets.md`). They catch what keeps a sprite looking like a
blocky toy: too much mass, a light and even value, one black line all round, and big areas of
a single tone where the target has pixels placed one by one. They cannot say that a drawing is
good: a figure inside every band can still be badly drawn. Pure: no Aseprite.
"""

from __future__ import annotations

from .ramps import to_oklab

MIN_HEIGHT, MAX_HEIGHT = 31, 48   # adults; a child is wider for its height
BLACK, DARK = 0.25, 0.35

# metric: (low, high, what to do when below, what to do when above)
BANDS = {
    "mass": (0.25, 0.44,
             "too thin: give the cloth, hair or cape more mass",
             "too bulky: narrow the torso to 8 to 10 px, open air under the arms and between the legs "
             "(a robe or a large prop also counts as mass)"),
    "median_light": (0.28, 0.50,
                     "too dark to read: raise the base tones",
                     "too light: use the two darkest tones of each material much more"),
    "dark_share": (0.34, 0.65,
                   "too few dark pixels: deepen folds, the far side and the overlaps",
                   "too many dark pixels: open some planes to the light"),
    "chroma": (0.02, 0.07,
               "nearly grey: give one material a clear colour",
               "too saturated: mute the materials and keep one accent"),
    "black_edge": (0.42, 0.88,
                   "the outline is weak: close the shadow side with ink",
                   "one black line all round: tint the lit side (outline_style='material')"),
    # the target starts at 0.44; the bar is lower because a checker pattern reaches any number
    # and looks worse than clean folds
    "placed": (0.34, 0.72,
               "flat areas: too few placed pixels; add long folds, seams, a hem, hair strands "
               "(never a checker pattern, which raises this number and looks worse)",
               "noisy: join loose pixels into clusters"),
    "woven": (0.0, 0.12,
              "",
              "alternating pixels read as knitting: comb hair and cloth with `strands`"),
    "colours": (24, 50,
                "few tones: four or five per material",
                "too many colours: share ramps between materials"),
}


def measure(pixels: dict[tuple[int, int], tuple[int, int, int]]) -> dict:
    """The figure's numbers: mass for its height, light, colour, edge and placed pixels."""
    if not pixels:
        return {}
    xs, ys = [x for x, _ in pixels], [y for _, y in pixels]
    width, height = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    lab = {c: to_oklab(c) for c in set(pixels.values())}
    light = sorted(lab[c][0] for c in pixels.values())
    count = len(pixels)
    edge = black = placed = woven = 0
    for (x, y), colour in pixels.items():
        near = [pixels.get(n) for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))]
        placed += colour not in near
        # alone in its row and column, with its own tone on two or more diagonals
        woven += colour not in near and sum(
            pixels.get(n) == colour for n in ((x+1, y+1), (x-1, y-1), (x+1, y-1), (x-1, y+1))) > 1
        if None in near:
            edge += 1
            black += lab[colour][0] < BLACK
    return {
        "width": width, "height": height, "pixels": count,
        "mass": round(count / height ** 2, 3),
        "median_light": round(light[count // 2], 3),
        "dark_share": round(sum(v < DARK for v in light) / count, 3),
        "chroma": round(sum((lab[c][1] ** 2 + lab[c][2] ** 2) ** 0.5 for c in pixels.values()) / count, 3),
        "black_edge": round(black / edge, 3),
        "placed": round(placed / count, 3),
        "woven": round(woven / count, 3),
        "colours": len(lab),
    }


def report(pixels: dict[tuple[int, int], tuple[int, int, int]]) -> dict:
    """The numbers, which ones leave their band, and one line of advice for each."""
    found = measure(pixels)
    outside: dict[str, list] = {}
    fix: list[str] = []
    if found and MIN_HEIGHT <= found["height"] <= MAX_HEIGHT:
        for name, (low, high, below, above) in BANDS.items():
            if not low <= found[name] <= high:
                outside[name] = [low, high]
                fix.append(below if found[name] < low else above)
    return {**found, "outside": outside, "fix": fix}
