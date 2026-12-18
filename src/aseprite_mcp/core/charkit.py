"""RPG character kit: original chibi parts that combine into races, genders and classes.

Every part is hand-placed at the final size (about 40 x 50 canvas, figures 30 to 44 px
tall) and closed by its own line by `partpix`, the route measured to read as finished game
art. A race changes the silhouette (ears, build, height, tusks, beard, tail), a gender the
shoulders, waist, hem and default hair, a class the clothes and what is held. Pure: it
returns parts and a palette, so a caller can edit them before composing.
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import ValidationFailed

WIDTH, HEIGHT = 40, 52
CX = 20          # the figure is symmetric about the line between columns 19 and 20
FLOOR = 49       # lowest row of the boots
INK = "#0e0a10"

PROPORTIONS = ("chibi", "tall")
VIEWS = ("front", "side", "back")
GENDERS = ("male", "female")
ROLES = ("warrior", "mage", "rogue", "ranger", "cleric", "villager")
HAIR_STYLES = ("short", "long", "ponytail", "spiky", "curly", "bald")


@dataclass(frozen=True)
class Race:
    shoulder: tuple[int, int]     # half width, male and female
    torso: int                    # torso height
    legs: int                     # visible leg rows above the boots
    limb: int                     # arm and leg thickness
    skin: str
    ears: str = "round"
    hair: tuple[str, str] = ("short", "long")


RACES: dict[str, Race] = {
    "human": Race((6, 5), 11, 5, 4, "fair"),
    "elf": Race((5, 5), 11, 7, 4, "pale", ears="long", hair=("long", "ponytail")),
    "dwarf": Race((8, 7), 10, 2, 5, "ruddy", hair=("short", "ponytail")),
    "orc": Race((8, 7), 12, 5, 5, "green", ears="pointed", hair=("bald", "ponytail")),
    "halfling": Race((5, 5), 9, 2, 4, "tan", hair=("curly", "curly")),
    "catfolk": Race((6, 5), 10, 5, 4, "fur", ears="cat", hair=("short", "long")),
}

# (base, shadow) or (base, shadow, light)
SKINS = {
    "pale": ("#ffe4cc", "#dca594"), "fair": ("#ffd4b0", "#d9917a"),
    "tan": ("#e8ab78", "#b4745a"), "ruddy": ("#f6b690", "#c47460"),
    "brown": ("#a86c48", "#764430"), "deep": ("#73442f", "#4c2a22"),
    "green": ("#7cb24e", "#4a7a3a"), "grey": ("#a0a8b4", "#6a7286"),
    "blue": ("#86a8e0", "#5470ae"), "fur": ("#e6a050", "#aa622e"),
}
HAIR_COLORS = {
    "auburn": ("#c0602e", "#843624", "#ee9a52"), "blond": ("#e8bc58", "#a8763a", "#fbe08c"),
    "brown": ("#7c4a30", "#4c2a20", "#ac7048"), "black": ("#3a3450", "#221c34", "#605888"),
    "silver": ("#cdd4e4", "#8c92ae", "#f4f8ff"), "red": ("#c43428", "#7e1a22", "#f06c48"),
    "blue": ("#3c9cd8", "#22649c", "#80d8f4"), "green": ("#5aa858", "#33723e", "#96d880"),
    "violet": ("#8a58b4", "#583480", "#bc8ce0"), "white": ("#eceaf4", "#aca8c4", "#ffffff"),
}
CLOTH = {
    "teal": ("#2f7a72", "#1d4e52", "#55a898"), "crimson": ("#a03038", "#6c1c2a", "#cc5450"),
    "forest": ("#4c7a38", "#2f5030", "#78a64c"), "violet": ("#6c449a", "#46286a", "#9870c4"),
    "royal": ("#3858a8", "#243878", "#5c84d0"), "slate": ("#585c70", "#383b4e", "#80869c"),
    "leather": ("#8a5634", "#5c3624", "#b47c4c"), "ivory": ("#e4dcc8", "#aca090", "#fffaf0"),
    "gold": ("#d09a30", "#90621e", "#f4cc54"), "black": ("#3a3644", "#242030", "#5a5468"),
}
ROLE_CLOTH = {"warrior": "royal", "mage": "violet", "rogue": "black", "ranger": "forest",
              "cleric": "ivory", "villager": "leather"}
EYES = {"blue": "#3c8ac8", "green": "#4aa858", "amber": "#d89428", "violet": "#9058c0",
        "red": "#d83c34", "brown": "#8a5030", "grey": "#8890a0"}

_FIXED = {
    "e": "#241420", "w": "#ffffff", "x": "#b05c50", "R": "#f29a86",
    "c": "#e8e0d0", "C": "#b0a494", "b": "#4c2c22", "B": "#80523a",
    "y": "#f4c44c", "Y": "#a8742a", "p": "#40384e", "P": "#2a2438",
    "o": "#74442a", "O": "#48281c", "m": "#b8c4d8", "M": "#eaf2ff", "n": "#6c7894",
    "g": "#48e0c0", "G": "#1c8c88", "f": "#fce8c8", "q": "#b8323e", "Q": "#74182c", "z": "#dc5450",
}


# ------------------------------------------------------------------ head shapes (22 wide)

_HAIR_FRONT = {
    "short": [
        "......hhhhhhhhhh......", "....hhllhhhhhhhhhh....", "..hhlllhhhhhhhhhhhhh..",
        "..hhlhhhhhhhhhhhhhhh..", ".hhlhhhhhhhhhhhhhllhh.", ".hhhhhhhhhhhhhhhhhlhh.",
        ".hhhhhhhhhhhhhhhhhhhh.", ".hhhhhhhHhhhhhhhhhhhh.", ".hhhhhhHhhhhHhhhhhHhh.",
        ".hhhhhH.hhhH.hhhHhhHh.", ".hhhHH..hhH...hH..hHh.", ".Hhh.....H.........hH.",
        ".Hhh...............hH.", ".HHh...............hH.", "..Hh...............H..",
    ],
    "long": [
        "......hhhhhhhhhh......", "....hhllhhhhhhhhhh....", "..hhlllhhhhhhhhhhhhh..",
        "..hhlhhhhhhhhhhhhhhh..", ".hhlhhhhhhhhhhhhhllhh.", ".hhhhhhhhhhhhhhhhhlhh.",
        "hhhhhhhhhhhhhhhhhhhhhh", "hhhhhhhHhhhhhhhhhhhhhh", "hhhhhhHhhhhHhhhhhhhhhh",
        "hhhhhH.hhhH.hhhHhhHhhh", "hhhhH...hH....hH..hhhh", "hhhh.....H.........hhh",
        "hhhh...............hhh", "hhhh...............hhh", "hhhh...............hhh",
        "hhhh...............hhh", "hhhh...............hhh", "Hhhh...............hhH",
        "Hhhhh.............hhhH", "Hhhhh.............hhhH", "HHhhH.............HhhH",
        ".HHHH.............HHH.",
    ],
    "ponytail": [
        "......hhhhhhhhhh......", "....hhllhhhhhhhhhhhhh.", "..hhlllhhhhhhhhhhhhhhh",
        "..hhlhhhhhhhhhhhhhhhhh", ".hhlhhhhhhhhhhhhhlHhhh", ".hhhhhhhhhhhhhhhhhhHhh",
        ".hhhhhhhhhhhhhhhhhhhhh", ".hhhhhhhHhhhhhhhhhhhhh", ".hhhhhhHhhhhHhhhhhHhhh",
        ".hhhhhH.hhhH.hhhHhhHhh", ".hhhH...hH....hH..hhhh", ".Hh...............hhhh",
        ".Hh.................hh", "..H.................hh", "....................hH",
        "....................H.",
    ],
    "spiky": [
        "....h....hh...h.......", "...hh.hh.hhh.hh..h....", ".h.hhhhhhhhhhhhhhhh.h.",
        ".hhhllhhhhhhhhhhhhhhh.", "..hllhhhhhhhhhhhhllh..", "hhhlhhhhhhhhhhhhhhlhhh",
        ".hhhhhhhhhhhhhhhhhhhh.", "..hhhhhhHhhhhhhhhhhh..", ".hhhhhhHhhhhHhhhhhHhh.",
        "..hhhhH.hhhH.hhhHhhH..", ".hhhHH...hH....H..hHh.", "..Hh.....H.........H..",
        "..H................H..",
    ],
    "curly": [
        ".....hh.hhh.hhh.......", "...hhhhhhhhhhhhhhh....", "..hllhhhhhhhhhhhllh...",
        ".hhlhhhhhhhhhhhhhlhhh.", "hhhhhhhhhhhhhhhhhhhhhh", "hhhhhhhhhhhhhhhhhhhhhh",
        ".hhhhhhhhhhhhhhhhhhhh.", "hhhhhhHhhHhhhHhhHhhhhh", "hhhhhH.hHhhhH.hhH.Hhhh",
        ".hhhH...H.hH...H...hh.", "hhHh...............hHh", "hhh.................hh",
        ".hh................hh.", "..H................H..",
    ],
    "bald": [],
}
_HAIR_SIDE = {
    "short": [
        "......hhhhhhhhhh......", "....hhhhhhhhllhhhh....", "..hhhhhhhhhhlllhhhhh..",
        "..hhhhhhhhhhhhhhhhhh..", ".hhhhhhhhhhhhhhhhhhhh.", ".hhhhhhhhhhhhhhhhhhhh.",
        ".hhhhhhhhhhhhhhhhhhhh.", ".hhhhhhhhhhhhhhhHhhhh.", ".hhhhhhhhhhhhhhHhhhHh.",
        ".hhhhhhhhhhhhhH.hhH.H.", ".Hhhhhhhhhhhhh...H....", ".HhhhhhhhhhhH.........",
        ".HHhhhhhhhhHH.........", ".HHHhhhhhhHH..........", "..HHHhhhhHHH..........",
        "...HHHHHHHH...........",
    ],
    "long": [
        "......hhhhhhhhhh......", "....hhhhhhhhllhhhh....", "..hhhhhhhhhhlllhhhhh..",
        "..hhhhhhhhhhhhhhhhhh..", ".hhhhhhhhhhhhhhhhhhhh.", ".hhhhhhhhhhhhhhhhhhhh.",
        "hhhhhhhhhhhhhhhhhhhhh.", "hhhhhhhhhhhhhhhhHhhhh.", "hhhhhhhhhhhhhhhHhhhHh.",
        "hhhhhhhhhhhhhhH.hhH.H.", "hhhhhhhhhhhhhh...H....", "hhhhhhhhhhhhH.........",
        "hhhhhhhhhhhHH.........", "hhhhhhhhhhHH..........", "hhhhhhhhhHH...........",
        "hhhhhhhhhH............", "Hhhhhhhhhh............", "Hhhhhhhhh.............",
        "Hhhhhhhhh.............", "HHhhhhhhH.............", ".HHhhhhHH.............",
        "..HHHHHH..............",
    ],
    "ponytail": [
        "......hhhhhhhhhh......", "....hhhhhhhhllhhhh....", "..hhhhhhhhhhlllhhhhh..",
        "..hhhhhhhhhhhhhhhhhh..", ".hhhhhhhhhhhhhhhhhhhh.", "hhHhhhhhhhhhhhhhhhhhh.",
        "hhhHhhhhhhhhhhhhhhhhh.", "hhhhHhhhhhhhhhhhHhhhh.", "hhhh.hhhhhhhhhhHhhhHh.",
        "hhhh.hhhhhhhhhH.hhH.H.", "hhhh.Hhhhhhhhh...H....", "hhh..HhhhhhhH.........",
        "hhh..HHhhhhH..........", "Hhh...HHhhH...........", "Hh.....HHH............",
        ".H....................",
    ],
    "spiky": [
        "....h...hh...hh.......", "...hhh.hhhh.hhh.h.....", ".h.hhhhhhhhhhhhhhhh...",
        ".hhhhhhhhhhhhllhhhhh..", "..hhhhhhhhhhhhhhhhhh..", "hhhhhhhhhhhhhhhhhhhhh.",
        ".hhhhhhhhhhhhhhhhhhhh.", "..hhhhhhhhhhhhhhHhhhh.", "hhhhhhhhhhhhhhhHhhhHh.",
        ".hhhhhhhhhhhhhH.hhH.H.", "..hhhhhhhhhhhh...H....", ".HHhhhhhhhhhH.........",
        "...HhhhhhhhH..........", "....HHhhhHH...........", "......HHH.............",
    ],
    "curly": [
        ".....hh.hhh.hhh.......", "...hhhhhhhhhhhhhhh....", "..hhhhhhhhhhhllhhh....",
        ".hhhhhhhhhhhhhhhhhhh..", "hhhhhhhhhhhhhhhhhhhhh.", "hhhhhhhhhhhhhhhhhhhhh.",
        ".hhhhhhhhhhhhhhhhhhhh.", "hhhhhhhhhhhhhhhHhhHhh.", "hhhhhhhhhhhhhhH.hH.H..",
        ".hhhhhhhhhhhhH...H....", "hhhhhhhhhhhhH.........", "hhHhhhhhhhH...........",
        ".HHhhHhhhHH...........", "...HH.HHH.............",
    ],
    "bald": [],
}


_SKULL = ["....ssssssss....", "..ssssssssssss..", ".ssssssssssssss."] + ["s" * 16] * 3


def _sym(half: list[str]) -> list[str]:
    """Mirror left halves into symmetric rows."""
    return [r + r[::-1] for r in half]


def _back_hair(front: list[str], height: int = 19, full: int = 16, crown: int = 8,
               nape: int = 14) -> list[str]:
    """The hair seen from behind: the front outline filled in, darker towards the nape."""
    if not front:
        return []
    rows = []
    n = max(len(front), height)
    for j in range(n):
        src = front[min(j, len(front) - 1)]
        inked = [i for i, c in enumerate(src) if c != "."]
        if inked and j < len(front) and (j < crown or inked[-1] - inked[0] >= full):
            lo, hi = inked[0], inked[-1]
        else:                                    # a short style ends in a rounded nape
            lo, hi = 1 + max(j - nape, 0), len(src) - 2 - max(j - nape, 0)
        row = ["."] * len(src)
        for i in range(lo, hi + 1):
            edge = min(i - lo, hi - i)
            dark = j >= n * 0.62 + min(edge, 4) - 2
            row[i] = "H" if dark else "h"
        if 2 <= j <= 4:
            row[hi - 3:hi - 1] = "ll"
        rows.append("".join(row))
    return rows


class _Build:
    def __init__(self, rig: bool = False) -> None:
        self.parts: list[dict] = []
        self.name = "body"
        self.rig = rig            # finer part names, so limbs and eyes can move on their own

    def use(self, name: str, rigged: str = "") -> None:
        self.name = rigged if self.rig and rigged else name

    def part(self, x: int, y: int, rows: list[str], line: bool = True) -> None:
        if rows:
            self.parts.append({"name": self.name, "x": x, "y": y, "rows": rows, "outline": line})

    def line(self, points: list[tuple[int, int]], colour: str, width: int = 2,
             outline: bool = True) -> None:
        self.parts.append({"name": self.name, "line": [list(p) for p in points], "color": colour,
                           "width": width, "outline": outline})

    def dots(self, colour: str, *cells: tuple[int, ...]) -> None:
        self.parts.append({"name": self.name, "dots": [list(c) for c in cells], "color": colour})


def _taper(height: int, top: int, bottom: int, base: str, shade: str, light: str) -> list[str]:
    """A trunk `2*top` wide at the shoulders and `2*bottom` wide below, lit from upper left."""
    widest = max(top, bottom)
    rows = []
    for j in range(height):
        t = j / max(height - 1, 1)
        half = round(top + (bottom - top) * t)
        if j == 0 and half > 3:
            half -= 1                            # rounded shoulders
        width = 2 * half
        row = [base] * width
        dark = max(1, width // 5)
        for i in range(width - dark, width):
            row[i] = shade
        if j < height * 0.55:
            row[1] = light
        if j == height - 1:
            row = [shade] * width
        pad = "." * (widest - half)
        rows.append(pad + "".join(row) + pad)
    return rows


# ------------------------------------------------------------------ the figure

def canvas(proportions: str = "chibi") -> tuple[int, int]:
    """Canvas size of a character: chibi (about 2 heads) or tall (about 3.5 heads)."""
    _check(proportions, PROPORTIONS, "proportions")
    if proportions == "chibi":
        return WIDTH, HEIGHT
    from . import charkit_tall

    return charkit_tall.WIDTH, charkit_tall.HEIGHT


def _check(value: str, options, what: str) -> str:
    if value not in options:
        raise ValidationFailed(f"{what} must be one of {sorted(options)}")
    return value


def build(race: str = "human", gender: str = "male", role: str = "villager", view: str = "front",
          hair: str = "", hair_color: str = "auburn", skin: str = "", cloth: str = "",
          eyes: str = "blue", beard: bool | None = None,
          proportions: str = "chibi", rig: bool = False) -> tuple[list[dict], dict[str, str]]:
    """Parts and palette of one character view on the canvas `canvas(proportions)` gives.

    With `rig` the legs, arms and eyes are groups of their own for `charkit_anim`, and
    closed lids are added; keep them hidden except in a blink."""
    spec = RACES[_check(race, RACES, "race")]
    _check(gender, GENDERS, "gender")
    _check(role, ROLES, "role")
    _check(view, VIEWS, "view")
    female = gender == "female"
    hair = _check(hair or spec.hair[female], HAIR_STYLES, "hair")
    _check(hair_color, HAIR_COLORS, "hair_color")
    skin = _check(skin or spec.skin, SKINS, "skin")
    cloth = _check(cloth or ROLE_CLOTH[role], CLOTH, "cloth")
    _check(eyes, EYES, "eyes")
    if beard is None:
        beard = race == "dwarf" and not female

    palette = dict(_FIXED)
    palette["s"], palette["S"] = SKINS[skin]
    palette["h"], palette["H"], palette["l"] = HAIR_COLORS[hair_color]
    palette["t"], palette["T"], palette["u"] = CLOTH[cloth]
    palette["i"] = EYES[eyes]

    _check(proportions, PROPORTIONS, "proportions")
    b = _Build(rig)
    if proportions == "tall":
        from . import charkit_tall

        fig = charkit_tall.figure(b, race, gender, role)
    else:
        sh = spec.shoulder[female]
        hip = sh + 1 if female else sh - (1 if sh > 6 else 0)
        boots_y = FLOOR - 5
        legs_y = boots_y - spec.legs
        torso_y = legs_y - spec.torso + 1
        fig = _Figure(b, spec, race, gender, role, sh, hip, boots_y, legs_y, torso_y, torso_y - 21,
                      role in ("mage", "cleric"))
    draw = {"front": fig.front, "back": fig.back, "side": fig.side}[view]
    draw(hair, beard)
    return b.parts, palette


@dataclass
class _Figure:
    b: _Build
    spec: Race
    race: str
    gender: str
    role: str
    sh: int
    hip: int
    boots_y: int
    legs_y: int
    torso_y: int
    head_y: int
    robe: bool
    cx: int = CX
    floor: int = FLOOR
    blade: int = 15              # sword length
    bow: int = 12                # half the bow

    # -------------------------------------------------- shared pieces

    def _legs(self, back: bool = False) -> None:
        b, w = self.b, self.spec.limb
        top = self.legs_y - 2
        height = self.boots_y - top + 1
        leg = ["p" * (w - 1) + "P"] * (height - 1) + ["P" * w]
        left, right = self.cx - w - 2, self.cx + 2
        b.use("legs", "legs-left")
        b.part(left, top, leg)
        b.use("legs", "legs-right")
        b.part(right, top, leg)
        if self.race == "halfling":               # big bare hairy feet
            foot = ["." + "s" * w, "s" * (w + 1), "s" * w + "S", "S" * (w + 1)]
            b.use("legs", "legs-left")
            b.part(left - 1, self.boots_y + 2, foot)
            b.use("legs", "legs-right")
            b.part(right, self.boots_y + 2, [r[::-1] for r in foot])
            return
        boot = ["." + "o" * w, "B" * w + "o", "o" * (w + 1), "o" * w + "O", "o" * (w - 1) + "OO",
                "O" * (w + 1)]
        b.use("legs", "legs-left")
        b.part(left - 1, self.boots_y, boot)
        b.use("legs", "legs-right")
        b.part(right, self.boots_y, [r[::-1] for r in boot])

    def _torso(self, back: bool = False) -> None:
        b, sh, hip, ty = self.b, self.sh, self.hip, self.torso_y
        height = self.spec.torso
        b.name = "body"
        if self.robe:
            # robes fall to the ankles and hide the legs
            length = self.boots_y - ty + 4
            b.part(self.cx - hip - 2, ty, _taper(length, sh, hip + 2, "t", "T", "u"))
            trim = "y" if self.role == "cleric" else "c"
            if not back:
                b.dots(trim, (self.cx - 1, ty + 2, 2, length - 4))
            b.dots(trim, (self.cx - hip, ty + length - 3, 2 * hip, 1))
        else:
            waist = sh - 1 if self.gender == "female" else sh
            chest = height - 3
            b.part(self.cx - max(sh, waist), ty, _taper(chest, sh, waist, "t", "T", "u"))
            skirt = _taper(3, waist, hip + (1 if self.gender == "female" else 0), "t", "T", "u")
            b.part(self.cx - len(skirt[0]) // 2, ty + chest - 1, skirt)
        belt_y = ty + height - 4
        waist = sh - 1 if self.gender == "female" else sh
        b.part(self.cx - waist, belt_y, ["b" * (2 * waist), "b" * (2 * waist)])
        if not back:
            b.part(self.cx - 2, belt_y, ["yyyy", "yYYy"])

    def _arm_top(self) -> int:
        return self.torso_y + 1

    def _hand_y(self) -> int:
        return self.torso_y + max(self.spec.torso - 4, 6)

    def _arms(self) -> None:
        b, w, sh = self.b, self.spec.limb, self.sh
        top, hand_y = self._arm_top(), self._hand_y()
        length = hand_y - top
        bare = self.race == "orc" and self.role in ("warrior", "villager", "rogue")
        main, dark = ("s", "S") if bare else (("t", "T") if self.robe else ("c", "C"))
        for side in (-1, 1):
            rows = []
            for j in range(length):
                inset = max(0, 2 - j)             # shoulder slope
                row = "." * inset + main * (w - inset)
                if j > length // 2:
                    row = row[:-1] + dark
                rows.append(row)
            rows[-2:] = ["B" * w, "b" * w]
            hand = ["s" * w, "s" * w, "S" + "s" * (w - 2) + "S", "." + "S" * (w - 2) + "."]
            x = self.cx - sh - w + 1 if side < 0 else self.cx + sh - 1
            if side > 0:
                rows = [r[::-1] for r in rows]
            b.use("arms", "arm-left" if side < 0 else "arm-right")
            b.part(x, top, rows)
            b.part(x, hand_y, hand)

    def _cape(self, back: bool) -> None:
        if self.role not in ("rogue", "ranger", "warrior"):
            return
        b, sh, ty = self.b, self.sh, self.torso_y
        b.name = "cape"
        colour = ("t", "T", "u") if self.role != "warrior" else ("q", "Q", "z")
        length = self.boots_y - ty + 2
        wide = sh + (3 if back else 5)
        b.part(self.cx - wide, ty, _taper(length, sh + 1, wide, *colour))

    def _weapon(self, mirror: bool) -> None:
        """What the class holds; `mirror` swaps hands for the back view."""
        b, sh = self.b, self.sh
        b.name = "weapon"
        hy = self._hand_y() + 1
        s = -1 if mirror else 1

        def x(dx: int) -> int:
            """A column `dx` px outwards from the holding hand."""
            return (self.cx + sh + dx) if s > 0 else (self.cx - 1 - sh - dx)

        if self.role == "warrior":
            tip = (x(3 + round(self.blade * 0.27)), hy - 2 - self.blade)
            b.line([(x(3), hy - 2), tip], "m", 3)
            b.line([(x(3), hy - 2), tip], "M", 1, outline=False)
            b.line([(x(0), hy - 4), (x(6), hy)], "y", 2)
            b.line([(x(2), hy + 1), (x(1), hy + 3)], "b", 2)
        elif self.role == "mage":
            top = self.torso_y + 1
            b.line([(x(5), self.floor - 1), (x(5), top)], "B", 2)
            left = min(x(3), x(7))
            b.part(left, top - 5, [".gg..", "gwggG", "ggggG", ".gGG.", "..B.."])
        elif self.role == "rogue":
            b.line([(x(2), hy + 2), (x(5), hy + 8)], "m", 2)
            b.line([(x(0), hy + 2), (x(4), hy)], "y", 1)
        elif self.role == "ranger":
            mid = self._hand_y()
            half = min(self.bow, self.floor - 1 - mid)      # short races hold a short bow
            b.line([(x(1), mid - half), (x(4), mid - half + 4), (x(5), mid), (x(4), mid + half - 4),
                    (x(1), mid + half)], "B", 2)
            b.line([(x(1), mid - half), (x(1), mid + half)], "c", 1, outline=False)
        elif self.role == "cleric":
            top = self.torso_y + 2
            b.line([(x(3), hy + 4), (x(6), top)], "B", 2)
            left = min(x(4), x(9))
            b.part(left, top - 5, [".yyyy.", "yMyyYY", "yyyyYY", "yyyYYY", ".YYYY."])

    def _shield(self, mirror: bool) -> None:
        if self.role != "warrior":
            return
        b = self.b
        b.name = "shield"
        x = self.cx + self.sh - 1 if mirror else self.cx - self.sh - 7
        b.part(x, self.torso_y + 3, [
            "mmmmmmmm", "mttttttn", "mttyyttn", "mtyyyytn", "mtyyyytn", "mttyyttn",
            ".mttttn.", ".mttttn.", "..mttn..", "...nn...",
        ])

    def _armour(self) -> None:
        b, sh, ty = self.b, self.sh, self.torso_y
        b.name = "armour"
        if self.role == "warrior":
            chest = self.spec.torso - 6
            b.part(self.cx - sh + 1, ty + 1, _taper(chest, sh - 1, sh - 2, "m", "n", "M"))
            b.dots("y", (self.cx - 1, ty + 2, 2, 2))
            pad = [".Mmm..", "Mmmmmn", "mmmmnn", "yyyyyY"]
            b.part(self.cx - sh - 3, ty, pad)
            b.part(self.cx + sh - 3, ty, [r[::-1] for r in pad])
        elif self.role == "ranger":
            for i in range(min(2 * sh - 3, self.spec.torso - 4)):
                b.dots("b", (self.cx - sh + 1 + i, ty + 1 + i, 2, 1))
        elif self.role == "cleric":
            b.dots("y", (self.cx - 1, ty + 2, 2, 7), (self.cx - 3, ty + 4, 6, 2))
        elif self.role == "villager" and self.gender == "female":
            apron = _taper(8, sh - 2, sh - 1, "c", "C", "w")
            b.part(self.cx - len(apron[0]) // 2, ty + self.spec.torso - 5, apron)

    def _ears(self) -> None:
        b, y = self.b, self.head_y + 12
        b.name = "head"
        ears = self.spec.ears
        if ears == "cat":
            return
        rows = {"round": [".ss", "sRS", "sRS", ".SS"],
                "long": ["s......", "sss....", ".sRRss.", "..ssRss", "....SSs"],
                "pointed": ["s....", "sss..", ".sRs.", "..sRS", "...SS"]}[ears]
        width = len(rows[0])
        left = self.cx - 11 - (width - 3)
        up = 0 if ears == "round" else -2
        b.part(left, y + up, rows)
        b.part(self.cx + 11 - 3, y + up, [r[::-1] for r in rows])

    def _cat_ears(self) -> None:
        b = self.b
        b.name = "ears"
        ear = ["s.....", "ss....", "sRs...", "sRRs..", "sRRRs.", "sssss."]
        b.part(self.cx - 11, self.head_y - 2, ear)
        b.part(self.cx + 5, self.head_y - 2, [r[::-1] for r in ear])

    def _hat(self, view: str) -> None:
        b, hy = self.b, self.head_y
        b.name = "hat"
        if self.role == "mage":
            cone = _sym([
                "...........t", "..........ut", ".........utt", "........uttt", ".......utttt",
                "......uttttt", ".....utttttt", "....yyyyyyyy",
            ])
            b.part(self.cx - 12, hy - 4, cone)
            b.part(self.cx - 14, hy + 4, ["..." + "u" * 9 + "t" * 13 + "...", "t" * 24 + "TTTT",
                                     "..." + "T" * 22 + "..."])
            b.dots("M", (self.cx - 3, hy + 2, 2, 1), (self.cx - 2, hy + 1))
        elif self.role == "rogue":
            if view == "back":
                hood = _sym([
                    "......tttttt", "....tttttttt", "..uutttttttt", ".uuttttttttt",
                    ".utttttttttt",
                ] + [".ttttttttttt"] * 9 + ["..TtttttttTt", "...TTtttTTtt", "....TTTTTTTT"])
            elif view == "side":
                hood = [
                    "......tttttttttt......", "....uutttttttttttt....", "..uutttttttttttttttt..",
                    ".uuttttttttttttttttt..", ".uttttttttttttttttttT.", ".tttttttttttttttTTTTT.",
                    ".ttttttttttttTT.......", ".tttttttttttT.........", ".ttttttttttT..........",
                    ".tttttttttT...........", ".TttttttttT...........", ".TtttttttT............",
                    "..TttttttT............", "..TTttttTT............", "...TTTTTT.............",
                ]
            else:
                hood = _sym([
                    "......tttttt", "....uutttttt", "..uutttttttt", ".uuttttttttt",
                    ".utttttttTTT", ".ttttTTTT...", ".tttT.......", ".ttT........",
                    ".tT.........", ".tT.........", ".tT.........", ".tT.........",
                    ".ttT........", "..tT........", "..TtT.......",
                ])
            b.part(self.cx - 12, hy - 1, hood)

    # -------------------------------------------------- views

    def front(self, hair: str, beard: bool) -> None:
        b, hy = self.b, self.head_y
        self._cape(False)
        self._tail()
        if hair == "long" and self.role != "rogue":
            b.name = "hair-back"
            b.part(self.cx - 10, hy + 8, _taper(19, 9, 10, "H", "H", "H"))
        self._legs()
        self._torso()
        self._armour()
        self._arms()
        self._ears()
        b.name = "face"
        dome = _SKULL if hair == "bald" else []
        b.part(self.cx - 8, hy + 7 - len(dome), dome + ["s" * 16 if dome else "S" * 16] + ["s" * 16] * 9
               + ["." + "s" * 14 + ".", "..S" + "s" * 10 + "S..", "....SSSSSSSS...."])
        b.dots("S", (self.cx - 3, hy + 20, 6, 1))
        eye_y = hy + 12
        b.use("face", "eyes")
        for ex in (self.cx - 5, self.cx + 3):
            b.dots("e", (ex, eye_y, 2, 4))
            b.dots("w", (ex, eye_y))
            b.dots("i", (ex + 1, eye_y + 3))
        if self.gender == "female":
            b.dots("e", (self.cx - 6, eye_y), (self.cx + 5, eye_y))
        if b.rig:
            b.use("face", "lids")
            b.dots("e", (self.cx - 5, eye_y + 2, 2, 1), (self.cx + 3, eye_y + 2, 2, 1))
        b.use("face", "face")
        b.dots("R", (self.cx - 7, eye_y + 4, 2, 1), (self.cx + 5, eye_y + 4, 2, 1))
        if self.race == "catfolk":
            b.part(self.cx - 3, eye_y + 4, [".ffff.", "ffffff", ".ffff."], line=False)
            b.dots("x", (self.cx - 1, eye_y + 4, 2, 1))
            b.dots("e", (self.cx - 1, eye_y + 6, 2, 1), (self.cx - 9, eye_y + 4, 3, 1),
                   (self.cx + 6, eye_y + 4, 3, 1))
        else:
            b.dots("x", (self.cx - 1, eye_y + 5, 2, 1))
        if self.race == "orc":
            b.dots("S", (self.cx - 6, eye_y - 2, 5, 2), (self.cx + 1, eye_y - 2, 5, 2),
                   (self.cx - 2, eye_y + 3, 4, 1))
            b.dots("e", (self.cx - 4, eye_y + 5, 8, 2))
            b.dots("w", (self.cx - 4, eye_y + 4, 1, 2), (self.cx + 3, eye_y + 4, 1, 2))
        if self.race == "dwarf":
            b.part(self.cx - 2, eye_y + 2, [".ss.", "sssS", ".SS."])
        if beard:
            b.name = "beard"
            b.part(self.cx - 8, eye_y + 5, _sym([
                "hh......", "hhhllhhh", "hhhhhhhh", "hhhhhhHH", "hhhhhhhh", ".hhhhhhh",
                ".hHhhhhh", "..hhhHhh", "..HhhhhH", "....Hhhh", "......HH",
            ]))
            b.dots("x", (self.cx - 1, eye_y + 6, 2, 1))
        b.name = "hair"
        b.part(self.cx - 11, hy, _HAIR_FRONT[hair])
        if self.race == "dwarf" and self.gender == "female":
            braid = ["hh.", "hlh", ".hh", "hhh", "hlh", ".hh", "hh.", "yy.", "hH."]
            b.part(self.cx - 10, hy + 18, braid)
            b.part(self.cx + 7, hy + 18, [r[::-1] for r in braid])
        if self.spec.ears == "cat":
            self._cat_ears()
        self._hat("front")
        self._shield(False)
        self._weapon(False)

    def back(self, hair: str, beard: bool) -> None:
        b, hy = self.b, self.head_y
        self._weapon(True)
        self._legs(back=True)
        self._torso(back=True)
        self._arms()
        self._cape(True)
        if self.role == "ranger":
            b.name = "quiver"
            for i, ax in enumerate((self.cx + 1, self.cx + 4, self.cx + 7)):
                b.line([(ax - 2, self.torso_y + 4), (ax, self.torso_y - 3 + i)], "c", 1)
            b.part(self.cx - 4, self.torso_y + 1, [".....BBBB", "....BBBbb", "...BBBbb.", "..BBBbb..",
                                             ".BBBbb...", "BBBbb....", "bbbb....."])
        self._ears()
        b.name = "face"
        dome = _SKULL if hair == "bald" else []
        b.part(self.cx - 8, hy + 7 - len(dome), dome + ["s" * 16] * 11
               + ["." + "s" * 14 + ".", "..S" + "s" * 10 + "S..", "....SSSSSSSS...."])
        b.dots("S", (self.cx - 3, hy + 20, 6, 1))
        b.name = "hair"
        b.part(self.cx - 11, hy, _back_hair(_HAIR_FRONT[hair]))
        if hair == "ponytail":
            b.dots("y", (self.cx - 2, hy + 13, 4, 2))
            tail = [".hh", "hhh", "hhh", "hhh", "Hhh", "Hhh", ".Hh", ".HH", "..H"]
            b.part(self.cx - 3, hy + 15, _sym(tail))
        if self.spec.ears == "cat":
            self._cat_ears()
        self._tail(back=True)
        self._hat("back")
        self._shield(True)

    def side(self, hair: str, beard: bool) -> None:
        b, hy, ty = self.b, self.head_y, self.torso_y
        sh, w = self.sh, self.spec.limb
        half = max(4, sh - 1)
        if self.role in ("rogue", "ranger", "warrior"):
            b.name = "cape"
            colour = ("q", "Q", "z") if self.role == "warrior" else ("t", "T", "u")
            length = self.boots_y - ty + 2
            rows = []
            for j in range(length):
                reach = 4 + (j * 7) // length
                rows.append("." * (11 - reach) + colour[1] + colour[0] * (reach - 1))
            b.part(self.cx - 11, ty, rows)
        self._tail(side=True)
        top = self.legs_y - 2
        height = self.boots_y - top + 1
        b.use("legs", "legs-far")
        b.part(self.cx - 1, top, ["P" * w] * height)
        b.use("legs", "boot-far")
        b.part(self.cx - 1, self.boots_y, ["O" * (w + 1)] * 3 + ["O" * (w + 2)] * 3)
        b.use("legs", "legs-near")
        b.part(self.cx - w, top, ["p" * (w - 1) + "P"] * height)
        b.use("legs", "boot-near")
        foot = "s" if self.race == "halfling" else "o"
        shade = "S" if self.race == "halfling" else "O"
        b.part(self.cx - w, self.boots_y, [foot * (w + 1)] * 3 + [foot * (w + 3), foot * (w + 2) + shade * 2,
                                                             shade * (w + 4)])
        b.name = "body"
        if self.robe:
            length = self.boots_y - ty + 4
            b.part(self.cx - half - 2, ty, _taper(length, half, half + 2, "t", "T", "u"))
        else:
            b.part(self.cx - half, ty, _taper(self.spec.torso, half, half, "t", "T", "u"))
        belt_y = ty + self.spec.torso - 4
        b.part(self.cx - half, belt_y, ["b" * (2 * half)] * 2)
        b.dots("y", (self.cx + half - 2, belt_y, 2, 2))
        if self.role == "warrior":
            b.name = "armour"
            b.part(self.cx - half + 1, ty + 1, _taper(self.spec.torso - 6, half - 1, half - 1, "m", "n", "M"))
        b.use("arms", "arm-near")
        hand_y = self._hand_y()
        main = "t" if self.robe else ("s" if self.race == "orc" and self.role != "mage" else "c")
        b.part(self.cx - 2, ty + 1, ["." + main * (w - 1) + "."] + [main * (w + 1)] * (hand_y - ty - 3)
               + ["B" * (w + 1), "b" * (w + 1)])
        b.use("arms", "hand-near")
        b.part(self.cx - 1, hand_y, ["s" * w, "s" * w, "S" + "s" * (w - 2) + "S", "." + "S" * (w - 2) + "."])
        b.name = "face"
        dome = _SKULL if hair == "bald" else []
        b.part(self.cx - 6, hy + 7 - len(dome), dome + ["s" * 16 if dome else "S" * 16] + ["s" * 16] * 9
               + ["s" * 15 + ".", "S" + "s" * 11 + "SS..", "..SSSSSSSSS....."])
        b.dots("S", (self.cx - 2, hy + 20, 4, 1))
        nose = {"dwarf": [".s", "ss", "ss"], "catfolk": ["ff.", "ffx", "ff."]}.get(self.race, ["s", "s"])
        b.part(self.cx + 10, hy + 14, nose)
        eye_y = hy + 12
        b.use("face", "eyes")
        b.dots("e", (self.cx + 6, eye_y, 2, 4))
        b.dots("w", (self.cx + 6, eye_y))
        b.dots("i", (self.cx + 7, eye_y + 3))
        if b.rig:
            b.use("face", "lids")
            b.dots("e", (self.cx + 6, eye_y + 2, 2, 1))
        b.use("face", "face")
        b.dots("R", (self.cx + 6, eye_y + 5, 2, 1))
        b.dots("x", (self.cx + 8, eye_y + 6, 2, 1))
        if self.race == "orc":
            b.dots("w", (self.cx + 9, eye_y + 4, 1, 2))
        if beard:
            b.name = "beard"
            b.part(self.cx + 1, eye_y + 5, ["hh........", "hhhhhhllh.", "hhhhhhhhhh", "Hhhhhhhhhh",
                                      ".hhhhhhhhh", ".HhhHhhhh.", "..hhhhhhh.", "...HhhhH..",
                                      ".....HH..."])
        b.name = "hair"
        b.part(self.cx - 12, hy, _HAIR_SIDE[hair])
        ears = self.spec.ears
        b.name = "head"
        if ears == "round":
            b.part(self.cx - 3, hy + 12, [".ss.", "sRRs", "sRSs", ".SS."])
        elif ears == "long":
            b.part(self.cx - 8, hy + 9, ["s.......", "sss.....", ".ssRss..", "...sRRss", ".....sSs"])
        elif ears == "pointed":
            b.part(self.cx - 6, hy + 10, ["s.....", "sss...", ".sRss.", "..sRRs", "...SSS"])
        else:
            b.name = "ears"
            b.part(self.cx - 2, hy - 2, ["s.....", "ss....", "sRs...", "sRRs..", "sRRRs.", "sssss."])
        self._hat("side")
        b.name = "weapon"
        self._side_weapon()

    def _eye_bottom(self) -> int:
        return self.head_y + 15

    def _side_weapon(self) -> None:
        b = self.b
        x, hy = self.cx + self.spec.limb - 1, self._hand_y() + 1
        if self.role == "warrior":
            b.line([(x + 1, hy), (x + 13, hy - 8)], "m", 3)
            b.line([(x + 1, hy), (x + 13, hy - 8)], "M", 1, outline=False)
            b.line([(x - 1, hy - 4), (x + 3, hy + 2)], "y", 2)
        elif self.role == "mage":
            top = self.torso_y + 1
            b.line([(x + 6, self.floor - 1), (x + 6, top)], "B", 2)
            b.part(x + 4, top - 5, [".gg..", "gwggG", "ggggG", ".gGG.", "..B.."])
        elif self.role == "rogue":
            b.line([(x + 1, hy + 1), (x + 8, hy + 4)], "m", 2)
            b.line([(x + 1, hy - 1), (x, hy + 3)], "y", 1)
        elif self.role == "ranger":
            mid = self._hand_y()
            half = min(self.bow, self.floor - 1 - mid, mid - self._eye_bottom() - 3)   # below the face
            b.line([(x + 2, mid - half), (x + 6, mid - half + 4), (x + 7, mid), (x + 6, mid + half - 4),
                    (x + 2, mid + half)], "B", 2)
            b.line([(x + 2, mid - half), (x + 2, mid + half)], "c", 1, outline=False)
        elif self.role == "cleric":
            top = max(self._hand_y() - 9, self._eye_bottom() + 7)        # the head stays off the face
            b.line([(x + 1, hy + 3), (x + 5, top)], "B", 2)
            b.part(x + 3, top - 5, [".yyyy.", "yMyyYY", "yyyyYY", "yyyYYY", ".YYYY."])

    def _tail(self, back: bool = False, side: bool = False) -> None:
        if self.race != "catfolk":
            return
        b, cx, y = self.b, self.cx, self.legs_y
        b.name = "tail"
        if side:
            path = [(cx - 3, y), (cx - 10, y + 2), (cx - 14, y - 3), (cx - 13, y - 9)]
        elif back:
            path = [(cx, y - 1), (cx + 3, y + 4), (cx + 10, y + 3), (cx + 12, y - 4)]
        else:
            path = [(cx + 2, y + 2), (cx + 10, y + 4), (cx + 14, y - 1), (cx + 13, y - 7)]
        b.line(path, "s", 3)
