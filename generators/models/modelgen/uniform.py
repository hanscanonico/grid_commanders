"""A general's uniform and the hands that come out of it, in cells.

Cloth is sculpted (`sculpt.limb` and one coat surface), and what is worn on the coat
lies on that surface: a strap asks it where it is, front, back and round the side.
"""

from __future__ import annotations

import math

import numpy as np
from mathutils import Matrix, Vector

from . import sculpt
from .kit import Kit
from .sculpt import bell, curve, noise, ridges, smooth


def rigid(bone: str):
    return lambda _co: {bone: 1.0}


def meeting(upper: str, lower: str, joint_z: float, blend: float = 0.022):
    """Two bones meeting at a height: a soft elbow or knee."""

    def weigh(co: Vector) -> dict[str, float]:
        t = max(0.0, min(1.0, (joint_z + blend - co.z) / (2 * blend)))
        return {bone: w for bone, w in ((upper, 1.0 - t), (lower, t)) if w > 0.0}

    return weigh


def shaded(relief, depth: float):
    """The paint of a fold: light on its crest, dark in its valley."""
    return np.repeat((1.0 + np.clip(relief / depth, -1.0, 1.0) * 0.3)[..., None], 3, -1)


class Coat:
    """The tunic: one surface from the hips to the collar, and what is laid on it."""

    def __init__(self, k: Kit, b, lk) -> None:
        self.k = k
        self.b = b
        self.lk = lk
        w, d = b.chest_w, b.chest_d
        belly = 0.006 if lk.age == "old" else 0.0
        # Height, half width, how far forward, how far back.
        self.rings = np.array(
            [
                (b.hip - 0.02, b.hip_w, d * 0.9, d * 0.98),
                (b.hip + 0.02, b.hip_w * 0.99, d * 0.9 + belly, d * 0.96),
                (b.waist, b.waist_w, d * 0.82 + belly * 1.4, d * 0.78),
                (b.waist + 0.045, (b.waist_w + w) * 0.5, d * 0.92 + belly * 0.6, d * 0.94),
                (b.shoulder - 0.032, w, d * 1.0, d * 1.02),
                (b.shoulder, w * 0.97, d * 0.84, d * 0.96),
                (b.shoulder + 0.017, w * 0.74, d * 0.62, d * 0.78),
                (b.shoulder + 0.028, b.neck_r * 1.35, b.neck_r * 1.2, b.neck_r * 1.45),
                (b.shoulder + 0.034, b.neck_r * 1.15, b.neck_r * 1.05, b.neck_r * 1.25),
            ]
        )

    def surface(self, angle, z, lift=0.0):
        """Points of the bare coat, by the angle round it (90 degrees is the front) and height."""
        angle, z = np.broadcast_arrays(np.asarray(angle, float), np.asarray(z, float))
        wide, front, rear = (curve(self.rings[:, 0], self.rings[:, i], z) for i in (1, 2, 3))
        c, s = np.cos(angle), np.sin(angle)
        n = 2.35
        swell = (np.abs(c) ** n + np.abs(s) ** n) ** (-1.0 / n)
        x = c * swell * (wide + lift)
        y = s * swell * (np.where(s > 0, front, rear) + lift)
        return np.stack([x, y + self.chest(x, z) * (s > 0), z], -1)

    def chest(self, x, z):
        """What the body under it does to the front of the coat."""
        b = self.b
        if self.lk.woman:
            return 0.0165 * bell(np.hypot((np.abs(x) - 0.027) / 1.25, (z - b.shoulder + 0.044) / 1.1), 0.026)
        return 0.004 * bell(np.hypot((np.abs(x) - 0.035) / 1.5, z - b.shoulder + 0.04), 0.03)

    def over(self, x, z, lift=0.0, back: bool = False):
        """The coat's surface over every (x, z), seen from the front or the back."""
        x, z, lift = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float), np.asarray(lift, float))
        lo, hi = np.zeros(x.shape), np.full(x.shape, math.pi / 2)
        for _ in range(24):
            mid = (lo + hi) / 2
            short = self.surface(mid, z, lift)[..., 0] > np.abs(x)
            lo, hi = np.where(short, mid, lo), np.where(short, hi, mid)
        turn = np.where(x >= 0, hi, math.pi - hi)
        return self.surface(-turn if back else turn, z, lift)

    def at(self, x: float, z: float, lift: float = 0.0, back: bool = False) -> Vector:
        return Vector(self.over(x, z, lift, back))

    def weigh(self, co: Vector) -> dict[str, float]:
        t = max(0.0, min(1.0, (co.z - self.b.hip) / 0.05))
        return {bone: w for bone, w in (("hips", 1.0 - t), ("torso", t)) if w > 0.0}

    # ---------------------------------------------------------------- the coat itself

    def body(self) -> None:
        k, b = self.k, self.b
        n, m = (300, 260) if k.hi else (26, 16)
        angle = sculpt.ring_angles(n)[None, :]
        z = np.linspace(self.rings[0, 0], self.rings[-1, 0], m)[:, None]
        points = self.surface(angle, z)
        tint = None
        if k.hi:
            c, s = np.cos(angle), np.sin(angle)
            # Cloth gathers over the belt, and pulls from the armpits to the buttons.
            gather = bell(z - b.waist - 0.022, 0.026) * 1.0 + bell(z - b.waist + 0.03, 0.03) * 0.6
            slant = z * 62 + 1.6 * np.abs(c) * 4
            folds = (ridges(c * 2.2, slant, s * 2.2, 101) ** 2 - 0.45) * gather
            pull = bell(np.abs(c) - 0.72, 0.2) * bell(z - b.shoulder + 0.035, 0.035)
            folds = folds + (ridges(np.abs(c) * 6 + z * 70, s * 2, 0.0, 102) ** 2 - 0.45) * pull * 0.8
            folds = folds + 0.25 * noise(c * 3, z * 26, s * 3, 103)
            rise = 0.0042 * folds
            seam = (
                -0.0016 * bell(np.abs(points[..., 0]) - b.chest_w * 0.62, 0.0011) * smooth(z, b.waist, b.waist + 0.02)
            )
            seam = seam - 0.0022 * bell(points[..., 0] - self.edge(), 0.0012) * (s > 0) * smooth(
                z, b.waist, b.waist + 0.01
            )
            points = points + np.stack([c * (rise + seam), s * (rise + seam), 0 * rise], -1)
            weave = 0.03 * noise(points[..., 0] * 420, points[..., 1] * 420, z * 420, 104)
            tint = shaded(rise, 0.004) + weave[..., None]
        coat = sculpt.grid(k, points, "cloth", "coat", tint=tint, boost=1.5)
        k.bind(coat, self.weigh)

    def edge(self) -> float:
        """Where the coat's front closes, across the chest."""
        return 0.024 if self.lk.collar == "double" else 0.006

    def skirt(self) -> None:
        """The tails below the belt, which swing with the legs."""
        k, b = self.k, self.b
        n, m = (320, 130) if k.hi else (28, 7)
        angle = sculpt.ring_angles(n)[None, :]
        t = np.linspace(0.0, 1.0, m)[:, None]
        z = b.waist - 0.004 + (b.hem - b.waist) * t
        flare = smooth(t, 0.0, 1.0)
        c, s = np.cos(angle), np.sin(angle)
        # It opens over the thighs in front and hangs longer behind.
        z = z - 0.01 * flare * (s < 0) * np.abs(s)
        wide = b.waist_w * 1.02 + (b.hip_w * 1.12 - b.waist_w) * smooth(t, 0, 0.7) + 0.004 * flare
        deep = b.chest_d * 0.86 + 0.013 * flare
        pleat = np.cos(angle * 7 + 0.7 * np.sin(angle * 2)) * 0.0022 * flare**1.4
        rise = pleat
        tint = None
        if k.hi:
            fine = (ridges(c * 5.5, t * 0.7, s * 5.5, 111) ** 2 - 0.45) * 0.0035 * flare
            drape = (ridges(c * 3 + t, t * 2.2, s * 3, 112) - 0.6) * 0.003
            rise = pleat + fine + drape * (1 - flare)
            tint = shaded(rise, 0.009)
            hem = bell(t - 0.955, 0.006)
            tint = tint * (1.0 - 0.45 * hem[..., None])
        x, y = c * (wide + rise), s * (deep + rise)
        # The split down the front: one edge over the other.
        lap = smooth(np.abs(x), 0.02, 0.0) * (s > 0) * flare
        z = z + 0.016 * lap
        y = y - 0.004 * bell(x - 0.004, 0.003) * (s > 0) * flare
        points = np.stack(np.broadcast_arrays(x, y, z), -1)
        part = sculpt.grid(k, points, "cloth", "skirt", tint=tint, caps=(False, False), boost=0.9)
        k.bind(part, self._skirt_weight)
        lining = np.stack(np.broadcast_arrays(x * 0.955, y * 0.95, z + 0.002), -1)[::-1]
        k.bind(sculpt.grid(k, lining, "cloth_dark", "lining", caps=(True, False), boost=0.35), self._skirt_weight)

    def _skirt_weight(self, co: Vector) -> dict[str, float]:
        drop = max(0.0, min(1.0, (self.b.hip - 0.01 - co.z) / (self.b.hip - self.b.hem)))
        leg = 0.62 * drop
        right = max(0.0, min(1.0, 0.5 + co.x / 0.05))
        return {
            bone: w
            for bone, w in (("hips", 1 - leg), ("leg_r", leg * right), ("leg_l", leg * (1 - right)))
            if w > 0.001
        }

    def belt(self) -> None:
        k, b = self.k, self.b
        n = 90 if k.hi else 22
        angle = sculpt.ring_angles(n)[None, :]
        rows = [(-0.013, 0.001), (-0.012, 0.0045), (0.0, 0.005), (0.012, 0.0045), (0.013, 0.001)]
        points = np.concatenate([self.surface(angle, b.waist + dz, 0.0015 + lift) for dz, lift in rows])
        k.bind(sculpt.grid(k, points, "boot", "belt", caps=(False, False)), rigid("torso"))
        front = self.at(0.0, b.waist, 0.006)
        k.bind(k.box(front, (0.03, 0.006, 0.025), "gold", 0.0018, label="buckle"), rigid("torso"))
        if k.hi:
            k.box(front + Vector((0, 0.0032, 0)), (0.019, 0.002, 0.014), "boot", 0.0008, label="buckle")
            k.box(front + Vector((0, 0.004, 0)), (0.004, 0.003, 0.016), "gold", 0.0005, label="buckle")

    # ---------------------------------------------------------------- laid on it

    def ribbon(
        self,
        points,
        width,
        role: str,
        lift: float = 0.002,
        thick: float = 0.0022,
        back: bool = False,
        label: str = "strap",
    ):
        """A flat band lying on the coat through (x, z) points; `width` may be one per point."""
        k = self.k
        n, m = (12, 60) if k.hi else (6, max(4, len(points) * 2))
        knots = np.linspace(0, 1, len(points))
        t = np.linspace(0, 1, m)
        if len(points) == 2:
            x, z = (np.interp(t, knots, [p[i] for p in points]) for i in (0, 1))
        else:
            x, z = (curve(knots, [p[i] for p in points], t) for i in (0, 1))
        wide = np.interp(t, knots, width) if np.ndim(width) else np.full(m, float(width))
        run = np.stack([np.gradient(x), np.gradient(z)], -1)
        run /= np.maximum(np.linalg.norm(run, axis=1, keepdims=True), 1e-9)
        half = n // 2
        across = np.concatenate([np.linspace(-1, 1, half), np.linspace(1, -1, n - half)])
        high = np.concatenate([np.ones(half), np.zeros(n - half)])
        px = x[:, None] - run[:, 1:] * across * wide[:, None] / 2
        pz = z[:, None] + run[:, :1] * across * wide[:, None] / 2
        rows = self.over(px, pz, lift + thick * (high * (1 - 0.4 * across**2) - 0.6 * (1 - high)), back)
        return k.bind(sculpt.grid(k, rows, role, label), self.weigh)

    def box(self, x: float, z: float, size, role: str, lift: float = 0.004, bevel: float = 0.002, tilt: float = 0.0):
        part = self.k.box(self.at(x, z, lift), size, role, bevel, label="kit")
        turn = math.atan2(-self.at(x + 0.004, z).y + self.at(x - 0.004, z).y, 0.008)
        part.matrix_world = part.matrix_world @ Matrix.Rotation(-turn, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y")
        return self.k.bind(part, self.weigh)

    def button(self, x: float, z: float, r: float = 0.0052, role: str = "gold", lift: float = 0.003) -> None:
        if self.k.hi:
            at = self.at(x, z, lift)
            self.k.cyl(at - Vector((0, 0.002, 0)), at + Vector((0, 0.002, 0)), r, r * 0.8, role, 8, 0.0007, "button")

    def diagonal(self, width: float, role: str) -> None:
        """From the left shoulder to the right hip, front and back."""
        points = [self.on_diagonal(i / 5) for i in range(6)]
        self.ribbon(points, width, role)
        self.ribbon(points, width, role, back=True)

    def on_diagonal(self, t: float) -> tuple[float, float]:
        b = self.b
        z0, z1 = b.shoulder + 0.018, b.waist - 0.002
        return (-b.chest_w * 0.62 + (b.chest_w * 0.62 + b.waist_w * 0.86) * t, z0 + (z1 - z0) * t)

    def pocket(self, x: float, z: float, w: float = 0.034, h: float = 0.032) -> None:
        """A patch pocket and its buttoned flap, for the bake alone."""
        if not self.k.hi:
            return
        self.ribbon([(x, z), (x, z - h)], w, "cloth", 0.0004, 0.0016, label="pocket")
        self.ribbon([(x, z - h * 0.45), (x, z - h)], 0.007, "cloth", 0.0014, 0.0014, label="pleat")
        self.ribbon(
            [(x, z + 0.003), (x, z - 0.006), (x, z - 0.0125)],
            (w * 1.06, w * 1.06, w * 0.5),
            "cloth",
            0.0018,
            0.0022,
            label="flap",
        )
        self.button(x, z - 0.0075, 0.0036, "gold", 0.005)


# ---------------------------------------------------------------------- collars


def _hoop(c: Coat, rings, role: str, label: str, notch: float = 0.0) -> None:
    """Cloth standing round the neck: (height, half width, forward, back), its front dipped by `notch`."""
    k = c.k
    n, m = (140, 40) if k.hi else (18, 5)
    a = sculpt.ring_angles(n)[None, :]
    knots, t = np.linspace(0, 1, len(rings)), np.linspace(0, 1, m)
    z, wide, front, rear = (curve(knots, [r[i] for r in rings], t)[:, None] for i in range(4))
    s = np.sin(a)
    y = np.where(s > 0, s * front, s * rear)
    dip = notch * smooth(s, 0.35, 1.0)
    points = np.stack(np.broadcast_arrays(np.cos(a) * wide, y, z - dip), -1)
    k.bind(sculpt.grid(k, points, role, label, caps=(False, False)), rigid("torso"))


def collar(c: Coat) -> None:
    b, r = c.b, c.b.neck_r
    base = b.shoulder + 0.022
    if c.lk.collar == "mandarin":
        # A standing collar, edged, hooked shut at the throat.
        rings = [
            (base - 0.004, r * 1.5, r * 1.36, r * 1.6),
            (base + 0.012, r * 1.3, r * 1.3, r * 1.4),
            (base + 0.026, r * 1.22, r * 1.26, r * 1.36),
        ]
        inner = [
            (base + 0.026, r * 1.22, r * 1.26, r * 1.36),
            (base + 0.0275, r * 1.15, r * 1.2, r * 1.3),
            (base + 0.016, r * 1.08, r * 1.1, r * 1.2),
        ]
        _hoop(c, rings, "cloth_dark", "collar", 0.004)
        _hoop(c, inner, "cloth_dark", "collar", 0.004)
        rim = [
            (base + 0.0235, r * 1.25, r * 1.29, r * 1.39),
            (base + 0.0265, r * 1.25, r * 1.29, r * 1.39),
            (base + 0.028, r * 1.19, r * 1.23, r * 1.33),
        ]
        if c.k.hi:
            _hoop(c, rim, "gold", "piping", 0.004)
            for side in (-1.0, 1.0):
                tab = c.k.box(
                    (side * r * 0.6, r * 1.27, base + 0.008), (0.0085, 0.0016, 0.012), "gold", 0.0005, label="tab"
                )
                tab.matrix_world = tab.matrix_world @ Matrix.Rotation(side * -0.5, 4, "Z")
        for i in range(5):
            c.button(0.0, b.waist + 0.024 + i * 0.0215)
        return
    # An open collar: shirt and tie in the V, the collar turned down, a lapel either side.
    double = c.lk.collar == "double"
    low = b.waist + (0.062 if double else 0.045)
    top = b.shoulder + 0.024
    c.ribbon(
        [(0, top), (0, (top + low) / 2 + 0.01), (0, low)], (0.05, 0.036, 0.004), "shirt", 0.0008, 0.0014, label="shirt"
    )
    _hoop(
        c,
        [
            (base + 0.002, r * 1.28, r * 1.25, r * 1.3),
            (base + 0.017, r * 1.12, r * 1.16, r * 1.2),
            (base + 0.018, r * 1.05, r * 1.08, r * 1.12),
        ],
        "shirt",
        "shirt_collar",
        0.007,
    )
    knot = c.at(0, top - 0.007, 0.004)
    c.k.bind(c.k.box(knot, (0.0115, 0.007, 0.0115), "tie", 0.002, 0.7, label="tie"), rigid("torso"))
    c.ribbon(
        [(0, top - 0.011), (0, (top + low) / 2), (0, low)], (0.0075, 0.0135, 0.012), "tie", 0.0024, 0.0024, label="tie"
    )
    _hoop(
        c,
        [
            (base + 0.0195, r * 1.2, r * 1.2, r * 1.28),
            (base + 0.019, r * 1.38, r * 1.34, r * 1.44),
            (base + 0.003, r * 1.85, r * 1.55, r * 1.95),
        ],
        "cloth_dark",
        "collar",
        0.013,
    )
    for side in (-1.0, 1.0):
        lapel = [
            (side * 0.0275, top - 0.002),
            (side * 0.0275, top - 0.024),
            (side * 0.0145, (top + low) / 2 - 0.002),
            (side * 0.0015, low - 0.004),
        ]
        c.ribbon(
            lapel, (0.014, 0.0265 if double else 0.0225, 0.0165, 0.004), "cloth_dark", 0.0034, 0.0026, label="lapel"
        )
        if c.k.hi:
            c.button(side * 0.03, top - 0.02, 0.0042, "gold", 0.0075)
    if double:
        for row in range(3):
            for x in (-0.023, 0.027):
                c.button(x, b.waist + 0.022 + row * 0.022, 0.0058)
    else:
        for row in range(2):
            c.button(0.0, b.waist + 0.02 + row * 0.02)


# ---------------------------------------------------------------------- shoulders


def boards(c: Coat, role: str = "cloth_dark", size: float = 1.0, stripes: int = 2, fringe: bool = False) -> None:
    """A board along each shoulder, with its rank on it."""
    k, b = c.k, c.b
    for side in (-1.0, 1.0):
        inner = Vector((side * b.neck_r * 1.75, -0.003, b.shoulder + 0.0262))
        outer = Vector((side * (b.shoulder_x + 0.004 + 0.007 * size), -0.001, b.shoulder + 0.0165))
        run = outer - inner
        middle = (inner + outer) / 2 + Vector((0, 0, 0.002))
        tilt = math.atan2(run.z, run.x if side > 0 else -run.x) * side

        def board(shift: float, length: float, width: float, height: float, lift: float, paint: str, bevel: float):
            part = k.box((0, 0, 0), (length, width, height), paint, bevel, label="board")
            part.matrix_world = Matrix.Translation(middle + run * shift + Vector((0, 0, lift))) @ Matrix.Rotation(
                -tilt, 4, "Y"
            )
            k.bind(part, rigid("torso"))

        board(0.0, run.length, 0.027 * size, 0.0045, 0.0, role, 0.0014)
        if k.hi:
            for edge in (-1.0, 1.0):
                part = k.box((0, 0, 0), (run.length, 0.0018, 0.0056), "gold", 0.0006, label="cord")
                shift = Vector((0, edge * 0.013 * size, 0.0008))
                part.matrix_world = Matrix.Translation(middle + shift) @ Matrix.Rotation(-tilt, 4, "Y")
            for i in range(stripes):
                board(0.34 - i * 0.14, 0.0036, 0.024 * size, 0.0062, 0.0006, "gold", 0.0006)
            pin = middle - run * 0.3 + Vector((0, 0, 0.004))
            k.cyl(pin, pin + Vector((0, 0, 0.002)), 0.0044, 0.0034, "gold", 6, 0.0006, "star")
        if fringe:
            _fringe(c, side, outer, size)


def _fringe(c: Coat, side: float, outer: Vector, size: float) -> None:
    """Bullion hanging off a dress epaulette."""
    k = c.k
    count = 26 if k.hi else 7
    for i in range(count):
        a = math.pi * (i / (count - 1) - 0.5)
        r = 0.02 * size
        at = outer + Vector((side * r * math.cos(a) * 0.75, r * math.sin(a), 0.0))
        thick = 0.0019 if k.hi else 0.0046
        rope = k.cyl(at, at + Vector((side * 0.004, 0, -0.024)), thick, thick * 0.9, "gold", 5, 0.0, "fringe")
        k.bind(rope, rigid("torso"))


def _ribbons(c: Coat, rows: int = 2) -> None:
    """A bar of campaign ribbons over the left breast."""
    if not c.k.hi:
        return
    paints = ("ribbon", "gold", "ribbon_blue", "shirt", "ribbon", "ribbon_blue")
    for row in range(rows):
        for i in range(3):
            x = -c.b.chest_w * 0.5 + (i - 1) * 0.0105
            c.box(
                x,
                c.b.shoulder - 0.022 - row * 0.0068,
                (0.0098, 0.0024, 0.006),
                paints[(row * 2 + i) % 6],
                0.0022,
                0.0004,
            )


# ---------------------------------------------------------------------- the chest, by name


def _plain(c: Coat) -> None:
    boards(c)
    _pockets(c)


def _pockets(c: Coat, height: float = 0.03) -> None:
    for side in (-1.0, 1.0):
        c.pocket(side * c.b.chest_w * 0.52, c.b.shoulder - height)


def _sash(c: Coat) -> None:
    boards(c, "gold", 1.05)
    c.diagonal(0.03, "cloth_light")
    if c.k.hi:
        for off in (-0.0115, 0.0115):
            points = [(x + off * 0.75, z + off * 0.6) for x, z in (c.on_diagonal(i / 5) for i in range(6))]
            c.ribbon(points, 0.0028, "gold", 0.0036, 0.0016)
    x, z = c.on_diagonal(0.96)
    rosette = c.k.ellipsoid(c.at(x, z, 0.006), (0.017, 0.008, 0.017), "gold", 5, 10, "rosette")
    c.k.bind(rosette, c.weigh)
    _ribbons(c)


def _placket(c: Coat) -> None:
    b = c.b
    boards(c)
    z0, z1 = b.waist + 0.014, b.shoulder - 0.01
    if c.lk.collar == "mandarin":
        c.ribbon([(0, z0), (0, z1)], 0.03, "cloth_light", 0.0008, 0.002)
        for i in range(5):
            c.button(0, z0 + 0.012 + i * (z1 - z0 - 0.02) / 4, 0.0066, "gold", 0.005)
    _ribbons(c)
    _pockets(c, 0.045)


def _loops(c: Coat) -> None:
    b = c.b
    boards(c, stripes=1)
    z = b.shoulder - 0.034
    w = b.chest_w * 0.86
    c.ribbon([(-w + 2 * w * i / 6, z) for i in range(7)], 0.017, "strap", 0.002, 0.0026)
    for i in range(7):
        x = -w * 0.78 + w * 1.56 * i / 6
        c.box(x, z + 0.002, (0.0085, 0.0085, 0.026), "brass", 0.0055, 0.0022)


def _crossbelt(c: Coat) -> None:
    boards(c, stripes=1)
    _pockets(c)
    c.diagonal(0.019, "strap")
    x, z = c.on_diagonal(0.42)
    c.box(x, z, (0.021, 0.005, 0.019), "brass", 0.005, 0.0016, -0.62)


def _bandolier(c: Coat) -> None:
    boards(c, stripes=1)
    c.diagonal(0.027, "strap")
    for i in range(8):
        x, z = c.on_diagonal(0.12 + i * 0.105)
        c.box(x, z, (0.0085, 0.008, 0.024), "brass", 0.0055, 0.0022, -0.62)


def _boards(c: Coat) -> None:
    boards(c, "cloth_dark", 1.35, 3)
    _pockets(c, 0.045)
    _ribbons(c, 3)
    for i, role in enumerate(("gold", "steel")):
        x = -c.b.chest_w * 0.5 + (i - 0.5) * 0.02
        c.box(x, c.b.shoulder - 0.047, (0.007, 0.003, 0.012), ("ribbon", "ribbon_blue")[i], 0.0025, 0.0006)
        at = c.at(x, c.b.shoulder - 0.0585, 0.004)
        c.k.bind(c.k.cyl(at, at + Vector((0, 0.0028, 0)), 0.0074, None, role, 8, 0.0008, "medal"), c.weigh)


def _epaulette(c: Coat) -> None:
    boards(c, "gold", 1.4, 2, fringe=True)
    _ribbons(c, 3)
    _pockets(c, 0.05)


def _lanyard(c: Coat) -> None:
    b = c.b
    boards(c, stripes=1)
    _pockets(c)
    # A braided cord from the right shoulder, looped to the second button.
    for sag, r in ((0.0, 0.0024), (0.013, 0.0024)):
        path = []
        for i in range(9):
            t = i / 8
            x = b.chest_w * 0.8 * (1 - t) + 0.004 * t
            z = b.shoulder + 0.012 - 0.03 * t - (0.022 + sag) * math.sin(t * math.pi)
            path.append((c.at(x, z, 0.0045), r, r))

        def braid(angle, t, _points):
            return 0.0006 * np.sin(angle * 2 + t * 150)

        cord = sculpt.limb(c.k, path, "gold", "lanyard", (5, 14), (12, 160), braid if c.k.hi else None)
        c.k.bind(cord, c.weigh)
    c.box(-b.chest_w * 0.5, b.shoulder - 0.05, (0.024, 0.003, 0.031), "shirt", 0.004, 0.001)
    if c.k.hi:
        c.box(-b.chest_w * 0.5, b.shoulder - 0.046, (0.012, 0.002, 0.012), "cloth_dark", 0.0062, 0.0)


def _pouch(c: Coat) -> None:
    b = c.b
    boards(c, stripes=1)
    _pockets(c)
    c.ribbon(
        [(-b.chest_w * 0.55, b.shoulder + 0.012), (-b.chest_w * 0.5, b.shoulder - 0.05), (-b.waist_w * 0.6, b.waist)],
        0.015,
        "strap",
    )
    x, z = b.waist_w * 0.6, b.waist - 0.012
    for dz, size in ((-0.014, (0.04, 0.019, 0.04)), (0.0, (0.043, 0.022, 0.019))):
        c.box(x, z + dz, size, "strap", 0.009, 0.003)
    c.button(x, z - 0.004, 0.0052, "brass", 0.021)


def _scarf(c: Coat) -> None:
    k, b = c.k, c.b
    r = b.neck_r
    boards(c, stripes=1)
    n, m = (200, 80) if k.hi else (20, 8)
    a = sculpt.ring_angles(n)[None, :]
    t = np.linspace(0, 1, m)[:, None]
    e = (t - 0.5) * math.pi * 1.1
    swell = 0.0
    tint = None
    if k.hi:
        fold = ridges(np.cos(a) * 1.6 + t * 4.5, np.sin(a) * 1.6 - t * 1.5, 0.0, 121) ** 2 - 0.45
        swell = 0.006 * fold
        tint = shaded(swell, 0.006)
    out = 0.019 * np.cos(e) + swell
    z = b.shoulder + 0.026 + 0.021 * np.sin(e) - 0.01 * np.sin(a) * smooth(np.sin(a), 0, 1)
    points = np.stack(np.broadcast_arrays(np.cos(a) * (r * 1.2 + out), np.sin(a) * (r * 1.25 + out), z), -1)
    k.bind(sculpt.grid(k, points, "cloth_light", "scarf", tint=tint), rigid("torso"))
    x = -0.026
    for dx, low, wide in ((0.0, b.waist + 0.02, 0.03), (0.016, b.waist + 0.05, 0.026)):
        c.ribbon(
            [
                (x + dx, b.shoulder + 0.012),
                (x + dx - 0.004, b.shoulder - 0.03),
                (x + dx + 0.002, low + 0.02),
                (x + dx, low),
            ],
            (wide * 0.6, wide, wide * 1.05, wide),
            "cloth_light",
            0.004 + dx * 0.1,
            0.004,
            label="scarf",
        )
        if k.hi:
            for i in range(7):
                px = x + dx + (i - 3) * wide / 7.2
                c.ribbon([(px, low + 0.001), (px, low - 0.0075)], 0.0022, "cloth_light", 0.005, 0.002, label="fringe")


def _harness(c: Coat) -> None:
    b = c.b
    boards(c, stripes=1)
    for side in (-1.0, 1.0):
        x = side * b.chest_w * 0.56
        for back in (False, True):
            c.ribbon(
                [(x, b.shoulder + 0.013), (x, b.shoulder - 0.05), (side * b.waist_w * 0.62, b.waist)],
                0.017,
                "strap",
                back=back,
            )
        c.box(x, b.shoulder - 0.012, (0.02, 0.004, 0.012), "brass", 0.005, 0.0012)
    z = b.shoulder - 0.045
    c.ribbon([(-b.chest_w * 0.6, z), (0, z), (b.chest_w * 0.6, z)], 0.0145, "strap", 0.004)
    c.box(0, z, (0.02, 0.006, 0.02), "brass", 0.006, 0.002)
    for side in (-1.0, 1.0):
        c.box(side * b.waist_w * 0.62, b.waist + 0.004, (0.026, 0.017, 0.034), "strap", 0.008, 0.003)


def _mapcase(c: Coat) -> None:
    k, b = c.k, c.b
    boards(c, stripes=1)
    _pockets(c)
    c.diagonal(0.0145, "strap")
    at = Vector((b.hip_w * 1.12, 0.018, b.hip + 0.012))
    turn = Matrix.Rotation(1.15, 4, "Z")
    for shift, size, role, bevel in (
        ((0, 0, 0), (0.058, 0.018, 0.056), "strap", 0.004),
        ((0, -0.003, 0.014), (0.061, 0.023, 0.03), "strap", 0.004),
        ((0, -0.016, 0.004), (0.01, 0.004, 0.014), "brass", 0.001),
    ):
        part = k.box((0, 0, 0), size, role, bevel, label="case")
        part.matrix_world = Matrix.Translation(at) @ turn @ Matrix.Translation(shift)
        k.bind(part, rigid("hips"))


CHESTS = {
    "plain": _plain,
    "sash": _sash,
    "placket": _placket,
    "loops": _loops,
    "crossbelt": _crossbelt,
    "bandolier": _bandolier,
    "boards": _boards,
    "epaulette": _epaulette,
    "lanyard": _lanyard,
    "pouch": _pouch,
    "scarf": _scarf,
    "harness": _harness,
    "mapcase": _mapcase,
}


# ---------------------------------------------------------------------- limbs


def _creases(at: float, spread: float, depth: float, seed: int, along: float, twist: float = 1.5):
    """Folds bunched round a joint `at` of the way down a sleeve or a leg."""

    def relief(angle, t, _points):
        c, s = np.cos(angle), np.sin(angle)
        folds = ridges(c * 1.3 + 3, t * along + twist * s, s * 1.3, seed) ** 2 - 0.45
        long = ridges(c * 2.4, t * 2.2, s * 2.4, seed + 1) ** 2 - 0.45
        return depth * (folds * (bell(t - at, spread) + 0.22) + 0.4 * long)

    return relief


def arms(k: Kit, b, lk) -> None:
    for side, arm, fore in ((-1.0, "arm_l", "fore_l"), (1.0, "arm_r", "fore_r")):
        x0, x1, x2 = side * b.shoulder_x, side * (b.shoulder_x + 0.01), side * (b.shoulder_x + 0.012)
        r = b.arm_r
        path = [
            ((x0 * 0.7, 0, b.shoulder + 0.007), r * 0.55, r * 0.85),
            ((x0 * 0.9, 0, b.shoulder - 0.004), r * 0.95, r * 1.12),
            ((x0 * 1.0, 0, b.shoulder - 0.028), r * 1.1, r * 1.26),
            ((x1, -0.002, (b.shoulder + b.elbow) / 2 - 0.004), r * 0.94, r * 1.06),
            ((x1, -0.004, b.elbow), r * 0.86, r * 0.95),
            ((x1, 0.0, b.elbow - 0.03), r * 0.86, r * 0.98),
            ((x2, 0.004, b.wrist + 0.006), r * 0.68, r * 0.76),
        ]
        relief = _creases(0.52, 0.12, 0.0052, 131 + int(side), 15.0)
        depth = (lambda a, t, p: shaded(relief(a, t, p), 0.0045)) if k.hi else None
        sleeve = sculpt.limb(
            k, path, "cloth", "sleeve", (12, 90), (13, 200), relief if k.hi else None, depth, 2.2, boost=1.1
        )
        k.bind(sleeve, meeting(arm, fore, b.elbow))
        _cuff(k, b, lk, x2, side, fore)
        glove = "glove" if lk.gloves else "skin"
        if side > 0 and lk.prop not in ("none", "monocle"):
            _fist(k, Vector((x2, 0.006, b.wrist - 0.034)), side, glove, fore, b)
        else:
            _hand(k, Vector((x2, 0.005, b.wrist)), side, glove, fore, b)


def _cuff(k: Kit, b, lk, x: float, side: float, fore: str) -> None:
    r = b.arm_r
    wide = 0.92 if lk.gloves else 0.8
    role = "glove" if lk.gloves else "cloth_dark"
    path = [
        ((x, 0.0035, b.wrist + 0.034), r * (wide + 0.06), r * (wide + 0.16)),
        ((x, 0.004, b.wrist + 0.016), r * wide, r * (wide + 0.1)),
        ((x, 0.005, b.wrist - 0.001), r * (wide - 0.06), r * (wide + 0.04)),
    ]
    k.bind(sculpt.limb(k, path, role, "cuff", (12, 60), (4, 24), square=2.2), rigid(fore))
    if k.hi and not lk.gloves:
        for dz in (0.029, 0.023):
            ring = [((x, 0.0037, b.wrist + dz + e), r * (wide + 0.1), r * (wide + 0.2)) for e in (-0.0011, 0.0011)]
            sculpt.limb(k, ring, "gold", "braid", (12, 60), (2, 4), square=2.2)
        shirt = [((x, 0.005, b.wrist + 0.002), r * 0.66, r * 0.76), ((x, 0.005, b.wrist - 0.005), r * 0.64, r * 0.74)]
        k.bind(sculpt.limb(k, shirt, "shirt", "shirt_cuff", (10, 40), (2, 4)), rigid(fore))


def _digit(k: Kit, path, r: float, role: str, fore: str) -> None:
    n = len(path)
    stations = [(at, r * (1.0 - 0.22 * i / (n - 1)), r * (1.0 - 0.22 * i / (n - 1))) for i, at in enumerate(path)]
    tip = Vector(path[-1]) + (Vector(path[-1]) - Vector(path[-2])).normalized() * r * 0.55
    stations.append((tip, r * 0.4, r * 0.4))

    def knuckles(_angle, t, _points):
        return -r * 0.13 * (bell(t - 0.36, 0.04) + bell(t - 0.68, 0.04))

    part = sculpt.limb(k, stations, role, "finger", (6, 20), (6, 44), knuckles if k.hi else None)
    k.bind(part, rigid(fore))


def _palm(k: Kit, wrist: Vector, knuckle: Vector, side: float, role: str, fore: str, size: float) -> None:
    middle = (wrist + knuckle) / 2 + Vector((side * 0.001, 0.001, 0))
    path = [
        (wrist + Vector((0, 0, 0.012)), 0.0095 * size, 0.0125 * size),
        (wrist, 0.0092 * size, 0.013 * size),
        (middle, 0.0098 * size, 0.0185 * size),
        (knuckle, 0.0076 * size, 0.0192 * size),
        (knuckle + Vector((0, 0, -0.004)), 0.004 * size, 0.0165 * size),
    ]
    k.bind(sculpt.limb(k, path, role, "palm", (10, 40), (7, 50), square=2.6), rigid(fore))


def _hand(k: Kit, wrist: Vector, side: float, role: str, fore: str, b) -> None:
    """An open hand at rest, its fingers half curled toward the thigh."""
    size = 0.88 + 4.0 * (b.arm_r - 0.0188)
    knuckle = wrist + Vector((-side * 0.002, 0.002, -0.031 * size))
    _palm(k, wrist, knuckle, side, role, fore, size)
    for i, (y, long) in enumerate(((0.0142, 0.92), (0.0048, 1.03), (-0.0046, 0.96), (-0.0136, 0.78))):
        root = knuckle + Vector((side * 0.001, y * size, 0.001))
        curl = 1.0 + 0.22 * i
        reach = 0.0305 * long * size
        steps = ((0, 0, 0), (-0.05 * curl, 0.03, -0.42), (-0.24 * curl, 0.04, -0.78), (-0.5 * curl, 0.03, -1.0))
        _digit(
            k,
            [root + Vector((side * dx * reach, dy * reach, dz * reach)) for dx, dy, dz in steps],
            0.0052 * size,
            role,
            fore,
        )
    root = wrist + Vector((-side * 0.004, 0.013 * size, -0.008))
    steps = ((0, 0, 0), (-0.002, 0.009, -0.011), (-0.005, 0.0125, -0.0215), (-0.009, 0.013, -0.031))
    _digit(
        k, [root + Vector((side * dx * size, dy * size, dz * size)) for dx, dy, dz in steps], 0.0058 * size, role, fore
    )


def _fist(k: Kit, grip: Vector, side: float, role: str, fore: str, b) -> None:
    """A hand closed round what it carries, which runs forward and down through the grip."""
    size = 0.88 + 4.0 * (b.arm_r - 0.0188)
    tip = 0.8
    along = Vector((0, math.sin(tip), -math.cos(tip)))
    up = Vector((0, math.cos(tip), math.sin(tip)))
    out = Vector((side, 0, 0))
    wrist = grip + Vector((-side * 0.0, -0.001, 0.034))
    knuckle = grip + out * 0.011 * size - up * 0.003
    _palm(k, wrist, knuckle, side, role, fore, size)
    ring = 0.0128 * size
    for i in range(4):
        root = grip + along * (0.0145 - i * 0.0096) * size
        path = []
        for turn in (15, -45, -105, -165, -215):
            a = math.radians(turn)
            path.append(root + out * ring * math.cos(a) + up * ring * math.sin(a))
        _digit(k, path, 0.0056 * size, role, fore)
    thumb = [
        grip + up * 0.012 * size + along * 0.006 + out * 0.004,
        grip + up * 0.0135 * size + along * 0.016 * size - out * 0.004,
        grip + up * 0.0095 * size + along * 0.0205 * size - out * 0.0115 * size,
        grip - up * 0.001 + along * 0.02 * size - out * 0.0155 * size,
    ]
    _digit(k, thumb, 0.0062 * size, role, fore)


def legs(k: Kit, b, lk) -> None:
    for side, leg, shin in ((-1.0, "leg_l", "shin_l"), (1.0, "leg_r", "shin_r")):
        x, r = side * b.leg_x, b.leg_r
        path = [
            ((x * 0.9, -0.002, b.hip + 0.012), r * 1.0, r * 1.2),
            ((x, 0, b.hip - 0.03), r * 1.02, r * 1.18),
            ((x + side * 0.003, 0.001, (b.hip + b.knee) / 2 + 0.01), r * 0.99, r * 1.06),
            ((x, 0.003, b.knee + 0.008), r * 0.72, r * 0.8),
            ((x, 0.002, b.knee - 0.03), r * 0.7, r * 0.76),
        ]
        relief = _creases(0.86, 0.16, 0.0055, 141 + int(side), 12.0)
        paint = (lambda a, t, p: shaded(relief(a, t, p), 0.005)) if k.hi else None
        trouser = sculpt.limb(
            k, path, "trouser", "trouser", (11, 80), (9, 160), relief if k.hi else None, paint, boost=0.65
        )
        k.bind(trouser, meeting(leg, shin, b.knee))
        _boot(k, b, lk, x, side, shin)


def _boot(k: Kit, b, lk, x: float, side: float, shin: str) -> None:
    r = b.leg_r
    top = b.knee - 0.012
    path = [
        ((x, 0.003, top), r * 0.86, r * 0.92),
        ((x, 0.001, top - 0.022), r * 0.84, r * 0.92),
        ((x, -0.004, top - 0.055), r * 0.8, r * 0.92),
        ((x, -0.003, 0.062), r * 0.56, r * 0.66),
        ((x, 0.001, 0.04), r * 0.56, r * 0.7),
        ((x, 0.004, 0.016), r * 0.56, r * 0.76),
    ]

    def wrinkles(angle, t, _points):
        folds = ridges(np.cos(angle) * 1.2, t * 26 + 2.2 * np.sin(angle), 0.0, 151) ** 2 - 0.45
        return 0.0032 * folds * (bell(t - 0.78, 0.09) + 0.15)

    shaft = sculpt.limb(k, path, lk.boots, "boot", (11, 70), (9, 150), wrinkles if k.hi else None, boost=0.65)
    k.bind(shaft, rigid(shin))
    if k.hi:
        cuff = [((x, 0.003, top + 0.0015), r * 0.88, r * 0.94), ((x, 0.0025, top - 0.005), r * 0.89, r * 0.95)]
        sculpt.limb(k, cuff, lk.boots, "boot_top", (11, 70), (3, 10))
    # The foot, from the heel to the toe: high over the instep, flat underneath.
    n, m = (80, 90) if k.hi else (10, 9)
    t = np.linspace(0, 1, m)[:, None]
    a = np.arange(n)[None, :] * math.tau / n
    wide = curve((0, 0.12, 0.35, 0.68, 0.9, 1), (0.007, 0.0165, 0.017, 0.0215, 0.0155, 0.004), t)
    high = curve((0, 0.12, 0.35, 0.68, 0.9, 1), (0.02, 0.042, 0.045, 0.026, 0.018, 0.008), t)
    y = -0.026 + 0.094 * t
    turn = side * 0.1
    up = np.maximum(np.sin(a), -0.05)
    px = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.75 * wide
    pz = 0.0075 + np.sign(up) * np.abs(up) ** 0.85 * high
    points = np.stack(np.broadcast_arrays(x + px + turn * (y + 0.01), y, pz), -1)
    k.bind(sculpt.grid(k, points, lk.boots, "foot", boost=0.7), rigid(shin))
    sole = []
    for s in np.linspace(0, math.tau, 18, endpoint=False):
        q = (1 - math.cos(s)) / 2
        half = float(curve((0, 0.12, 0.35, 0.68, 0.9, 1), (0.0, 0.0165, 0.0165, 0.0225, 0.016, 0.0), q)) * 1.06
        sy = -0.028 + 0.099 * q
        sole.append((x + math.copysign(half, math.sin(s)) + turn * (sy + 0.01), sy))
    k.bind(k.loft([(0.0, sole), (0.0085, sole)], "rubber", 0.0012, label="sole"), rigid(shin))


def neck(k: Kit, b, lk) -> None:
    r = b.neck_r
    path = [
        ((0, -0.004, b.shoulder + 0.014), r * 1.2, r * 1.2),
        ((0, -0.001, b.shoulder + 0.034), r, r * 1.04),
        ((0, 0.0, b.neck + 0.02), r * 1.02, r * 1.1),
        ((0, 0.0, b.neck + 0.04), r * 1.0, r * 1.1),
    ]

    def cords(angle, t, _points):
        lean = np.abs(np.cos(angle)) - 0.42 - 0.3 * t
        return 0.0022 * bell(lean, 0.13) * (np.sin(angle) > 0) + (
            0.0 if lk.woman else 0.003 * bell(np.cos(angle), 0.16) * (np.sin(angle) > 0) * bell(t - 0.55, 0.12)
        )

    part = sculpt.limb(k, path, "skin", "neck", (12, 80), (6, 70), cords if k.hi else None)
    k.bind(part, meeting("head", "torso", b.neck - 0.012, 0.012))


def mantle(c: Coat) -> None:
    """A cape hung off the shoulders, open in front; a fur one is shorter and has a pelt for a collar."""
    k, b = c.k, c.b
    fur = c.lk.mantle == "fur"
    n, m = (360, 260) if k.hi else (36, 14)
    # Out along the outside from one front edge round the back to the other, and home inside.
    half = n // 2
    s = np.concatenate([np.linspace(-1, 1, half), np.linspace(1, -1, n - half)])[None, :]
    inner = np.concatenate([np.zeros(half), np.ones(n - half)])[None, :]
    t = np.linspace(0, 1, m)[:, None]
    hem = 0.14 if fur else 0.085
    drop = smooth(t, 0.0, 0.16)
    open_to = 118 + 14 * drop - 22 * smooth(t, 0.2, 1.0)
    angle = np.radians(-90 + s * open_to)
    ca, sa = np.cos(angle), np.sin(angle)
    top, shoulder = b.shoulder + 0.03, b.shoulder + 0.008
    z = np.where(
        t < 0.16,
        top + (shoulder - top) * (t / 0.16) ** 1.6,
        shoulder + (hem - shoulder) * np.clip((t - 0.16) / 0.84, 0, 1),
    )
    out = np.clip((t - 0.16) / 0.84, 0, 1)
    wide = b.neck_r * 1.7 + (b.shoulder_x + b.arm_r * 1.5 - b.neck_r * 1.7) * smooth(t, 0, 0.2) + 0.02 * out
    deep = b.neck_r * 1.8 + (b.chest_d * 1.28 - b.neck_r * 1.8) * smooth(t, 0, 0.2) + 0.05 * out**1.2
    wave = np.cos(s * 17 + 0.8 * np.sin(s * 5)) * 0.011 * out**1.1
    rise, tint = wave, None
    if k.hi:
        fine = (ridges(s * 9 + 0.5 * out, out * 0.9, 0.0, 161) ** 2 - 0.45) * 0.012 * smooth(out, 0, 0.5)
        drape = (ridges(s * 4, t * 9 + 3 * np.abs(s), 0.0, 162) - 0.6) * 0.004 * bell(t - 0.24, 0.12)
        rise = wave + fine + drape
        tint = shaded(rise * np.ones(z.shape), 0.016)
        trim = smooth(np.abs(out - 0.955), 0.011, 0.008) * (1 - inner)
        tint = tint * (1 + 1.1 * trim[..., None])
    rise = rise - 0.0045 * inner
    points = np.stack(np.broadcast_arrays(ca * (wide + rise), sa * (deep + rise) - 0.004 - 0.012 * out, z), -1)
    part = sculpt.grid(k, points, "cloth_dark" if not fur else "cloth", "cape", tint=tint, boost=0.55)

    def weigh(co: Vector) -> dict[str, float]:
        low = max(0.0, min(1.0, (b.waist + 0.03 - co.z) / 0.12))
        return {bone: w for bone, w in (("torso", 1 - low), ("hips", low)) if w > 0.0}

    k.bind(part, weigh)
    if fur:
        _pelt(c)
        return
    for side in (-1.0, 1.0):
        at = c.at(side * b.chest_w * 0.62, b.shoulder + 0.004, 0.005)
        k.bind(k.cyl(at, at + Vector((0, 0.004, 0.001)), 0.0085, 0.0065, "gold", 9, 0.001, "clasp"), rigid("torso"))
    chain = [
        (
            c.at(b.chest_w * 0.62 * (1 - 2 * i / 8), b.shoulder + 0.003 - 0.02 * math.sin(math.pi * i / 8), 0.005),
            0.0017,
            0.0017,
        )
        for i in range(9)
    ]
    k.bind(
        sculpt.limb(
            k, chain, "gold", "chain", (4, 10), (10, 120), (lambda a, t, p: 0.0007 * np.sin(t * 190)) if k.hi else None
        ),
        rigid("torso"),
    )


def _pelt(c: Coat) -> None:
    """The fur round the shoulders: a thick roll, combed out and down in tufts."""
    k, b = c.k, c.b
    n, m = (420, 200) if k.hi else (30, 9)
    a = sculpt.ring_angles(n)[None, :]
    t = np.linspace(0, 1, m)[:, None]
    e = math.pi * (0.62 - 1.25 * t)
    s, co = np.sin(a), np.cos(a)
    front = smooth(s, 0.3, 1.0)
    size = 0.024 - 0.006 * front
    swell, tint = 0.0, None
    tufts = ridges(co * 4 + t * 0.7, s * 4, t * 1.3, 171)
    if k.hi:
        hairs = ridges(co * 15 + t * 1.5, s * 15, t * 2.4, 172)
        fine = ridges(co * 44, s * 44, t * 3.5, 173)
        swell = 0.013 * (tufts - 0.55) + 0.005 * (hairs - 0.6) + 0.0018 * (fine - 0.6)
        tint = np.repeat((0.35 + 0.75 * tufts**2 + 0.7 * hairs**2 + 0.5 * fine**2)[..., None], 3, -1)
    else:
        swell = 0.013 * (tufts - 0.55)
    r = size + swell * smooth(t, 0.0, 0.3)
    out = np.cos(e) * r
    wide, deep = b.shoulder_x * 0.78, b.chest_d * 0.78
    x, y = co * (wide + out), s * (deep + out) - 0.004
    z = b.shoulder + 0.017 + np.sin(e) * r - 0.022 * front - 0.012 * np.abs(co) - 0.01 * t * tufts
    points = np.stack(np.broadcast_arrays(x, y, z), -1)
    k.bind(sculpt.grid(k, points, "fur", "pelt", tint=tint, caps=(False, False)), rigid("torso"))


def build(k: Kit, b, lk) -> None:
    legs(k, b, lk)
    coat = Coat(k, b, lk)
    coat.body()
    coat.skirt()
    coat.belt()
    neck(k, b, lk)
    collar(coat)
    CHESTS[lk.chest](coat)
    arms(k, b, lk)
    if lk.mantle != "none":
        mantle(coat)
