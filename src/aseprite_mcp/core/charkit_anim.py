"""Idle and walk cycles for the rigged parts of the character kit (`charkit.build(rig=True)`).

A cycle is the list of frames `partpix.animate` takes: whole groups moved by a pixel or two,
so the figure keeps every pixel it was drawn with. The first idle frame is the figure as drawn.
"""

from __future__ import annotations

# one idle breath: (body, head, hands) drop in px, and how long it holds in ms
_IDLE = ((0, 0, 0, 260), (1, 0, 0, 180), (1, 1, 1, 260), (1, 1, 1, 110), (0, 1, 1, 180))
_BLINK = 3                                   # the idle frame with closed eyes

# front and back walk: the left foot's lift; the right one does the same three frames later
_LIFT = (0, -2, -1, 0, 0, 0)
_BOB = (1, 0, 0, 1, 0, 0)
_SWING = (0, 1, 1, 0, -1, -1)
# side walk: how far the near foot is from where it was drawn, and its lift
_STRIDE = (4, 2, 0, -2, 0, 2)
_STRIDE_LIFT = (0, 0, 0, 0, -2, -1)
_FAR_STRIDE = (-4, -2, 0, 2, 0, -2)
_FAR_LIFT = (0, -2, -1, 0, 0, 0)
_HANDS = (-2, -1, 0, 0, 0, -1)                # never past where the weapon was drawn
_SWAY = (0, -1, -1, 0, -1, -1)
WALK_MS = 120

_HEAD = ("face", "eyes", "lids", "hair", "hair-back", "head", "ears", "hat", "beard")
_BODY = ("body", "armour", "quiver", "cape", "tail")


def _half(value: int) -> int:
    """Half a step, rounded away from zero, so a knee follows its foot."""
    return (value + 1) // 2 if value >= 0 else -((1 - value) // 2)


class _Frame:
    def __init__(self, groups: set[str]) -> None:
        self.groups = groups
        self.move: dict[str, list[int]] = {}

    def add(self, names, dx: int = 0, dy: int = 0) -> None:
        for name in names:
            if name in self.groups and (dx or dy):
                old = self.move.get(name, [0, 0])
                self.move[name] = [old[0] + dx, old[1] + dy]

    def done(self, duration: int, hidden: list[str]) -> dict:
        return {"move": self.move, "hide": [n for n in hidden if n in self.groups],
                "duration": duration}


def _held(view: str, role: str) -> tuple[str, ...]:
    """The groups that travel with the hand holding the weapon."""
    if view == "side":
        return ("hand-near", "weapon")
    return ("arm-right", "weapon") if view == "front" else ("arm-left", "weapon")


def animations(parts: list[dict], view: str = "front", role: str = "villager") -> dict[str, list[dict]]:
    """{"idle": [...], "walk": [...]} for the rigged parts of one view."""
    groups = {p["name"] for p in parts if "name" in p}
    weapon_hand = _held(view, role)
    free_hand = () if view == "side" else (("arm-left", "shield") if view == "front"
                                           else ("arm-right", "shield"))

    idle = []
    for number, (body, head, hands, duration) in enumerate(_IDLE):
        f = _Frame(groups)
        f.add(_BODY, dy=body)
        f.add(_HEAD, dy=head)
        f.add((*weapon_hand, *free_hand, "arm-near"), dy=hands)
        blink = number == _BLINK and "lids" in groups
        idle.append(f.done(duration, ["eyes"] if blink else ["lids"]))

    walk = []
    for i in range(len(_LIFT)):
        other = (i + 3) % len(_LIFT)
        bob = _BOB[i]
        f = _Frame(groups)
        f.add(_HEAD + _BODY, dy=bob)
        if view == "side":
            f.add(("boot-near",), _STRIDE[i], _STRIDE_LIFT[i])
            f.add(("legs-near",), _half(_STRIDE[i]), _half(_STRIDE_LIFT[i]))
            f.add(("boot-far",), _FAR_STRIDE[i], _FAR_LIFT[i])
            f.add(("legs-far",), _half(_FAR_STRIDE[i]), _half(_FAR_LIFT[i]))
            f.add(("arm-near",), _half(_HANDS[i]), bob)
            f.add(weapon_hand, _HANDS[i], bob)
            f.add(("cape", "tail"), dx=_SWAY[i])
        else:
            f.add(("legs-left",), dy=_LIFT[i])
            f.add(("legs-right",), dy=_LIFT[other])
            f.add(weapon_hand, dy=bob - _SWING[i])
            f.add(free_hand, dy=bob + _SWING[i])
            f.add(("cape", "tail"), dx=_SWAY[i] if view == "front" else -_SWAY[i])
        walk.append(f.done(WALK_MS, ["lids"]))
    return {"idle": idle, "walk": walk}
