"""The tall proportion of the character kit: about 3.5 heads, 40 to 57 px high.

Same options as the chibi figure (`charkit.build(proportions="tall")`); clothes, armour and
weapons are shared with it, the head, hair and limbs are drawn for this size.
"""

from __future__ import annotations

from .charkit import RACES, Race, _back_hair, _Build, _Figure, _sym, _taper

WIDTH, HEIGHT = 48, 68
CX, FLOOR = 24, 65

# shoulder half width (male, female), torso, legs, limb; skin, ears and hair follow RACES
BODY = {
    "human": ((7, 6), 16, 14, 4), "elf": ((6, 5), 16, 17, 4), "dwarf": ((9, 8), 13, 5, 6),
    "orc": ((10, 8), 17, 13, 6), "halfling": ((6, 5), 11, 6, 4), "catfolk": ((7, 6), 15, 14, 4),
}

_HAIR_FRONT = {
    "short": [
        "......hhhhhh......", "....hllhhhhhhh....", "...hlllhhhhhhhh...", "..hllhhhhhhhhhhh..",
        "..hhhhhhhHhhhhhh..", "..hhhhhHHhhHhhhh..", "..hhhH...hH..Hhh..", "..Hh..........hH..",
        "..Hh..........hH..", "..H............H..",
    ],
    "long": [
        "......hhhhhh......", "....hllhhhhhhh....", "...hlllhhhhhhhh...", "..hllhhhhhhhhhhh..",
        ".hhhhhhhhHhhhhhhh.", ".hhhhhhHHhhHhhhhh.", ".hhhhH...hH..Hhhh.", ".hhh..........hhh.",
        ".hhh..........hhh.", ".hhh..........hhh.", ".hhh..........hhh.", ".hhh..........hhh.",
        ".hhh..........hhh.", "hhhh..........hhhh", "hhhh..........hhhh", "Hhhhh........hhhhH",
        "Hhhhh........hhhhH", "HHhhH........HhhHH", ".HHH..........HHH.",
    ],
    "ponytail": [
        "......hhhhhh......", "....hllhhhhhhhhh..", "...hlllhhhhhhhhhh.", "..hllhhhhhhhhhhhhh",
        "..hhhhhhhHhhhhhhhh", "..hhhhhHHhhHhhhhhh", "..hhhH...hH..Hhhhh", "..Hh..........hHhh",
        "..Hh...........hhh", "..H............Hhh", "................hh", "................hH",
        ".................H",
    ],
    "spiky": [
        "....h...h..h......", "...hh.hhhhhh.hh...", ".h.hhhhhhhhhhhh.h.", "..hhllhhhhhhhhhh..",
        ".hhllhhhhhhhhhhhh.", "..hhhhhhhHhhhhhh..", "..hhhhhHHhhHhhhh..", ".hhhhH...hH..Hhhh.",
        "..Hh..........hH..", "..H............H..",
    ],
    "curly": [
        ".....hh.hhh.......", "...hhhhhhhhhhh....", "..hllhhhhhhhhhhh..", ".hhlhhhhhhhhlhhhh.",
        ".hhhhhhhhhhhhhhhh.", "hhhhhhHhhHhhHhhhhh", ".hhhH..hH..H.hhhh.", "hhh...........hhh.",
        ".hh...........hh..", "..H...........H...",
    ],
    "bald": [],
}
_HAIR_SIDE = {
    "short": [
        "......hhhhhh......", "....hhhhhhllhh....", "...hhhhhhhhlllh...", "..hhhhhhhhhhhhhh..",
        "..hhhhhhhhhhhHhh..", "..hhhhhhhhhhH.hH..", "..hhhhhhhhH.......", "..hhhhhhhH........",
        "..Hhhhhhh.........", "...HHhhH..........", "....HHH...........",
    ],
    "long": [
        "......hhhhhh......", "....hhhhhhllhh....", "...hhhhhhhhlllh...", "..hhhhhhhhhhhhhh..",
        ".hhhhhhhhhhhhHhh..", ".hhhhhhhhhhhH.hH..", ".hhhhhhhhhH.......", ".hhhhhhhhH........",
        ".hhhhhhhh.........", ".hhhhhhhh.........", "hhhhhhhhh.........", "hhhhhhhh..........",
        "hhhhhhhh..........", "Hhhhhhhh..........", "Hhhhhhh...........", "HHhhhHH...........",
        ".HHHHH............",
    ],
    "ponytail": [
        "......hhhhhh......", "....hhhhhhllhh....", "...hhhhhhhhlllh...", ".hhhhhhhhhhhhhhh..",
        "hhHhhhhhhhhhhHhh..", "hhhHhhhhhhhhH.hH..", "hhh.hhhhhhH.......", "hhh.hhhhhH........",
        "hh..Hhhhh.........", "hh...HHhH.........", "Hh....HH..........", ".H................",
    ],
    "spiky": [
        "....h...h..h......", "...hh.hhhhhh.h....", ".hhhhhhhhhhhhhh...", "..hhhhhhhhllhhhh..",
        "hhhhhhhhhhhhhhhh..", ".hhhhhhhhhhhhHhh..", "..hhhhhhhhhhH.hH..", "hhhhhhhhhH........",
        ".HhhhhhhH.........", "...HHhhH..........",
    ],
    "curly": [
        ".....hh.hhh.......", "...hhhhhhhhhhh....", "..hhhhhhhhllhhh...", ".hhhhhhhhhhhhhhh..",
        "hhhhhhhhhhhhhhhh..", "hhhhhhhhhhhhHhhhh.", ".hhhhhhhhhhH.hH...", "hhhhhhhhhH........",
        ".hhHhhhhH.........", "..HH.HHH..........",
    ],
    "bald": [],
}
_SKULL = ["...ssssss...", ".ssssssssss.", "ssssssssssss", "ssssssssssss"]
_EARS = {
    "round": ["ss", "sS", "sS"],
    "long": ["s....", "sss..", ".sRss", "...Ss"],
    "pointed": ["s...", "sRs.", ".sRs", "..SS"],
}
_CAT_EAR = ["s....", "ss...", "sRs..", "sRRs.", "sssss"]


