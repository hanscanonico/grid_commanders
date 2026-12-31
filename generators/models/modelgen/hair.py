"""A general's hair and what they wear on their head, laid over the sculpted `Face`.

A head of hair is a shell over the skull, combed: `flow` says which way the strands
lie, and the relief and the paint both follow it. What hangs clear of the skull is
locks, each a tapering tube with the same strands on it. Units are the face's own.
"""

from __future__ import annotations

import math

import numpy as np

from . import sculpt
from .face import CORE, EYE_X, EYE_Z, Face
from .sculpt import bell, curve, noise, ridges, smooth

# The hairline's height round the head, by degrees from straight ahead.
ROUND = (0, 22, 40, 54, 66, 76, 98, 114, 180)
SOFT_LINE = (0.55, 0.56, 0.46, 0.27, -0.04, 0.06, 0.0, -0.42, -0.6)
LINE = (0.63, 0.65, 0.57, 0.33, -0.04, 0.06, 0.0, -0.42, -0.6)
RECEDING = (0.72, 0.86, 0.80, 0.42, -0.02, 0.06, 0.0, -0.42, -0.6)


class Hair:
    def __init__(self, face: Face) -> None:
        self.face = face
        self.k = face.k
        self.lk = face.lk
        p = CORE + face.away * face.reach[..., None]
        self.x, self.y, self.z = p[..., 0], p[..., 1], p[..., 2]
        self.turn = np.degrees(np.arctan2(np.abs(p[..., 0]), p[..., 1] + 0.08))
        self.lon = face.lon
        self.depth = np.zeros(self.x.shape)  # how thick the hair stands, before its strands
        self.side = self.lk.side

    @property
    def capped(self) -> bool:
        return self.lk.wears("bandana", "fieldcap", "cap")

    # ---------------------------------------------------------------- laying hair

    def grown(self, line=None, soft: float = 0.07):
        """1 where hair grows, easing off over the hairline."""
        if line is None:
            line = SOFT_LINE if self.lk.woman else LINE
        height = curve(ROUND, line, self.turn)
        ragged = 0.022 * noise(self.x * 13, self.y * 13, self.z * 5, 41) if self.k.hi else 0.0
        return smooth(self.z - height + ragged, -0.015, soft)

    def pressed(self, depth):
        """Hair lies flat under whatever is worn over it."""
        return depth * (1.0 - 0.78 * smooth(self.z - 0.1 * self.y, 0.22, 0.42)) if self.capped else depth

    def back(self):
        """Strands combed from the forehead to the nape."""
        return np.arctan2(self.x, self.z + 0.25) * 2.4

    def down(self):
        """Strands falling every way from the crown."""
        return self.lon * 2.2

    def across(self):
        """Strands swept off a parting, over the top and down the sides."""
        return np.arctan2(self.y + 0.1, self.z + 0.3) * 2.4 + self.x * 0.25

    def lay(
        self, depth, flow, clump: float = 5.0, rough: float = 0.34, role: str = "hair", label: str = "hair"
    ) -> None:
        """The shell itself. Everything under it is dropped from the game's skull."""
        depth = self.pressed(np.asarray(depth, float))
        self.depth = np.maximum(self.depth, depth)
        self.face.hide_under(depth)
        rise, tint = 0.0, None
        if self.k.hi:
            wander = 0.1 * noise(self.x * 2.2, self.y * 2.2, self.z * 2.2, 42)
            clumps = ridges((flow + wander) * clump, self.z * 0.8, self.y * 0.8, 43)
            locks = ridges((flow + wander) * clump * 2.7, self.z, self.y, 44)
            fine = ridges((flow + wander) * clump * 8.0, self.z * 1.4, self.y * 1.4, 45)
            # Round the crown's pole every strand would meet in a star.
            calm = smooth(np.hypot(self.x, self.y - CORE[1]), 0.05, 0.4)
            rise = (
                calm * np.minimum(depth, 0.16) * rough * ((clumps - 0.6) + 0.55 * (locks - 0.6) + 0.22 * (fine - 0.6))
            )
            tint = strands(clumps, locks, fine)
        self.face.shell(role, label, np.where(depth > 0.004, depth + rise, -0.03), tint, boost=1.5)

    def lock(
        self, path, label: str = "lock", twist: float = 0.0, sides=(6, 36), rows=(9, 90), role: str = "hair"
    ) -> None:
        """One tress along ((x, y, z), across, forward) stations."""
        u = self.face.unit
        stations = [(self.face.place(at), a * u, b * u) for at, a, b in path]
        size = max(max(a, b) for _, a, b in path) * u
        seed = int(abs(path[0][0][0]) * 91 + abs(path[-1][0][2]) * 37) + len(label)

        def comb(angle, t):
            turn = angle + twist * t
            c, s = np.cos(turn), np.sin(turn)
            return (
                ridges(c * 2.2, s * 2.2, t * 0.9, seed),
                ridges(c * 5.5, s * 5.5, t * 1.4, seed + 1),
                ridges(c * 14, s * 14, t * 2.0, seed + 2),
            )

        def relief(angle, t, _points):
            if not self.k.hi:
                return np.zeros(np.broadcast_shapes(angle.shape, t.shape))
            a, b, c = comb(angle, t)
            return size * (0.34 * (a - 0.6) + 0.18 * (b - 0.6) + 0.07 * (c - 0.6))

        def tint(angle, t, _points):
            return strands(*comb(angle, t))

        part = sculpt.limb(self.k, stations, role, label, sides, rows, relief, tint if self.k.hi else None, boost=1.2)
        self.face.bind(part)

    def curtain(
        self, hem, start: float, out: float, label: str = "curtain", top: float = 0.3, curl: float = 0.0
    ) -> None:
        """Hair hanging round the back from `start` degrees either side of the face.

        `hem(turn)` is how low it hangs, by how far round the head it is.
        """
        k = self.k
        columns, rows = (260, 160) if k.hi else (26, 9)
        # Round the outside and back along the inside, so it has an edge at the face.
        half = columns // 2
        s = np.concatenate([np.linspace(-1, 1, half), np.linspace(1, -1, columns - half)])
        inner = np.concatenate([np.zeros(half), np.ones(columns - half)])
        turn = (180.0 - start) * s
        around = np.abs(180.0 - np.abs(turn))
        t = np.linspace(0.0, 1.0, rows)[:, None]
        low = hem(around)[None, :]
        z = top + (low - top) * t
        angle = np.radians(-90.0 + turn)[None, :]
        # It lies on the skull, then hangs; the hem tucks in a little.
        swell = 1.0 + out * np.sin(np.clip(t * 1.15, 0, 1) * math.pi) ** 0.7 - curl * smooth(t, 0.72, 1.0)
        thick = 0.1 * smooth(t, 1.08, 0.6) + 0.02
        flow = turn[None, :] / 26.0 + 0.12 * np.sin(t * 5 + turn[None, :] / 40.0)
        rise, tint = 0.0, None
        if k.hi:
            a, b, c = (
                ridges(flow * 2.0, t * 0.8, 0.0, 51),
                ridges(flow * 5.4, t, 0.0, 52),
                ridges(flow * 16, t * 1.6, 0.0, 53),
            )
            rise = 0.075 * (a - 0.6) + 0.035 * (b - 0.6) + 0.014 * (c - 0.6)
            tint = strands(a, b, c)
        swell = swell + 0.035 * np.sin(t * 9.0 + np.abs(turn[None, :]) / 22.0) * smooth(t, 0.3, 0.8) * (1 - curl * 5)
        reach = swell + (rise * (1 - inner) if k.hi else 0.0) - thick * inner
        x = np.cos(angle) * 0.74 * reach
        y = -0.1 + np.sin(angle) * 0.86 * reach
        points = np.stack(np.broadcast_arrays(x, y, z), -1)
        self.face.bind(sculpt.grid(k, self.face.place(points), "hair", label, tint=tint, boost=1.2))

    # ---------------------------------------------------------------- the styles

    def bald(self) -> None:
        if self.lk.age != "old":
            return
        ring = self.grown() * smooth(self.turn, 62, 78) * smooth(self.z, 0.3, 0.12)
        self.lay(0.035 * ring, self.back(), 7.0, 0.5)

    def buzz(self) -> None:
        self.lay(0.032 * self.grown(soft=0.04) * (1.0 - 0.5 * smooth(self.z, 0.35, 0.05)), self.back(), 13.0, 0.5)

    def short(self) -> None:
        old = self.lk.age == "old"
        grown = self.grown(RECEDING if old else LINE)
        top = smooth(self.z, 0.25, 0.7)
        quiff = (
            0.0
            if self.capped or old
            else 0.11 * bell(self.turn / 34, 1.0) * smooth(self.z, 0.58, 0.8) * smooth(self.y, 0.0, 0.4)
        )
        self.lay((0.055 + 0.075 * top + quiff) * grown, self.back() + self.x * 0.4, 5.0, 0.42)
        if not self.capped and not old:
            for i, x in enumerate((-0.3, -0.12, 0.07, 0.25)):
                lean = self.side * 0.12
                self.lock(
                    [
                        ((x * 0.9, 0.42, 0.88), 0.05, 0.04),
                        ((x, 0.66, 0.93 + 0.02 * (i % 2)), 0.085, 0.05),
                        ((x + lean * 0.7, 0.79, 0.84), 0.06, 0.035),
                        ((x + lean * 1.3, 0.8, 0.74 + 0.03 * (i % 2)), 0.012, 0.01),
                    ],
                    "fringe",
                )

    def sidepart(self) -> None:
        old = self.lk.age == "old"
        grown = self.grown(RECEDING if old else LINE)
        part = self.side * 0.3
        away = (self.x - part) * -self.side
        top = smooth(self.z, 0.2, 0.68)
        sweep = 0.1 * smooth(away, 0.0, 0.3) * smooth(self.y, -0.6, 0.3) * top
        groove = 1.0 - 0.75 * bell(self.x - part - 0.05 * self.y, 0.03) * smooth(self.y, -0.45, -0.2) * smooth(
            self.z, 0.5, 0.65
        )
        self.lay((0.05 + 0.07 * top + sweep) * grown * groove, self.across(), 4.6, 0.4)
        s = -self.side
        for i, (y, rise) in enumerate(((0.52, 0.0), (0.4, 0.05), (0.27, 0.07))):
            self.lock(
                [
                    ((part * 0.9, y, 0.86 + rise * 0.6), 0.03, 0.05),
                    ((s * 0.05, y + 0.12, 0.98 + rise), 0.075, 0.1),
                    ((s * 0.38, y + 0.08, 0.88 + rise), 0.08, 0.11),
                    ((s * 0.62, y - 0.08, 0.6 + rise), 0.055, 0.08),
                    ((s * 0.7, y - 0.25, 0.38 + rise), 0.012, 0.02),
                ],
                "swoop%d" % i,
            )

    def long(self) -> None:
        if self.lk.woman:
            part = self.side * 0.16
            top = smooth(self.z, 0.0, 0.6)
            groove = 1.0 - 0.6 * bell(self.x - part, 0.035) * smooth(self.z, 0.55, 0.75)
            self.lay((0.07 + 0.075 * top) * self.grown() * groove, self.down() + self.across() * 0.4, 4.6, 0.36)
            self.curtain(lambda turn: -1.75 - 0.55 * smooth(turn, 60, 150), 62, 0.2)
            for s in (-1.0, 1.0):
                self._face_lock(s, part, -1.62 - 0.1 * s)
                self.lock(
                    [
                        ((s * 0.66, 0.12, 0.42), 0.09, 0.13),
                        ((s * 0.84, 0.16, -0.2), 0.11, 0.15),
                        ((s * 0.86, 0.2, -0.95), 0.11, 0.13),
                        ((s * 0.72, 0.36, -1.55), 0.1, 0.1),
                        ((s * 0.62, 0.52, -2.15), 0.05, 0.05),
                        ((s * 0.66, 0.54, -2.42), 0.01, 0.01),
                    ],
                    "tress",
                    1.4,
                )
            return
        # A man's mane, pushed straight back off the forehead and down to the shoulders.
        top = smooth(self.z, 0.1, 0.7)
        self.lay((0.07 + 0.07 * top) * self.grown(), self.back(), 4.4, 0.42)
        self.curtain(lambda turn: -1.12 - 0.35 * smooth(turn, 70, 150), 78, 0.2)
        for s in (-1.0, 1.0):
            self.lock(
                [
                    ((s * 0.34, 0.62, 0.72), 0.06, 0.05),
                    ((s * 0.6, 0.48, 0.52), 0.1, 0.08),
                    ((s * 0.8, 0.2, 0.02), 0.09, 0.12),
                    ((s * 0.86, 0.08, -0.6), 0.09, 0.13),
                    ((s * 0.76, 0.12, -1.2), 0.05, 0.08),
                    ((s * 0.74, 0.18, -1.42), 0.01, 0.015),
                ],
                "tress",
                0.8,
            )

    def _face_lock(self, s: float, part: float, tip: float) -> None:
        """The front of parted hair: off the parting, round the cheek and down."""
        self.lock(
            [
                ((part + s * 0.02, 0.5, 0.88), 0.05, 0.04),
                ((part * 0.5 + s * 0.27, 0.66, 0.79), 0.12, 0.05),
                ((s * 0.56, 0.52, 0.42), 0.11, 0.07),
                ((s * 0.7, 0.4, -0.16), 0.085, 0.09),
                ((s * 0.7, 0.42, -0.78), 0.08, 0.08),
                ((s * 0.62, 0.52, tip + 0.3), 0.045, 0.045),
                ((s * 0.56, 0.52, tip), 0.01, 0.01),
            ],
            "face_lock",
            0.9,
            rows=(12, 110),
        )

    def _pulled_back(self, depth: float = 0.06) -> None:
        top = smooth(self.z, 0.2, 0.7)
        self.lay((depth + 0.035 * top) * self.grown(), self.back(), 6.0, 0.42)

    def _wisps(self) -> None:
        """The few strands at the temples that never stay tied."""
        for s in (-1.0, 1.0):
            self.lock(
                [
                    ((s * 0.4, 0.6, 0.66), 0.03, 0.025),
                    ((s * 0.6, 0.52, 0.36), 0.035, 0.03),
                    ((s * 0.68, 0.42, -0.05), 0.03, 0.03),
                    ((s * 0.64, 0.44, -0.44 - 0.12 * (s > 0)), 0.006, 0.006),
                ],
                "wisp",
            )

    def ponytail(self) -> None:
        self._pulled_back(0.065)
        s = self.side
        if not self.capped:
            self.lock(
                [
                    ((-s * 0.18, 0.56, 0.88), 0.05, 0.05),
                    ((s * 0.12, 0.72, 0.84), 0.11, 0.05),
                    ((s * 0.42, 0.64, 0.6), 0.1, 0.05),
                    ((s * 0.6, 0.5, 0.28), 0.05, 0.04),
                    ((s * 0.66, 0.44, 0.06), 0.008, 0.008),
                ],
                "fringe",
            )
        self._wisps()
        root = (s * 0.12, -0.9, 0.52)
        tie = [((s * 0.1, -0.84, 0.48), 0.13, 0.13), ((s * 0.15, -0.99, 0.56), 0.13, 0.13)]
        for i, (dx, dy, drop, wide) in enumerate(
            ((0.0, 0.0, 0.0, 0.2), (0.12, 0.05, 0.22, 0.13), (-0.1, 0.04, 0.35, 0.13))
        ):
            self.lock(
                [
                    (root, 0.1, 0.1),
                    ((s * 0.24 + dx * 0.4, -1.14, 0.56), wide * 0.95, wide * 0.8),
                    ((s * 0.42 + dx, -1.24 + dy, 0.12), wide * 1.15, wide),
                    ((s * 0.56 + dx, -1.1 + dy, -0.5), wide * 1.1, wide * 0.95),
                    ((s * 0.68 + dx, -0.88 + dy, -1.05 + drop), wide * 0.7, wide * 0.6),
                    ((s * 0.66 + dx, -0.8 + dy, -1.6 + drop), 0.012, 0.012),
                ],
                "tail%d" % i,
                1.0 + i * 0.4,
                rows=(12, 110),
            )
        self.wrap(tie)

    def wrap(self, stations, role: str = "cloth_dark") -> None:
        """A band of cloth round a tail."""
        u = self.face.unit
        path = [(self.face.place(at), a * u, b * u) for at, a, b in stations]
        self.face.bind(sculpt.limb(self.k, path, role, "tie", (8, 24), (3, 12)))

    def bun(self) -> None:
        self._pulled_back(0.055)
        if not self.capped:
            self._wisps()
        centre = np.array((0.0, -0.62, 0.86))
        n, m = (120, 90) if self.k.hi else (14, 9)
        a = np.arange(n)[None, :] * math.tau / n
        e = np.linspace(-math.pi / 2, math.pi / 2, m)[:, None]
        r = 0.27
        rise, tint = 0.0, None
        if self.k.hi:
            coil = a * 0.5 + e * 1.6
            one, two, three = (
                ridges(np.cos(coil) * 4, np.sin(coil) * 4, e, 61),
                ridges(coil * 9, e, 0, 62),
                ridges(coil * 26, e, 0, 63),
            )
            rise = 0.05 * (one - 0.6) + 0.025 * (two - 0.6) + 0.01 * (three - 0.6)
            tint = strands(one, two, three)
        reach = r + rise
        points = np.stack(
            np.broadcast_arrays(reach * np.cos(e) * np.cos(a), reach * np.cos(e) * np.sin(a), reach * 0.86 * np.sin(e)),
            -1,
        )
        c, s = math.cos(0.65), math.sin(0.65)
        points = np.stack(
            [points[..., 0], points[..., 1] * c - points[..., 2] * s, points[..., 1] * s + points[..., 2] * c], -1
        )
        self.face.bind(
            sculpt.grid(self.k, self.face.place(centre + points), "hair", "bun", tint=tint, caps=(False, False))
        )
        self.wrap([((0, -0.5, 0.7), 0.2, 0.2), ((0, -0.54, 0.76), 0.2, 0.2)])

    def braid(self) -> None:
        self._pulled_back(0.07)
        self._wisps()
        s = self.side
        path = [
            (0.62, -0.42, -0.42),
            (0.8, -0.12, -0.78),
            (0.82, 0.22, -1.16),
            (0.72, 0.46, -1.55),
            (0.62, 0.62, -1.95),
            (0.58, 0.68, -2.3),
        ]
        knots = np.linspace(0, 1, len(path))
        places = np.linspace(0.0, 1.0, 11)
        spine = np.stack([curve(knots, [p[i] for p in path], places) for i in range(3)], -1)
        for i, (u, y, z) in enumerate(spine):
            size = 0.14 * (1.0 - 0.45 * places[i])
            lean = 0.07 if i % 2 else -0.07
            self.lock(
                [
                    ((s * (u + lean * 1.5), y - 0.02, z + size * 1.5), size * 0.3, size * 0.3),
                    ((s * (u + lean), y + 0.02, z + size * 0.6), size, size * 0.85),
                    ((s * (u - lean * 0.4), y + 0.02, z - size * 0.5), size * 0.85, size * 0.75),
                    ((s * (u - lean * 1.5), y, z - size * 1.3), size * 0.2, size * 0.2),
                ],
                "braid%d" % i,
                sides=(6, 26),
                rows=(5, 30),
            )
        self.wrap([((s * 0.58, 0.68, -2.33), 0.07, 0.07), ((s * 0.58, 0.69, -2.43), 0.07, 0.07)])
        self.lock(
            [
                ((s * 0.58, 0.69, -2.4), 0.06, 0.06),
                ((s * 0.57, 0.7, -2.54), 0.08, 0.07),
                ((s * 0.56, 0.7, -2.74), 0.01, 0.01),
            ],
            "tuft",
        )

    def bob(self) -> None:
        top = smooth(self.z, 0.0, 0.6)
        self.lay((0.08 + 0.07 * top) * self.grown(), self.down(), 4.6, 0.34)
        self.curtain(lambda turn: -0.82 + 0.1 * smooth(turn, 60, 150), 66, 0.24, curl=0.16)
        for s in (-1.0, 1.0):
            self.lock(
                [
                    ((s * 0.42, 0.58, 0.7), 0.09, 0.05),
                    ((s * 0.63, 0.46, 0.36), 0.11, 0.08),
                    ((s * 0.76, 0.36, -0.12), 0.09, 0.12),
                    ((s * 0.76, 0.38, -0.56), 0.085, 0.11),
                    ((s * 0.66, 0.48, -0.9), 0.02, 0.03),
                ],
                "side",
                0.4,
            )
        if not self.capped:
            for i, x in enumerate((-0.42, -0.26, -0.1, 0.07, 0.23, 0.39)):
                self.lock(
                    [
                        ((x * 0.6, 0.42, 0.93), 0.06, 0.04),
                        ((x * 0.95, 0.68, 0.84), 0.11, 0.05),
                        ((x * 1.1, 0.775 - abs(x) * 0.28, 0.56), 0.1, 0.04),
                        ((x * 1.13, 0.775 - abs(x) * 0.33, 0.36 - 0.02 * (i % 2)), 0.045, 0.02),
                    ],
                    "fringe%d" % i,
                )

    def curly(self) -> None:
        grown = self.grown(RECEDING if self.lk.age == "old" else LINE, 0.12)
        top = smooth(self.z, -0.1, 0.6)
        p = np.stack([self.x, self.y, self.z], -1) * 5.2
        rolls = np.zeros(self.x.shape)
        for seed in (71, 72, 73):
            rolls = np.maximum(rolls, 1.0 - np.abs(noise(p[..., 0] + seed, p[..., 1], p[..., 2], seed)) * 1.7)
        depth = self.pressed((0.08 + 0.15 * top) * grown * (0.7 + 0.42 * rolls))
        self.depth = np.maximum(self.depth, depth)
        self.face.hide_under(depth)
        tint = None
        if self.k.hi:
            # Coils wound round the rolls.
            wind = noise(p[..., 0] * 0.8, p[..., 1] * 0.8, p[..., 2] * 0.8, 74) * 26 + rolls * 9
            coil = 0.5 + 0.5 * np.sin(wind)
            fine = 0.5 + 0.5 * np.sin(wind * 3.1 + 1.0)
            depth = np.where(depth > 0.01, depth + 0.02 * (coil - 0.5) * grown + 0.007 * (fine - 0.5) * grown, depth)
            tint = np.repeat((0.42 + 0.5 * rolls * coil + 0.25 * fine)[..., None], 3, -1)
        self.face.shell("hair", "curls", np.where(depth > 0.004, depth, -0.03), tint, boost=1.5)

    def spiky(self) -> None:
        top = smooth(self.z, 0.2, 0.7)
        self.lay((0.045 + 0.06 * top) * self.grown(), self.back(), 5.5, 0.45)
        rows = (
            (0.6, 0.72, 0.62, (-0.36, -0.12, 0.12, 0.36)),
            (0.32, 0.9, 0.42, (-0.46, -0.23, 0.0, 0.23, 0.46)),
            (-0.05, 0.96, 0.05, (-0.5, -0.25, 0.0, 0.25, 0.5)),
            (-0.45, 0.86, -0.5, (-0.4, -0.13, 0.13, 0.4)),
        )
        for r, (y, z, lean, across) in enumerate(rows):
            for i, x in enumerate(across):
                drop = 0.42 * x * x
                tall = 0.3 + 0.07 * ((i * 7 + r * 3) % 3)
                self.lock(
                    [
                        ((x, y, z - drop - 0.03), 0.11, 0.09),
                        ((x * 1.12, y + lean * 0.12, z - drop + tall * 0.45), 0.09, 0.07),
                        ((x * 1.35 + 0.05 * self.side, y + lean * 0.35, z - drop + tall), 0.008, 0.008),
                    ],
                    "spike%d%d" % (r, i),
                    sides=(5, 26),
                    rows=(5, 40),
                )

    def hood(self) -> None:
        """A cloak's hood, up: the opening stands off the brow and falls in folds to the shoulders."""
        self.lay(0.05 * self.grown(), self.down(), 5.0)
        for s in (-1.0, 1.0):
            self.lock(
                [
                    ((s * 0.06, 0.6, 0.8), 0.05, 0.04),
                    ((s * 0.32, 0.67, 0.62), 0.09, 0.045),
                    ((s * 0.56, 0.52, 0.24), 0.07, 0.05),
                    ((s * 0.62, 0.46, -0.3), 0.045, 0.045),
                    ((s * 0.56, 0.5, -0.68), 0.01, 0.01),
                ],
                "face_lock",
            )
        k = self.k
        columns, rows = (240, 200) if k.hi else (24, 18)
        s = np.linspace(-1, 1, columns)[None, :]
        t = np.linspace(0, 1, rows)[:, None]
        # `s` runs from one edge of the opening over the crown to the other; `t` from the opening back.
        over = s * math.radians(128)
        rim = np.stack([np.sin(over) * 0.76, 0.62 - 0.3 * smooth(np.abs(s), 0.35, 1.0), np.cos(over) * 0.98 + 0.06], -1)
        rim = np.where(
            (np.abs(over) > math.radians(90))[..., None],
            np.stack([np.sign(s) * 0.72, 0.28 + 0 * s, -0.05 - (np.abs(over) - math.radians(90)) * 1.6], -1),
            rim,
        )
        rear = np.stack(
            [np.sin(over * 0.98) * 0.5, -1.02 + 0 * s, np.cos(over) * 0.55 - 0.1 - 0.55 * smooth(np.abs(s), 0.5, 1.0)],
            -1,
        )
        bow = np.sin(t * math.pi) ** 0.75
        body = rim * (1 - t)[..., None] + rear * t[..., None]
        away = np.stack([np.sin(over) * (1 + 0 * t), -0.25 + 0 * over * t, np.cos(over) * (1 + 0 * t) * 0.9], -1)
        body = body + away * (0.34 * bow)[..., None]
        if k.hi:
            fold = ridges(s * 5 + 0.8 * noise(s * 2, t * 3, 0, 81), t * 1.1, 0, 82) ** 2 * smooth(t, 0.12, 0.5)
            body = body + away * (0.05 * (fold - 0.4))[..., None] * smooth(np.abs(s), 1.02, 0.8)[..., None]
        self.face.bind(sculpt.grid(k, self.face.place(body), "cloth", "hood", wrap=False))
        inside = body - away * 0.045
        self.face.bind(sculpt.grid(k, self.face.place(inside), "cloth_dark", "lining", wrap=False))
        u = self.face.unit
        edge = [(self.face.place(p), 0.042 * u, 0.042 * u) for p in body[0][:: max(1, columns // 22)]]
        self.face.bind(sculpt.limb(k, edge, "cloth_light", "hem", (5, 14), (18, 120)))

    # ---------------------------------------------------------------- headgear

    def band(
        self, low: float, high: float, role: str, out: float = 0.03, tilt: float = 0.0, label: str = "band"
    ) -> None:
        """A strip of cloth or leather tight round the hair between two heights."""
        z = self.z + tilt * self.y
        inside = smooth(z, low - 0.01, low + 0.02) * smooth(z, high + 0.01, high - 0.02)
        rise = 0.006 * noise(self.x * 6, self.y * 6, self.z * 30, 91) if self.k.hi else 0.0
        self.face.shell(role, label, np.where(inside > 0.02, out * inside + rise, -0.05), over=self.depth * 0.9)

    def tails(self, x: float, z: float, role: str) -> None:
        """A knot at the back and its two loose ends."""
        u = self.face.unit
        knot = self.face.place((x, -1.06, z))
        self.face.bind(self.k.ellipsoid(knot, (0.1 * u, 0.07 * u, 0.08 * u), role, 5, 8, "knot"))
        for s, drop in ((-1.0, 0.75), (1.0, 0.95)):
            path = [
                (self.face.place((x, -1.08, z)), 0.05 * u, 0.02 * u),
                (self.face.place((x + s * 0.12, -1.2, z - drop * 0.35)), 0.09 * u, 0.018 * u),
                (self.face.place((x + s * 0.2, -1.12, z - drop)), 0.08 * u, 0.012 * u),
            ]
            self.face.bind(sculpt.limb(self.k, path, role, "tail", (6, 20), (5, 40)))

    def headband(self) -> None:
        self.band(0.4, 0.6, "cloth_light", 0.04, -0.12)
        self.tails(0.1, 0.32, "cloth_light")

    def bandana(self) -> None:
        z = self.z - 0.1 * self.y
        cover = smooth(z, 0.36, 0.42)
        fold = 0.0
        if self.k.hi:
            fold = 0.03 * (ridges(self.y * 3 + self.x, self.z * 9, 0.0, 92) - 0.6) * smooth(z, 0.4, 0.5)
        self.face.shell("cloth", "bandana", np.where(cover > 0.02, 0.055 * cover + fold, -0.05), over=self.depth)
        self.face.hide_under(np.where(cover > 0.9, 1.0, 0.0))
        self.band(0.34, 0.5, "cloth_dark", 0.075, -0.1, "bandana_hem")
        self.tails(0.12, 0.3, "cloth")

    def _hoop(self, rings, role: str, label: str, relief=None) -> None:
        """A stack of rings round the head: (height, half width, front, back)."""
        n, m = (180, 100) if self.k.hi else (22, 12)
        a = sculpt.ring_angles(n)[None, :]
        t = np.linspace(0, 1, m)
        knots = np.linspace(0, 1, len(rings))
        z, wide, front, rear = (curve(knots, [r[i] for r in rings], t)[:, None] for i in range(4))
        c, s = np.cos(a), np.sin(a)
        y = np.where(s > 0, s * front, s * rear)
        rise = relief(a, t[:, None]) if relief is not None and self.k.hi else 0.0
        points = np.stack(np.broadcast_arrays(c * (wide + rise), y * (1 + rise), z + 0.07 * y * 0.5), -1)
        self.face.bind(sculpt.grid(self.k, self.face.place(points), role, label))

    def _peak(self, z: float, out: float, drop: float, role: str = "polish") -> None:
        """The hard brim over the eyes, with an edge to it."""
        n, m = (120, 40) if self.k.hi else (13, 6)
        s = np.linspace(-1, 1, n)[None, :]
        around = np.concatenate([np.linspace(0, 1, m // 2), np.linspace(1, 0, m - m // 2)])[:, None]
        under = np.concatenate([np.zeros(m // 2), np.ones(m - m // 2)])[:, None]
        a = s * math.radians(62)
        reach = out * np.maximum(1 - s**2, 0.0) ** 0.55 * around
        x = np.sin(a) * (0.74 + 0.4 * reach)
        y = -0.06 + np.cos(a) * 0.86 + reach
        height = z - drop * around**1.3 * np.maximum(1 - s**2, 0.0) ** 0.4 - 0.1 * s**2 - under * 0.028
        points = np.stack(np.broadcast_arrays(x, y, height), -1).transpose(1, 0, 2)
        self.face.bind(sculpt.grid(self.k, self.face.place(points), role, "peak"))

    def _badge(self, y: float, z: float, r: float = 0.1) -> None:
        u = self.face.unit
        at = self.face.place((0, y, z))
        disc = self.k.cyl(at - (0, 0.03 * u, 0), at + (0, 0.05 * u, 0), r * u, r * 0.8 * u, "gold", 8, 0.0008, "badge")
        self.face.bind(disc)
        if self.k.hi:
            for turn in range(4):
                a = turn * math.pi / 4
                ray = np.array((math.cos(a), 0.0, math.sin(a))) * r * 1.35 * u
                self.face.bind(self.k.cyl(at - ray, at + ray, 0.018 * u, None, "gold", 5, 0.0, "ray"))

    def fieldcap(self) -> None:
        """A soft patrol cap, its crown creased and sagging a little."""

        def crease(a, t):
            return 0.03 * (ridges(np.cos(a) * 2.5, np.sin(a) * 2.5, t * 4, 93) - 0.6) * smooth(t, 0.25, 0.6)

        self._hoop(
            [
                (0.34, 0.775, 0.86, 1.02),
                (0.55, 0.8, 0.87, 1.04),
                (0.8, 0.82, 0.87, 1.06),
                (1.02, 0.79, 0.8, 1.05),
                (1.09, 0.55, 0.52, 0.8),
            ],
            "cloth",
            "cap",
            crease,
        )
        self._hoop(
            [(0.35, 0.79, 0.875, 1.035), (0.45, 0.795, 0.88, 1.04), (0.56, 0.8, 0.885, 1.04)], "cloth_dark", "cap_band"
        )
        self._peak(0.42, 0.34, 0.13, "cloth_dark")
        self._badge(0.91, 0.68, 0.07)

    def cap(self) -> None:
        """A service cap: a stiff band, a high flared crown, cord and badge."""
        self._hoop(
            [(0.38, 0.775, 0.86, 1.01), (0.52, 0.785, 0.87, 1.02), (0.66, 0.79, 0.875, 1.02)], "cloth_dark", "cap_band"
        )

        def sag(a, t):
            return 0.025 * (ridges(np.cos(a) * 2, np.sin(a) * 2, t * 3, 94) - 0.6)

        self._hoop(
            [
                (0.64, 0.78, 0.865, 1.0),
                (0.8, 0.85, 0.94, 1.07),
                (0.93, 0.92, 1.02, 1.13),
                (1.07, 0.89, 0.97, 1.1),
                (1.13, 0.55, 0.58, 0.72),
            ],
            "cloth",
            "crown",
            sag,
        )
        self._peak(0.45, 0.36, 0.16)
        u = self.face.unit
        cord = [
            (
                self.face.place((x, 0.86 * math.sqrt(max(1 - (x / 0.8) ** 2, 0)) - 0.02, 0.47 - 0.05 * x * x)),
                0.022 * u,
                0.022 * u,
            )
            for x in np.linspace(-0.68, 0.68, 11)
        ]
        self.face.bind(sculpt.limb(self.k, cord, "gold", "cord", (5, 12), (11, 90)))
        self._badge(0.93, 0.76, 0.09)

    def visor(self) -> None:
        """A green eyeshade on its band."""
        self.band(0.4, 0.56, "strap", 0.035, -0.1)
        self._peak(0.46, 0.44, 0.12, "shade")

    def goggles(self) -> None:
        self.band(0.5, 0.64, "strap", 0.045, -0.12)
        k, u = self.k, self.face.unit
        for s in (-1.0, 1.0):
            base = self.face.place((s * 0.215, 0.62, 0.72))
            tip = self.face.place((s * 0.225, 0.87, 0.82))
            way = (tip - base) / np.linalg.norm(tip - base)
            self.face.bind(k.cyl(base, tip, 0.185 * u, 0.17 * u, "gunmetal", 14, 0.0012, "cup"))
            self.face.bind(k.cyl(tip - way * 0.0015, tip + way * 0.0012, 0.178 * u, None, "brass", 14, 0.0008, "ring"))
            self.face.bind(k.cyl(tip, tip + way * 0.0018, 0.138 * u, 0.12 * u, "glare", 14, 0.0006, "lens"))
        a, b = self.face.place((-0.08, 0.82, 0.8)), self.face.place((0.08, 0.82, 0.8))
        self.face.bind(k.cyl(a, b, 0.035 * u, None, "brass", 6, 0.0, "bridge"))

    def headset(self) -> None:
        k, u, f = self.k, self.face.unit, self.face
        arc = []
        for a in np.linspace(math.radians(4), math.radians(176), 11):
            arc.append((f.place((0.86 * math.cos(a), -0.08, 0.02 + 1.1 * math.sin(a))), 0.07 * u, 0.035 * u))
        f.bind(sculpt.limb(k, arc, "gunmetal", "headset", (6, 20), (15, 90)))
        for s in (-1.0, 1.0):
            inner, outer = f.place((s * 0.7, -0.08, -0.08)), f.place((s * 0.9, -0.08, -0.08))
            f.bind(k.cyl(inner, outer, 0.23 * u, 0.2 * u, "rubber", 12, 0.002, "cushion"))
            f.bind(
                k.cyl(outer, f.place((s * 0.97, -0.08, -0.08)), 0.15 * u, 0.13 * u, "cloth_light", 12, 0.0012, "cup")
            )
        s = -self.side if self.lk.style == "ponytail" else -1.0
        boom = [
            ((s * 0.88, 0.05, -0.2), 0.022),
            ((s * 0.78, 0.45, -0.46), 0.022),
            ((s * 0.46, 0.84, -0.62), 0.022),
            ((s * 0.26, 0.95, -0.64), 0.022),
        ]
        f.bind(sculpt.limb(k, [(f.place(at), r * u, r * u) for at, r in boom], "gunmetal", "boom", (5, 12), (9, 60)))
        f.bind(k.ellipsoid(f.place((s * 0.22, 0.96, -0.64)), (0.075 * u, 0.055 * u, 0.05 * u), "rubber", 5, 8, "mic"))

    # ---------------------------------------------------------------- worn on the face

    def _frame(self, points, r: float, role: str, label: str, closed: bool = False, rows=(18, 110)) -> None:
        u = self.face.unit
        if closed:
            points = list(points) + [points[0], points[1]]
        path = [(self.face.place(p), r * u, r * u) for p in points]
        self.face.bind(sculpt.limb(self.k, path, role, label, (5, 14), rows, boost=1.5))

    def glasses(self) -> None:
        round_ones = self.lk.woman
        cx, y = EYE_X + 0.02, 0.81
        for s in (-1.0, 1.0):
            ring = []
            for a in np.linspace(0, math.tau, 16, endpoint=False):
                c, q = math.cos(a), math.sin(a)
                power = 2.0 if round_ones else 4.5
                swell = (abs(c) ** power + abs(q) ** power) ** (-1 / power)
                x = c * swell * (0.2 if round_ones else 0.205)
                ring.append(
                    (
                        s * (cx + x),
                        y - 0.55 * max(x, 0.0) ** 2 * 4,
                        EYE_Z - 0.015 + q * swell * (0.185 if round_ones else 0.135),
                    )
                )
            self._frame(ring, 0.017, "wire", "rim", True, (22, 130))
            self._frame(
                [
                    (s * (cx + 0.2), y - 0.1, 0.05),
                    (s * 0.63, 0.42, 0.05),
                    (s * 0.71, 0.0, 0.04),
                    (s * 0.72, -0.12, -0.02),
                ],
                0.016,
                "wire",
                "temple",
                rows=(5, 40),
            )
        self._frame([(-0.095, y, 0.03), (0.0, y + 0.03, 0.06), (0.095, y, 0.03)], 0.016, "wire", "bridge", rows=(4, 30))

    def monocle(self) -> None:
        cx, y = EYE_X + 0.01, 0.805
        ring = [
            (cx + 0.19 * math.cos(a), y - 0.03 * math.cos(a), EYE_Z - 0.01 + 0.18 * math.sin(a))
            for a in np.linspace(0, math.tau, 16, endpoint=False)
        ]
        self._frame(ring, 0.026, "gold", "rim", True, (22, 130))
        chain = [(cx + 0.15, y - 0.05, -0.15), (cx + 0.28, 0.62, -0.5), (cx + 0.26, 0.5, -0.95), (cx + 0.1, 0.62, -1.3)]
        self._frame(chain, 0.012, "gold", "chain", rows=(9, 80))

    def eyepatch(self) -> None:
        f = self.face
        x, z = f.skin[..., 0], f.skin[..., 2]
        front = smooth(f.skin[..., 1], 0.2, 0.4)
        patch = smooth(np.hypot((x + EYE_X) / 0.215, (z - EYE_Z + 0.01) / 0.19), 1.03, 0.94) * front
        # One strap up over the brow, one down past the ear.
        run = z - (0.12 + 0.62 * (x + EYE_X))
        strap = smooth(np.abs(run), 0.036, 0.024)
        thick = np.maximum(patch * 0.05, strap * 0.028)
        tint = None
        if self.k.hi:
            grain = 0.8 + 0.4 * noise(x * 40, z * 40, 0.0, 95)
            edge = 1.0 + 1.2 * bell(patch - 0.5, 0.25) * front
            tint = np.repeat((grain * edge)[..., None], 3, -1)
        f.shell("patch", "eyepatch", np.where(thick > 0.006, thick, -0.04), tint, over=self.depth)

    # ---------------------------------------------------------------- everything, in order

    def build(self) -> None:
        lk = self.lk
        if lk.style == "hood" or lk.wears("hood"):
            self.hood()
        else:
            getattr(self, lk.style)()
        for worn in ("goggles", "headset", "headband", "bandana", "fieldcap", "cap", "visor", "glasses", "eyepatch"):
            if lk.wears(worn):
                getattr(self, worn)()
        if lk.prop == "monocle":
            self.monocle()


def strands(clumps, locks, fine):
    """Dark between the clumps, light along their crests."""
    value = 0.42 + 0.5 * clumps**2 + 0.28 * locks**2 + 0.16 * fine
    return np.repeat(np.asarray(value)[..., None], 3, -1)
