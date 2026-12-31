"""A general's head, sculpted: skull, eyes, features, and the hair of the face.

Written in head units about the head's centre: +1 is the crown, -1 the chin, +X the
figure's right and +Y straight ahead. The skull is one solid blended out of simple
ones and cast onto a sphere of rays, so the game's plain copy and the bake's fine one
are the same face.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
from mathutils import Vector

from . import sculpt
from .kit import Kit
from .sculpt import bell, carve, egg, join, noise, ridges, rod, smooth

# Where the rays start: low in the skull, so they meet the jaw square on.
CORE = np.array((0.0, 0.06, -0.08))
EYE_X = 0.272
EYE_Z = 0.0
BALL_R = 0.17
LID = 0.021
MOUTH_Z = -0.585


@dataclass(frozen=True)
class Mood:
    """How a face is held. Heights are in head units, against a face at rest."""

    brow_in: float = 0.0
    brow_out: float = 0.0
    open: float = 1.0  # how wide the eyes are
    smile: float = 0.0  # the corners of the mouth, up or down
    part: float = 0.0  # how far the lips part over the teeth
    lopsided: float = 0.0  # one corner and one brow higher than the other


MOODS = {
    "smile": Mood(0.01, 0.015, 0.95, 0.055),
    "kind": Mood(0.035, -0.02, 0.86, 0.04),
    "calm": Mood(0.0, 0.0, 0.95, 0.008),
    "stern": Mood(-0.045, 0.015, 0.84, -0.022),
    "scowl": Mood(-0.075, 0.035, 0.78, -0.05),
    "grin": Mood(-0.03, 0.03, 0.88, 0.075, 0.05),
    "beam": Mood(0.03, 0.03, 0.98, 0.085, 0.06),
    "smirk": Mood(-0.01, 0.01, 0.84, 0.02, 0.0, 0.05),
}


@dataclass(frozen=True)
class Bones:
    """The build of a skull, in head units."""

    jaw: float  # half width at the jaw's corners
    chin: float  # half width of the chin
    cheek: float  # how far the cheekbones stand out
    full: float  # flesh on the cheeks


JAWS = {
    "round": Bones(0.42, 0.14, 0.0, 0.05),
    "heart": Bones(0.385, 0.12, 0.03, 0.03),
    "soft": Bones(0.45, 0.16, 0.0, 0.07),
    "lean": Bones(0.41, 0.135, 0.04, -0.03),
    "square": Bones(0.51, 0.21, 0.02, 0.0),
}


class Face:
    """One general's head: its solid, and what is laid on it."""

    def __init__(self, k: Kit, look, centre: tuple[float, float, float], unit: float) -> None:
        self.k = k
        self.lk = look
        self.centre = np.asarray(centre, float)
        self.unit = unit
        self.mood = MOODS[look.mood]
        if look.woman and look.mood == "scowl":
            self.mood = replace(self.mood, smile=-0.028)
        self.bones = JAWS[look.jaw]
        self.old = look.age == "old"
        self.young = look.age == "young"
        self.woman = look.woman
        # A woman's eyes are drawn a little larger, an old man's a little smaller.
        self.eye_w = 0.162 if look.woman else 0.147
        tall = (0.094 if self.young else 0.088) if look.woman else 0.072
        self.eye_up = tall * self.mood.open * (0.88 if self.old else 1.0)
        self.eye_low = 0.048 if look.woman else 0.043
        self.mouth_w = (0.168 if look.woman else 0.215) + self.mood.part * 0.9 + max(self.mood.smile, 0.0) * 0.35
        self.nostril = -0.352 if look.woman else -0.39
        self.lon, self.lat = self._rays()
        self.away = np.stack(
            [
                np.cos(self.lat) * np.cos(self.lon),
                np.cos(self.lat) * np.sin(self.lon),
                np.sin(self.lat),
            ],
            -1,
        )
        self.reach = sculpt.cast(self.solid, CORE, self.away)
        self.skin = self._features(CORE + self.away * self.reach[..., None])

    # ---------------------------------------------------------------- space

    def _rays(self):
        """Longitudes and latitudes to cast along: close together over the face."""
        columns, rows = (300, 260) if self.k.hi else (44, 36)
        s = 2.0 * np.arange(columns) / columns - 1.0
        lon = math.pi / 2 + math.pi * (0.55 * s + 0.45 * s**3)
        t = np.linspace(-1.0, 1.0, rows)
        lat = np.radians(3.0 + 86.5 * (0.72 * t + 0.28 * t**3))
        return np.meshgrid(lon, lat)

    def place(self, points):
        """Head units to the model's cells."""
        return self.centre + np.asarray(points, float) * self.unit

    def bind(self, part):
        return self.k.bind(part, lambda _co: {"head": 1.0})

    def uv(self):
        """The head unrolled with the face flat in the middle of the strip."""
        s = np.concatenate([self.lon[0] - math.pi / 2, [math.pi]])
        lat = self.lat[:, 0]
        u, v = np.meshgrid(s * 0.74, lat * 0.86)
        return u * self.unit, v * self.unit

    # ---------------------------------------------------------------- the solid

    def solid(self, p):
        """How far `p` is outside the flesh."""
        b = self.bones
        # A woman's jaw is finer and turns higher; youth is fuller in the cheek.
        fine = 0.86 if self.woman else 1.0
        turn = -0.43 if self.woman else -0.5
        low = -0.79 if self.woman else -0.85
        full = b.full + (0.03 if self.young else 0.0)
        side = np.abs(p[..., 0])
        q = np.stack([side, p[..., 1], p[..., 2]], -1)
        d = egg(q, (0, -0.1, 0.27), (0.69, 0.87, 0.735))
        d = join(d, egg(q, (0, 0.24, -0.18), ((0.53 if self.woman else 0.555) + full * 0.6, 0.47, 0.7)), 0.16)
        # The jaw: its corners, the bone between them, and the chin.
        jaw, chin = b.jaw * fine, b.chin * fine * fine
        corner = (jaw, 0.02, turn)
        d = join(d, rod(q, corner, (chin, 0.5, low + 0.01), 0.13, 0.12), 0.2)
        d = join(d, rod(q, (0, 0.53, low), (chin, 0.5, low), 0.128 * fine, 0.115), 0.1)
        d = join(d, rod(q, (jaw + 0.04, -0.02, 0.0), corner, 0.12, 0.12), 0.2)
        # Cheekbones, and the hollow under them on a lean face.
        d = join(d, egg(q, (0.375 + b.cheek, 0.4 + full * 0.3, -0.18), (0.2, 0.19, 0.14)), 0.2)
        if self.old or (b.full < 0.0 and not self.woman and not self.young):
            d = carve(d, egg(q, (0.52, 0.42, -0.45), (0.13, 0.16, 0.17)), 0.16)
        # The brow, then the socket under it.
        heavy = 0.05 if self.woman else 0.085
        d = join(d, rod(q, (0.09, 0.69, 0.185), (0.44, 0.5, 0.2), heavy, heavy * 0.9), 0.12)
        d = carve(d, egg(q, (EYE_X, 0.79, -0.005), (0.19, 0.165, 0.125)), 0.12)
        d = carve(d, egg(q, (EYE_X - self.eye_w, 0.76, -0.01), (0.05, 0.12, 0.055)), 0.06)
        d = join(d, self._nose(q), 0.055)
        # The muzzle the lips lie on.
        d = join(d, egg(q, (0, 0.5, -0.57), (0.27, 0.225, 0.22)), 0.13)
        return self._eyelids(q, d)

    def _nose(self, q):
        long = 0.9 if self.woman else 1.12
        tip = np.array((0.0, 0.835, -0.285) if self.woman else (0.0, 0.875, -0.315))
        thin = 0.038 if self.woman else 0.055
        d = rod(q, (0, 0.665, 0.09), tip + (0, -0.03, 0.05), thin, thin * 1.15)
        d = join(d, egg(q, tip, np.array((0.078, 0.075, 0.068)) * long), 0.05)
        return join(
            d,
            egg(q, (0.085 * long, 0.755 - 0.02 * self.woman, tip[2] - 0.03), np.array((0.05, 0.075, 0.048)) * long),
            0.04,
        )

    def ball(self) -> np.ndarray:
        return np.array((EYE_X, 0.485 if self.woman else 0.478, EYE_Z))

    def aperture(self, x, z):
        """How far a point is outside the opening between the lids, by where it is seen."""
        s = np.clip((x - EYE_X) / self.eye_w, -1.0, 1.0)
        # The outer corner sits higher than the inner; the upper lid peaks toward the nose.
        slant = 0.02 * s if self.woman else 0.01 * s
        arc = np.maximum(1.0 - np.abs(s) ** 2.2, 0.0)
        upper = EYE_Z + slant + self.eye_up * arc**0.62 * (1.0 - 0.12 * s)
        lower = EYE_Z + slant - self.eye_low * arc**0.75 * (1.0 + 0.16 * s)
        return np.maximum(np.maximum(z - upper, lower - z), np.abs(x - EYE_X) - self.eye_w), upper, lower

    def _eyelids(self, q, d):
        ball = self.ball()
        lids = np.linalg.norm(q - ball, axis=-1) - (BALL_R + LID)
        d = join(d, lids, 0.045)
        if not self.k.hi:
            return d
        gap, _, _ = self.aperture(q[..., 0], q[..., 2])
        return np.maximum(d, -np.maximum(gap, 0.4 - q[..., 1]))

    # ---------------------------------------------------------------- what is on the skin

    def lips_at(self, x):
        """The line the lips meet on, and how far each lip stands from it."""
        s = np.clip(np.abs(x) / self.mouth_w, 0.0, 1.0)
        m = self.mood
        line = MOUTH_Z + 0.035 * self.woman + m.smile * s**1.7 + m.lopsided * np.clip(x / self.mouth_w, 0.0, 1.0) ** 1.5
        line = line + 0.012 * bell(x, 0.05) - 0.01
        taper = np.maximum(1.0 - s**2, 0.0)
        bow = 1.0 + 0.16 * bell(np.abs(x) - 0.055, 0.035) - 0.12 * bell(x, 0.03)
        thick = 1.25 if self.woman else (0.8 if self.old else 1.0)
        return line, 0.055 * thick * taper**0.8 * bow, 0.066 * thick * taper**0.6

    def _features(self, p):
        """Lips, lines and folds, pressed into the cast surface."""
        if not self.k.hi:
            return p
        p = p.copy()
        x, z = p[..., 0], p[..., 2]
        ax = np.abs(x)
        front = smooth(p[..., 1], 0.25, 0.45)
        line, up, low = self.lips_at(x)
        gape = self.mood.part * np.maximum(1.0 - (ax / self.mouth_w) ** 2, 0.0) ** 0.5
        above, below = z - line - gape, line - gape - z
        upper = np.clip(above / np.maximum(up, 1e-3), 0.0, 1.4)
        lower = np.clip(below / np.maximum(low, 1e-3), 0.0, 1.5)
        inside = ax < self.mouth_w
        lift = np.where((above > 0) & inside, 0.03 * np.sin(np.clip(upper, 0, 1) * math.pi) ** 0.8, 0.0)
        lift += np.where((below > 0) & inside, 0.042 * np.sin(np.clip(lower, 0, 1) * math.pi) ** 0.8, 0.0)
        # The parting, deep in the middle and pulled into the corners.
        lift -= 0.028 * bell(z - line, 0.011) * smooth(ax, self.mouth_w + 0.03, self.mouth_w - 0.03)
        if self.mood.part > 0.0:
            lift -= 0.11 * smooth(np.maximum(np.abs(z - line) - gape, ax - self.mouth_w), 0.004, -0.012)
        lift -= 0.022 * bell(np.hypot(ax - self.mouth_w - 0.02, z - line), 0.032)
        # Below the lip, and the philtrum above it.
        lift -= 0.022 * bell(z - (line - low - 0.045), 0.035) * bell(x, 0.15)
        lift -= 0.012 * bell(x, 0.022) * smooth(z, MOUTH_Z + 0.04, MOUTH_Z + 0.09) * smooth(z, -0.36, -0.4)
        # The fold from the nose to the corner of the mouth, deeper with a smile and with age.
        fold_x = 0.15 + (self.mouth_w + 0.02 - 0.15) * smooth(z, -0.34, -0.62) + 0.03
        depth = 0.006 + 0.13 * max(self.mood.smile, 0.0) * 0.8
        depth += 0.028 if self.old else (0.0 if self.woman or self.young else 0.009)
        lift -= depth * bell(ax - fold_x, 0.02) * smooth(z, -0.31, -0.36) * smooth(z, -0.7, -0.6)
        # Nostrils, and where their wings meet the cheek.
        lift -= 0.05 * bell(np.hypot((ax - 0.055) / 1.3, z - self.nostril), 0.019)
        lift -= 0.01 * bell(np.hypot(ax - 0.145, z + 0.345), 0.02)
        lift += self._eye_folds(x, z) + self._age(x, z) + self._scar(x, z)[0]
        # Pores and small unevenness, so light breaks on the skin.
        rough = 0.0006 if self.woman or self.young else (0.0016 if self.old else 0.001)
        lift += rough * noise(p[..., 0] * 48, p[..., 1] * 48, p[..., 2] * 48, 3)
        p[..., 1] += lift * front
        return p

    def _eye_folds(self, x, z):
        ax = np.abs(x)
        near = smooth(np.abs(ax - EYE_X), self.eye_w + 0.07, self.eye_w - 0.03)
        _, upper, lower = self.aperture(ax, z)
        crease = 0.04 if self.woman else 0.03
        out = -0.02 * bell(z - upper - crease, 0.011) * near
        out += 0.007 * bell(z - upper - crease * 0.45, 0.012) * near
        bag = 0.018 if self.old else 0.005
        out -= bag * bell(z - lower + 0.052, 0.013) * near
        # A frown gathers the skin between the brows.
        if self.mood.brow_in < -0.03:
            out -= 0.02 * bell(ax - 0.055, 0.013) * bell(z - 0.17, 0.075)
        return out

    def _age(self, x, z):
        if not self.old:
            if self.woman or self.young:
                return 0.0
            return -0.006 * bell(z - 0.42 - 0.02 * np.cos(x * 9), 0.012) * smooth(np.abs(x), 0.4, 0.2)
        ax = np.abs(x)
        out = 0.0
        for i, height in enumerate((0.36, 0.45, 0.54)):
            wave = height + 0.018 * np.cos(x * (8 + i)) - 0.05 * ax
            out = out - 0.014 * bell(z - wave, 0.011) * smooth(ax, 0.44, 0.24)
        for i, turn in enumerate((-0.35, 0.0, 0.35)):
            run = ax - EYE_X - self.eye_w - 0.03
            out = out - 0.012 * bell(z - EYE_Z - 0.01 - run * turn, 0.008) * smooth(run, 0.0, 0.03) * smooth(
                run, 0.15, 0.09
            )
        return out - 0.012 * bell(ax - 0.33, 0.02) * smooth(z, -0.6, -0.68) * smooth(z, -0.9, -0.8)

    def _scar(self, x, z):
        """A cut down through the brow and the cheek: its dent, and how much of a point it covers."""
        if not self.lk.wears("scar"):
            return 0.0, np.zeros_like(x)
        track = self.lk.scar_side * (0.36 - 0.12 * z + 0.012 * np.sin(z * 23))
        run = smooth(z, 0.42, 0.34) * smooth(z, -0.5, -0.38)
        off = x - track
        seam = bell(off, 0.016) * run
        return 0.014 * bell(np.abs(off) - 0.028, 0.012) * run - 0.024 * seam, seam

    # ---------------------------------------------------------------- the paint on it

    def _brow(self, x, z):
        """How much brow hair covers a point."""
        ax = np.abs(x)
        m = self.mood
        t = np.clip((ax - 0.095) / 0.35, 0.0, 1.0)
        lift = m.lopsided * 0.7 * np.sign(x)
        arch = 0.05 if self.woman else 0.028
        middle = (
            0.2 + lift + m.brow_in * (1 - t) + m.brow_out * t + arch * np.sin(math.pi * np.clip(t * 1.05, 0, 1) ** 1.4)
        )
        middle = middle - 0.055 * smooth(t, 0.7, 1.0)
        half = (0.028 if self.woman else 0.043) * (1.2 if self.old else 1.0)
        half = half * (1.0 - 0.72 * smooth(t, 0.45, 1.0)) * smooth(ax, 0.06, 0.13)
        hairs = half * 0.3 * noise(ax * 46 - z * 70, z * 16, 0.0, 5)
        inside = smooth(np.abs(z - middle) + hairs, half + 0.008, half - 0.012)
        return inside * smooth(ax, 0.455, 0.42) * smooth(ax, 0.075, 0.105)

    def _skin_tint(self, tones):
        p = self.skin
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        ax = np.abs(x)
        front = smooth(y, 0.2, 0.4)
        tint = np.ones(p.shape)

        def lay(amount, factor):
            tint[...] = tint * (1.0 + (np.asarray(factor, float) - 1.0) * (amount * front)[..., None])

        # Blood near the surface: nose, cheeks, ears; cool shadow on the jaw and in the sockets.
        warm = tones["warm"]
        lay(0.5 * bell(np.hypot(ax - 0.36, (z + 0.24) * 1.25), 0.17), warm)
        lay(0.45 * bell(np.hypot(x, z + 0.32), 0.1), warm)
        lay(0.42 * bell(np.hypot((ax - EYE_X) / 1.35, z - EYE_Z - 0.005), 0.135), tones["shade"])
        lay(0.3 * smooth(z, 0.45, 0.65), tones["shade"])
        lay(0.2 * noise(x * 5, y * 5, z * 5, 9) ** 2, warm)
        if self.woman:
            lay(0.4 * bell(np.hypot(ax - 0.4, (z + 0.22) * 1.4), 0.13), warm)
        if self.lk.freckles:
            spots = smooth(noise(x * 30, z * 30, 0.0, 12), 0.42, 0.6)
            lay(0.7 * spots * bell(np.hypot(ax - 0.25, (z + 0.2) * 1.5), 0.24), tones["freckle"])
        if self.lk.facial == "stubble":
            self._shadow(lay, x, z, ax, tones, 0.75)
        elif not self.woman and not self.young:
            self._shadow(lay, x, z, ax, tones, 0.24)
        line, up, low = self.lips_at(x)
        gape = self.mood.part * np.maximum(1.0 - (ax / self.mouth_w) ** 2, 0.0) ** 0.5
        lip = np.where(z > line, smooth((z - line - gape) / np.maximum(up, 1e-3), 1.12, 0.92), 0.0)
        lip = np.where(z <= line, smooth((line - gape - z) / np.maximum(low, 1e-3), 1.1, 0.9), lip)
        lip = lip * (ax < self.mouth_w)
        lay(lip, tones["lip"])
        lay(0.8 * bell(z - line, 0.011) * smooth(ax, self.mouth_w + 0.015, self.mouth_w - 0.02), (0.3, 0.2, 0.2))
        if self.mood.part > 0.0:
            hollow = smooth(np.maximum(np.abs(z - line) - gape, ax - self.mouth_w), 0.004, -0.008)
            lay(hollow, (0.12, 0.05, 0.05))
        lay(0.9 * bell(np.hypot((ax - 0.055) / 1.3, z - self.nostril), 0.02), (0.25, 0.18, 0.18))
        gap, upper, lower = self.aperture(ax, z)
        near = smooth(np.abs(ax - EYE_X), self.eye_w + 0.035, self.eye_w - 0.01)
        lash = 0.019 if self.woman else 0.011
        lay(near * smooth(z - upper, lash, lash * 0.45) * smooth(z - upper, -0.012, 0.0), (0.09, 0.07, 0.07))
        lay(0.45 * near * bell(z - lower, 0.009), (0.35, 0.25, 0.25))
        if self.woman:
            flick = ax - EYE_X - self.eye_w
            wing = bell(z - EYE_Z - 0.028 - flick * 0.8, 0.011) * smooth(flick, -0.03, 0.0) * smooth(flick, 0.055, 0.03)
            lay(wing, (0.12, 0.1, 0.1))
            lay(0.35 * near * bell(z - upper - 0.03, 0.026), tones["lid"])
        lay(self._brow(x, z), tones["brow"])
        scar = self._scar(x, z)[1]
        lay(scar, tones["scar"])
        return np.maximum(tint, 0.0)

    def _shadow(self, lay, x, z, ax, tones, strength):
        """Where a shaved beard shows through."""
        edge = -0.5 + 0.42 * smooth(ax, 0.2, 0.52)
        jaw = smooth(z, edge + 0.05, edge - 0.09)
        lip = bell(np.hypot(x / 2.6, z + 0.455), 0.055)
        grain = 0.72 + 0.5 * noise(x * 75, z * 75, 0.0, 21)
        lay(strength * np.clip(np.maximum(jaw, lip) * grain, 0.0, 1.0), tones["stubble"])

    # ---------------------------------------------------------------- building it

    def build(self, tones) -> None:
        k = self.k
        tint = self._skin_tint(tones) if k.hi else None
        head = sculpt.grid(
            k,
            self.place(self.skin),
            "skin",
            "skull",
            tint=tint,
            keep=self.shown() if not k.hi else None,
            boost=2.7,
            uv=self.uv(),
        )
        self.bind(head)
        self._ears(tones)
        if k.hi:
            for side in (-1.0, 1.0):
                self._eyeball(side, tones)
            if self.mood.part > 0.0:
                self._teeth()

    def shown(self):
        """The skull's points no hair covers: set by the hair once it knows."""
        return getattr(self, "_shown", np.ones(self.lon.shape, bool))

    def hide_under(self, thickness) -> None:
        """Leaves the skull out of the game's copy where the hair is this thick over it."""
        self._shown = self.shown() & (thickness < 0.05)

    def _ears(self, tones) -> None:
        k = self.k
        for side in (-1.0, 1.0):
            rows, columns = (60, 60) if k.hi else (7, 9)
            r = np.linspace(0.0, 1.0, rows)[:, None]
            a = np.arange(columns)[None, :] * math.tau / columns
            x, z = r * np.cos(a), r * np.sin(a)
            # A cup: a rolled rim, an inner ridge, the hollow, and a lobe that hangs.
            rim = 0.062 * bell(r - 0.84, 0.17) - 0.03 * smooth(r, 0.9, 1.0) * 2.0
            inner = 0.034 * bell(np.hypot(x + 0.12, z - 0.12) - 0.46, 0.12) * smooth(z, -0.75, -0.3)
            hollow = -0.05 * bell(np.hypot(x - 0.2, z + 0.12), 0.32)
            high = rim * smooth(z, -1.15, -0.5) + inner + hollow + 0.03 * smooth(z, -0.5, -0.8)
            wide = 0.12 * (1.0 + 0.16 * z)
            back = -x * wide
            out = 0.055 + high + 0.05 * -x
            points = np.stack(
                [side * (0.645 + out), -0.09 + back * -1.0, -0.08 + z * (0.18 if self.woman else 0.2)], -1
            )
            tint = None
            if k.hi:
                warm = np.asarray(tones["warm"], float)
                tint = 1.0 + (warm - 1.0) * (0.55 + 0.4 * bell(r - 0.8, 0.2))[..., None]
            ear = sculpt.grid(k, self.place(points), "skin", "ear", caps=(False, True), tint=tint, boost=1.5)
            self.bind(ear)

    def _eyeball(self, side: float, tones) -> None:
        if side < 0.0 and self.lk.wears("eyepatch"):
            return
        ball = self.ball() * (side, 1.0, 1.0)
        n = 90
        a = np.linspace(0.0, math.pi * 0.62, n)[:, None]
        t = np.arange(n)[None, :] * math.tau / n
        # Turned a hair toward the nose, as eyes resting on something are.
        spot = np.stack([np.sin(a) * np.cos(t), np.cos(a) * np.ones_like(t), np.sin(a) * np.sin(t)], -1)
        turn = side * 0.05
        c, s = math.cos(turn), math.sin(turn)
        points = ball + BALL_R * np.stack(
            [spot[..., 0] * c - spot[..., 1] * s, spot[..., 0] * s + spot[..., 1] * c, spot[..., 2]], -1
        )
        r = np.degrees(a) * np.ones_like(t)
        iris = 31.0 if self.woman else 28.5
        white = np.array((0.80, 0.77, 0.72))
        colour = np.ones(points.shape) * white
        veins = 0.12 * smooth(ridges(np.cos(t) * 3, np.sin(t) * 3, r * 0.05, 8), 0.9, 1.0) * smooth(r, 35, 55)
        colour = colour * (1.0 - veins[..., None] * np.array((0.2, 0.9, 0.9)))
        ring = np.asarray(tones["iris"], float)
        spokes = 0.75 + 0.5 * ridges(np.cos(t) * 9, np.sin(t) * 9, 0.0, 4)
        depth = 0.75 + 0.9 * bell(r - iris * 0.58, iris * 0.22) + 0.35 * smooth(np.sin(t), 0.2, -0.9)
        colour = _over(colour, ring * (spokes * depth)[..., None], smooth(r, iris, iris - 2.5))
        colour = _over(colour, ring * 0.12, bell(r - iris + 1.5, 2.4))
        colour = _over(colour, np.array((0.008, 0.007, 0.008)), smooth(r, iris * 0.46, iris * 0.40))
        # The lid's shadow over the top of the eye, and one light in it.
        high = (points[..., 2] - EYE_Z) / self.eye_up
        colour = colour * (1.0 - 0.6 * smooth(high, 0.25, 1.0))[..., None]
        light = np.hypot((points[..., 0] - ball[0] - 0.032) / 0.026, (points[..., 2] - EYE_Z - 0.03) / 0.023)
        colour = _over(colour, np.array((1.0, 1.0, 1.0)), smooth(light, 1.05, 0.7))
        eye = sculpt.grid(self.k, self.place(points), "eye", "eye", caps=(False, False), tint=colour)
        self.bind(eye)

    def _teeth(self) -> None:
        rows, columns = 40, 160
        x = np.linspace(-1.0, 1.0, columns)[None, :] * (self.mouth_w - 0.02)
        v = np.linspace(-1.0, 1.0, rows)[:, None]
        line = self.lips_at(x)[0]
        z = line + v * (self.mood.part + 0.03)
        gaps = np.abs(np.sin(x * math.pi / 0.062)) ** 0.25
        y = 0.664 - 2.0 * x**2 + 0.009 * gaps
        points = np.stack(np.broadcast_arrays(x, y, z), -1)
        between = 1.0 - 0.5 * smooth(gaps, 0.75, 0.4)
        between = between * (1.0 - 0.6 * bell(z - line + 0.012, 0.006))
        tint = np.repeat(between[..., None], 3, -1)
        self.bind(sculpt.grid(self.k, self.place(points), "teeth", "teeth", wrap=False, tint=tint))

    # ---------------------------------------------------------------- hair laid over the skull

    def shell(self, role: str, label: str, thickness, tint=None, over=0.0, boost: float = 1.0, base=None) -> None:
        """A skin over the head `thickness` thick, there only where that is above nothing."""
        reach = self.reach if base is None else base
        points = CORE + self.away * (reach + over + thickness)[..., None]
        keep = np.asarray(thickness) > -0.012
        part = sculpt.grid(
            self.k,
            self.place(points),
            role,
            label,
            tint=tint,
            keep=keep,
            boost=boost,
            uv=self.uv(),
            caps=(False, False),
        )
        self.bind(part)

    def beard(self) -> None:
        lk = self.lk
        if lk.facial not in ("beard", "mustache"):
            return
        p = self.skin
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        ax = np.abs(x)
        line = self.lips_at(x)[0]
        # The mustache: two wings off the philtrum, combed down past the corners.
        wing = np.clip((ax - 0.01) / 0.3, 0.0, 1.0)
        high = -0.43 - 0.05 * wing
        low = np.where(ax < self.mouth_w, line + 0.012, -1.0) if lk.facial == "beard" else line + 0.02 - 0.1 * wing**2
        mustache = smooth(z, high + 0.02, high - 0.03) * smooth(z, low - 0.012, low + 0.012) * smooth(ax, 0.32, 0.25)
        cover = mustache * 0.075 * (1.0 - 0.45 * wing) * smooth(ax, -0.01, 0.03)
        if lk.facial == "beard":
            long = 0.2 if self.old else (0.17 if lk.style == "long" else 0.1)
            top = -0.42 + 0.44 * smooth(ax, 0.3, 0.6)
            mouth = np.maximum(np.abs(z - line + 0.045) - 0.085, ax - self.mouth_w - 0.01)
            # On a bare head it thins out below the ear instead of meeting hair.
            high = smooth(z, -0.08, -0.5) if lk.style == "bald" else 1.0
            field = high * smooth(z, top + 0.03, top - 0.05) * smooth(y, -0.28, -0.1) * smooth(mouth, -0.012, 0.03)
            chin = bell(np.hypot(x / 1.4, z + 0.95), 0.42)
            cover = np.maximum(
                cover, field * (0.032 + 0.03 * smooth(z, -0.2, -0.6) + long * chin * smooth(self.lat, -0.2, -0.75))
            )
        cover = cover * smooth(self.lat, math.radians(-83), math.radians(-70))
        strand = np.arctan2(x, 0.35 - z) * 2.6
        clumps = ridges(strand * 5, z * 1.6, 0.0, 31)
        fine = ridges(strand * 19, z * 3.0, 0.0, 32)
        rough = cover * (0.32 * (clumps - 0.6) + 0.16 * (fine - 0.6)) if self.k.hi else 0.0
        tint = None
        if self.k.hi:
            tint = np.repeat((0.5 + 0.55 * clumps**2 + 0.35 * fine**2)[..., None], 3, -1)
        self.shell("hair", "beard", np.where(cover > 0.004, cover + rough, -0.03), tint, boost=1.6)

    # ---------------------------------------------------------------- finding places on it

    def at(self, x: float, z: float, lift: float = 0.0) -> Vector:
        """The point of the skin seen from the front at (x, z), `lift` head units out."""
        origin = np.array((x, 2.0, z))
        d = 0.0
        for _ in range(80):
            d += float(np.clip(self.solid(origin + np.array((0.0, -d, 0.0))), -0.1, 0.2)) * 0.8
        return Vector(self.place((x, 2.0 - d + lift, z)))


def _over(under, colour, amount):
    return under + (colour - under) * np.clip(np.asarray(amount), 0.0, 1.0)[..., None]