class _Tall(_Figure):
    def _eye_bottom(self) -> int:
        return self.head_y + 9

    def _hand_y(self) -> int:
        return self.torso_y + self.spec.torso - 3

    def _legs(self) -> None:
        b, w, cx = self.b, self.spec.limb, self.cx
        top = self.torso_y + self.spec.torso - 3
        height = self.boots_y - top + 1
        leg = ["p" * (w - 1) + "P"] * height
        b.use("legs", "legs-left")
        b.part(cx - w - 1, top, leg)
        b.use("legs", "legs-right")
        b.part(cx + 1, top, leg)
        if self.race == "halfling":
            foot = ["." + "s" * w] * 4 + ["." + "s" * (w - 1) + "S", "ss" + "s" * (w - 2) + "S",
                                          "s" * w + "S", "S" * (w + 1)]
        else:
            foot = ["." + "B" * w, "." + "o" * (w - 1) + "O", "." + "o" * (w - 1) + "O", "." + "b" * w,
                    "." + "o" * (w - 1) + "O", "B" + "o" * (w - 1) + "O", "o" * w + "O", "O" * (w + 1)]
        b.use("legs", "legs-left")
        b.part(cx - w - 2, self.boots_y, foot)
        b.use("legs", "legs-right")
        b.part(cx + 1, self.boots_y, [r[::-1] for r in foot])

    def _torso(self, back: bool = False) -> None:
        b, cx, sh, ty, height = self.b, self.cx, self.sh, self.torso_y, self.spec.torso
        female = self.gender == "female"
        waist = sh - 2 if female else sh - 1
        b.name = "body"
        if self.robe:
            length = self.boots_y - ty + 6
            b.part(cx - self.hip - 3, ty, _taper(length, sh, self.hip + 3, "t", "T", "u"))
            if not back:
                b.dots("y" if self.role == "cleric" else "c", (cx - 1, ty + 2, 2, length - 4))
            b.dots("y" if self.role == "cleric" else "c", (cx - self.hip - 1, ty + length - 3,
                                                           2 * self.hip + 2, 1))
        else:
            chest = height - 5
            b.part(cx - sh, ty, _taper(chest, sh, waist, "t", "T", "u"))
            skirt = _taper(6, waist, sh if female else waist + 1, "t", "T", "u")
            b.part(cx - len(skirt[0]) // 2, ty + chest - 1, skirt)
            if not back:
                b.dots("T", (cx - 1, ty + 3, 1, chest - 5))        # the fold of the tunic
        belt_y = ty + height - 6
        b.part(cx - waist, belt_y, ["b" * (2 * waist)] * 2)
        if not back:
            b.part(cx - 2, belt_y, ["yyyy", "yYYy"])
            if female:
                b.dots("S", (cx - 2, ty, 4, 1), (cx - 1, ty + 1, 2, 1))
            else:
                b.dots("c", (cx - 3, ty, 6, 1), (cx - 1, ty + 1, 2, 1))

    def _arms(self) -> None:
        b, w, sh, cx = self.b, self.spec.limb, self.sh, self.cx
        top, hand_y = self.torso_y + 1, self._hand_y()
        length = hand_y - top
        bare = self.race == "orc" and self.role in ("warrior", "villager", "rogue")
        main, dark = ("s", "S") if bare else (("t", "T") if self.robe else ("c", "C"))
        for side in (-1, 1):
            rows = []
            for j in range(length):
                inset = max(0, 2 - j)
                row = "." * inset + main * (w - inset - 1) + dark
                rows.append(row)
            rows[-4:] = ["B" * w, "B" * (w - 1) + "b", "B" * (w - 1) + "b", "b" * w]
            hand = ["s" * w, "s" * w, "s" * (w - 1) + "S", "." + "S" * (w - 2) + "."]
            x = cx - sh - w + 1 if side < 0 else cx + sh - 1
            if side > 0:
                rows = [r[::-1] for r in rows]
            b.use("arms", "arm-left" if side < 0 else "arm-right")
            b.part(x, top, rows)
            b.part(x, hand_y, hand)

    def _ears(self) -> None:
        b, cx, hy = self.b, self.cx, self.head_y
        if self.spec.ears == "cat":
            return
        b.name = "head"
        rows = _EARS[self.spec.ears]
        width = len(rows[0])
        y = hy + (8 if self.spec.ears == "round" else 6)
        b.part(cx - 6 - width + 1, y, rows)
        b.part(cx + 6 - 1, y, [r[::-1] for r in rows])

    def _cat_ears(self) -> None:
        b = self.b
        b.name = "ears"
        b.part(self.cx - 8, self.head_y - 2, _CAT_EAR)
        b.part(self.cx + 3, self.head_y - 2, [r[::-1] for r in _CAT_EAR])

    def _neck(self) -> None:
        self.b.name = "head"
        self.b.part(self.cx - 3, self.head_y + 13, ["ssssss", "SSSSSS", "ssssss"], line=False)

    def _face(self, rows: list[str], left: int, hair: str) -> None:
        dome = _SKULL if hair == "bald" else []
        self.b.name = "face"
        first = "s" * 11 + rows[0][11:] if dome else rows[0]      # no hair, no shadow under it
        self.b.part(left, self.head_y + 4 - len(dome), [*dome, first, *rows[1:]])

    def _hat(self, view: str) -> None:
        b, cx, hy = self.b, self.cx, self.head_y
        b.name = "hat"
        if self.role == "mage":
            b.part(cx - 9, hy - 4, _sym([
                "........t", ".......ut", "......utt", ".....uttt", "....utttt", "...uttttt",
                "..yyyyyyy",
            ]))
            b.part(cx - 10, hy + 3, _sym(["..uuuuuuuu", "tttttttttt", "..TTTTTTTT"]))
            b.dots("M", (cx - 2, hy + 1, 2, 1), (cx - 1, hy))
        elif self.role == "rogue":
            if view == "back":
                b.part(cx - 10, hy - 1, _sym([
                    ".....ttttt", "...ttttttt", "..uutttttt", ".uuttttttt", ".utttttttt",
                    ".ttttttttt", ".ttttttttt", ".ttttttttt", ".ttttttttt", ".ttttttttt",
                    ".ttttttttt", "..Tttttttt", "...TTtttTT", "....TTTTTT",
                ]))
            elif view == "side":
                b.part(cx - 9, hy - 1, [
                    "......tttttt......", "....uutttttttt....", "..uuttttttttttt...",
                    ".uutttttttttttttt.", ".utttttttttttttTT.", ".ttttttttttTTT....",
                    ".tttttttttT.......", ".tttttttTT........", ".ttttttT..........",
                    ".TtttttT..........", ".TttttT...........", "..TtttT...........",
                    "..TTTT............",
                ])
            else:
                b.part(cx - 10, hy - 1, _sym([
                    ".....ttttt", "...uuttttt", "..uutttttt", ".uttttttTT", ".tttTTT...",
                    ".ttT......", ".ttT......", ".tT.......", ".tT.......", ".tT.......",
                    ".tT.......", ".ttT......", "..TtT.....",
                ]))

    def front(self, hair: str, beard: bool) -> None:
        b, cx, hy = self.b, self.cx, self.head_y
        self._cape(False)
        self._tail()
        if hair == "long" and self.role != "rogue":
            b.name = "hair-back"
            b.part(cx - 8, hy + 6, _taper(18, 7, 8, "H", "H", "H"))
        self._legs()
        self._torso()
        self._armour()
        self._arms()
        if self.spec.ears == "round":
            self._ears()
        self._neck()
        self._face(["SSSSSSSSSSSS"] + ["ssssssssssss"] * 7
                   + [".ssssssssss.", "..SssssssS..", "...SSSSSS..."], cx - 6, hair)
        for ex in (cx - 4, cx + 2):
            b.use("face", "face")
            b.dots("H", (ex, hy + 7, 2, 1))
            b.use("face", "eyes")
            b.dots("e", (ex, hy + 8, 2, 2))
            b.dots("w", (ex, hy + 8))
            b.dots("i", (ex + 1, hy + 9))
        b.use("face", "face")
        b.dots("S", (cx, hy + 10, 1, 2))
        if self.gender == "female":
            b.use("face", "eyes")
            b.dots("e", (cx - 5, hy + 8), (cx + 4, hy + 8))
            b.use("face", "face")
            b.dots("R", (cx - 5, hy + 11, 2, 1), (cx + 3, hy + 11, 2, 1))
        b.dots("x", (cx - 1, hy + 12, 2, 1))
        if b.rig:
            b.use("face", "lids")
            b.dots("e", (cx - 4, hy + 9, 2, 1), (cx + 2, hy + 9, 2, 1))
            b.use("face", "face")
        if self.race == "catfolk":
            b.part(cx - 2, hy + 10, ["ffff", "ffff", ".ff."], line=False)
            b.dots("x", (cx - 1, hy + 10, 2, 1))
            b.dots("e", (cx - 1, hy + 12, 2, 1), (cx - 7, hy + 10, 3, 1), (cx + 4, hy + 10, 3, 1))
        if self.race == "orc":
            b.dots("S", (cx - 5, hy + 6, 4, 2), (cx + 1, hy + 6, 4, 2))
            b.dots("e", (cx - 3, hy + 12, 6, 1))
            b.dots("w", (cx - 3, hy + 11, 1, 2), (cx + 2, hy + 11, 1, 2))
        if self.race == "dwarf":
            b.part(cx - 2, hy + 10, [".ss.", "sssS"])
        if beard:
            b.name = "beard"
            b.part(cx - 6, hy + 11, _sym([
                "hh....", "hhhllh", "hhhhhh", "hhhhHH", "hhhhhh", ".hhhhh", ".hHhhh", "..hhHh",
                "...HHh", "....HH",
            ]))
            b.dots("x", (cx - 1, hy + 12, 2, 1))
        b.name = "hair"
        b.part(cx - 9, hy, _HAIR_FRONT[hair])
        if self.race == "dwarf" and self.gender == "female":
            braid = ["hh", "hl", "hh", "hl", "hh", "yy", "hH"]
            b.part(cx - 8, hy + 11, braid)
            b.part(cx + 6, hy + 11, [r[::-1] for r in braid])
        if self.spec.ears in ("long", "pointed"):
            self._ears()
        if self.spec.ears == "cat":
            self._cat_ears()
        self._hat("front")
        self._shield(False)
        self._weapon(False)

    def back(self, hair: str, beard: bool) -> None:
        b, cx, hy, ty = self.b, self.cx, self.head_y, self.torso_y
        self._weapon(True)
        self._legs()
        self._torso(back=True)
        self._arms()
        self._cape(True)
        if self.role == "ranger":
            b.name = "quiver"
            for i, ax in enumerate((cx + 1, cx + 4, cx + 7)):
                b.line([(ax - 2, ty + 5), (ax, ty - 2 + i)], "c", 1)
            b.line([(cx - 3, ty + 11), (cx + 3, ty + 4)], "B", 5)
        self._ears()
        self._neck()
        self._face(["ssssssssssss"] * 8 + [".ssssssssss.", "..SssssssS..", "...SSSSSS..."], cx - 6, hair)
        b.name = "hair"
        b.part(cx - 9, hy, _back_hair(_HAIR_FRONT[hair], height=13, full=13, crown=6, nape=9))
        if hair == "ponytail":
            b.dots("y", (cx - 2, hy + 9, 4, 1))
            b.part(cx - 3, hy + 10, _sym([".hh", "hhh", "hhh", "Hhh", "Hhh", ".Hh", ".HH", "..H"]))
        if self.spec.ears == "cat":
            self._cat_ears()
        self._tail(back=True)
        self._hat("back")
        self._shield(True)

    def side(self, hair: str, beard: bool) -> None:
        b, cx, hy, ty = self.b, self.cx, self.head_y, self.torso_y
        w, height = self.spec.limb, self.spec.torso
        half = max(4, self.sh - 2)
        if self.role in ("rogue", "ranger", "warrior"):
            b.name = "cape"
            colour = ("q", "Q") if self.role == "warrior" else ("t", "T")
            length = self.boots_y - ty + 2
            rows = []
            for j in range(length):
                reach = 4 + (j * 7) // length
                rows.append("." * (11 - reach) + colour[1] + colour[0] * (reach - 1))
            b.part(cx - 11, ty, rows)
        self._tail(side=True)
        top = ty + height - 3
        rows = self.boots_y - top + 1
        bare = self.race == "halfling"
        for dx, shade in ((0, True), (-w + 1, False)):     # the far leg first, a step behind
            limb = "far" if shade else "near"
            b.use("legs", f"legs-{limb}")
            b.part(cx + dx - 1, top, (["P" * w] if shade else ["p" * (w - 1) + "P"]) * rows)
            upper, sole = ("S", "S") if bare and shade else ("s", "S") if bare else \
                          ("O", "O") if shade else ("o", "O")
            b.use("legs", f"boot-{limb}")
            b.part(cx + dx - 1, self.boots_y, [upper * w] * 5 + [upper * (w + 2), upper * (w + 2),
                                                                 sole * (w + 2)])
        b.name = "body"
        if self.robe:
            length = self.boots_y - ty + 6
            b.part(cx - half - 2, ty, _taper(length, half, half + 2, "t", "T", "u"))
        else:
            b.part(cx - half, ty, _taper(height, half, half, "t", "T", "u"))
        b.part(cx - half, ty + height - 6, ["b" * (2 * half)] * 2)
        b.dots("y", (cx + half - 2, ty + height - 6, 2, 2))
        if self.role == "warrior":
            b.name = "armour"
            b.part(cx - half + 1, ty + 1, _taper(height - 7, half - 1, half - 1, "m", "n", "M"))
        b.use("arms", "arm-near")
        hand_y = self._hand_y()
        main = "t" if self.robe else ("s" if self.race == "orc" else "c")
        b.part(cx - w // 2 - 1, ty + 1, ["." + main * w + "."] + [main * (w + 1) + "."] * (hand_y - ty - 4)
               + ["B" * (w + 1), "B" * (w + 1), "b" * (w + 1)])
        b.use("arms", "hand-near")
        b.part(cx - w // 2, hand_y, ["s" * w, "s" * w, "s" * (w - 1) + "S", "." + "S" * (w - 2) + "."])
        self._neck()
        self._face(["SSSSSSSSSSS."] + ["sssssssssss."] * 7
                   + ["Sssssssssss.", ".SSsssssSS..", "...SSSSS...."], cx - 5, hair)
        b.part(cx + 6, hy + 9, {"dwarf": [".s", "ss", "ss"], "catfolk": ["ff", "fx", "ff"]}
               .get(self.race, ["s", "s"]))
        b.dots("H", (cx + 3, hy + 7, 2, 1))
        b.use("face", "eyes")
        b.dots("e", (cx + 3, hy + 8, 2, 2))
        b.dots("w", (cx + 3, hy + 8))
        b.dots("i", (cx + 4, hy + 9))
        if b.rig:
            b.use("face", "lids")
            b.dots("e", (cx + 3, hy + 9, 2, 1))
        b.use("face", "face")
        b.dots("x", (cx + 4, hy + 12, 2, 1))
        if self.gender == "female":
            b.dots("R", (cx + 2, hy + 11, 2, 1))
        if self.race == "orc":
            b.dots("w", (cx + 5, hy + 11, 1, 2))
        if beard:
            b.name = "beard"
            b.part(cx, hy + 10, ["hh.....", "hhhhlh.", "hhhhhhh", "Hhhhhhh", ".hhhhhh", ".HhHhh.",
                                 "..hhhh.", "...HH.."])
        b.name = "hair"
        b.part(cx - 9, hy, _HAIR_SIDE[hair])
        ears = self.spec.ears
        b.name = "head"
        if ears == "round":
            b.part(cx - 2, hy + 8, [".s", "sR", "sS"])
        elif ears == "long":
            b.part(cx - 6, hy + 6, ["s.....", "sss...", ".sRss.", "...sSs"])
        elif ears == "pointed":
            b.part(cx - 5, hy + 7, ["s....", "sRs..", ".sRs.", "..SSS"])
        else:
            b.name = "ears"
            b.part(cx - 2, hy - 2, _CAT_EAR)
        self._hat("side")
        b.name = "weapon"
        self._side_weapon()


def figure(build: _Build, race: str, gender: str, role: str) -> _Tall:
    shoulder, torso, legs, limb = BODY[race]
    base = RACES[race]
    spec = Race(shoulder, torso, legs, limb, base.skin, base.ears, base.hair)
    female = gender == "female"
    sh = shoulder[female]
    boots_y = FLOOR - 7
    torso_y = boots_y - legs - torso + 1
    return _Tall(build, spec, race, gender, role, sh, sh + (1 if female else 0), boots_y,
                 torso_y + torso - 1, torso_y, torso_y - 16, role in ("mage", "cleric"),
                 cx=CX, floor=FLOOR, blade=22, bow=17)
