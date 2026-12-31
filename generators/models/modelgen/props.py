"""What a general carries, built in the grip of their right hand."""

from __future__ import annotations

import math

from mathutils import Matrix, Vector

from .kit import Kit


def rigid(bone: str):
    return lambda _co: {bone: 1.0}


# How large each prop is against the size it was first drawn at: weapons at their
# real length, papers and instruments small enough for a hand to hold.
SIZES = {
    "coins": 0.6,
    "helm": 0.95,
    "sabre": 1.5,
    "dagger": 1.15,
    "baton": 1.1,
    "axe": 0.98,
    "medal": 0.5,
    "pipe": 0.62,
    "cigar": 0.6,
    "whistle": 0.6,
    "scales": 0.75,
    "card": 0.7,
    "hammer": 0.88,
    "wrench": 1.1,
    "anchor": 0.95,
}
SMALL = 0.8


class Held:
    """A prop's frame: the fist at the origin, -Z out of its bottom and tipped forward.

    At this tip the frame's XZ plane faces the board camera square on, so a prop is
    drawn flat in XZ and +Y is toward the lens. That keeps a blade's full length and a
    card's whole face on the board, where a straight-down hang would foreshorten them.
    """

    TIP = 0.8

    def __init__(self, k: Kit, grip: Vector, size: float) -> None:
        self.k = k
        self.size = size
        self.frame = Matrix.Translation(grip) @ Matrix.Rotation(self.TIP, 4, "X") @ Matrix.Scale(size, 4)

    def _own(self, part):
        part.matrix_world = self.frame @ part.matrix_world
        return self.k.bind(part, rigid("prop"))

    def box(self, at, size, role, bevel=0.003, taper=1.0):
        return self._own(self.k.box(at, size, role, bevel, taper, label="prop"))

    def egg(self, at, radii, role, rings=5, sides=8):
        return self._own(self.k.ellipsoid(at, radii, role, rings, sides, "prop"))

    def flat(self, outline, role, depth=0.012, bevel=0.003, y=0.0):
        return self._own(self.k.side_profile(outline, y - depth / 2, y + depth / 2, role, bevel, "prop"))

    def cyl(self, p0, p1, r0, r1=None, role="steel", sides=8, bevel=0.0):
        a, c = self.frame @ Vector(p0), self.frame @ Vector(p1)
        ends = (r0 * self.size, None if r1 is None else r1 * self.size)
        return self.k.bind(self.k.cyl(a, c, *ends, role, sides, bevel * self.size, "prop"), rigid("prop"))

    def disc(self, x, y, z, r, role, depth=0.008, sides=10):
        return self.cyl((x, y - depth / 2, z), (x, y + depth / 2, z), r, None, role, sides, 0.001)

    def mark(self, at, size, role, turn: float = 0.0) -> None:
        """Print on the prop, for the bake alone; `turn` spins it about the prop's face."""
        if self.k.hi:
            part = self.box(at, size, role, 0.0)
            part.matrix_world = part.matrix_world @ Matrix.Rotation(turn, 4, "Y")


def _prop_none(_p: Held) -> None:
    pass


def _prop_sabre(p: Held) -> None:
    p.cyl((0, 0, 0.024), (0, 0, -0.02), 0.0068, 0.0076, "boot", 8)
    p.egg((0, 0, 0.026), (0.0085, 0.0085, 0.007), "gold", 4, 8)
    p.box((0, 0, -0.0225), (0.03, 0.014, 0.005), "gold", 0.0015)
    # The knuckle guard, from the pommel round to the cross.
    bow = [(0.004, 0.027), (0.016, 0.022), (0.0215, 0.006), (0.0205, -0.01), (0.014, -0.022)]
    for a, b in zip(bow, bow[1:]):
        p.cyl((a[0], 0, a[1]), (b[0], 0, b[1]), 0.0028, None, "gold", 6)
    spine, edge = [], []
    for i in range(12):
        t = i / 11
        z = -0.024 - 0.2 * t
        x = -0.026 * t * t
        half = 0.0062 * (1.0 - 0.25 * t) * (1.0 if t < 0.86 else (1.0 - t) / 0.14 + 0.02)
        spine.append((x - half, z))
        edge.append((x + half, z))
    p.flat(edge + spine[::-1], "steel", 0.0042, 0.0012)


def _prop_dagger(p: Held) -> None:
    p.cyl((0, 0, 0.018), (0, 0, -0.022), 0.01, None, "boot", 6)
    p.box((0, 0, -0.026), (0.044, 0.018, 0.011), "gold", 0.003)
    p.flat([(-0.014, -0.03), (0.014, -0.03), (0.012, -0.08), (0.0, -0.118), (-0.012, -0.08)], "steel", 0.01, 0.0015)


def _prop_baton(p: Held) -> None:
    p.cyl((0, 0, 0.03), (0, 0, -0.13), 0.012, None, "boot", 8)
    for z in (0.03, -0.13):
        p.cyl((0, 0, z + 0.01), (0, 0, z - 0.01), 0.016, None, "gold", 8, 0.002)


def _prop_axe(p: Held) -> None:
    p.cyl((0, 0, 0.03), (0, 0, -0.205), 0.0115, None, "wood", 8)
    head = [
        (-0.012, -0.186),
        (0.03, -0.19),
        (0.074, -0.22),
        (0.09, -0.16),
        (0.074, -0.098),
        (0.03, -0.128),
        (-0.012, -0.134),
    ]
    p.flat(head, "steel", 0.014, 0.002)
    p.flat([(-0.03, -0.17), (-0.012, -0.186), (-0.012, -0.14), (-0.03, -0.155)], "steel", 0.012, 0.002)


def _prop_hammer(p: Held) -> None:
    p.cyl((0, 0, 0.03), (0, 0, -0.17), 0.0115, None, "wood", 8)
    p.box((0, 0, -0.178), (0.104, 0.05, 0.054), "gunmetal", 0.006)
    for side in (-1.0, 1.0):
        p.box((side * 0.057, 0, -0.178), (0.012, 0.056, 0.06), "steel", 0.003)


def _prop_wrench(p: Held) -> None:
    p.box((0, 0, -0.065), (0.024, 0.012, 0.15), "steel", 0.003)
    jaw = [
        (-0.03, -0.128),
        (0.03, -0.128),
        (0.04, -0.158),
        (0.03, -0.19),
        (0.013, -0.19),
        (0.012, -0.156),
        (-0.012, -0.156),
        (-0.013, -0.19),
        (-0.03, -0.19),
        (-0.04, -0.158),
    ]
    p.flat(jaw, "steel", 0.014, 0.003)
    p.egg((0, 0, 0.018), (0.02, 0.009, 0.02), "steel", 4, 8)


def _prop_anchor(p: Held) -> None:
    p.cyl((0, 0, 0.03), (0, 0, -0.17), 0.012, None, "gunmetal", 8)
    p.box((0, 0, -0.03), (0.086, 0.016, 0.016), "gunmetal", 0.004)
    arms = [
        (-0.076, -0.098),
        (-0.07, -0.145),
        (-0.04, -0.178),
        (0.0, -0.19),
        (0.04, -0.178),
        (0.07, -0.145),
        (0.076, -0.098),
        (0.05, -0.135),
        (0.0, -0.158),
        (-0.05, -0.135),
    ]
    p.flat(arms, "gunmetal", 0.018, 0.004)


def _prop_pipe(p: Held) -> None:
    p.cyl((0, 0.01, 0.0), (0, 0.01, -0.058), 0.0085, 0.0095, "boot", 6)
    p.cyl((0, -0.004, -0.076), (0, 0.042, -0.076), 0.024, 0.03, "wood", 10, 0.002)
    p.disc(0, 0.043, -0.076, 0.021, "ink", 0.003)
    p.disc(0, 0.045, -0.076, 0.011, "ember", 0.002)


def _prop_cigar(p: Held) -> None:
    p.cyl((0, 0.01, 0.0), (0, 0.01, -0.09), 0.014, 0.015, "leather", 8)
    p.cyl((0, 0.01, -0.09), (0, 0.01, -0.104), 0.0155, 0.012, "ember", 8)
    p.cyl((0, 0.01, -0.02), (0, 0.01, -0.03), 0.0155, None, "gold", 8)


def _prop_medal(p: Held) -> None:
    p.box((0, 0.012, -0.036), (0.038, 0.006, 0.062), "ribbon", 0.002)
    p.disc(0, 0.016, -0.09, 0.037, "gold", 0.01, 12)
    p.mark((0, 0.024, -0.09), (0.03, 0.002, 0.03), "ribbon")


def _prop_card(p: Held) -> None:
    p.box((0, 0.012, -0.058), (0.066, 0.006, 0.098), "shirt", 0.003)
    p.mark((0, 0.018, -0.058), (0.03, 0.003, 0.03), "team_dark", math.pi / 4)


def _book(p: Held, width: float, height: float, role: str) -> None:
    z = -height / 2 - 0.006
    p.box((0, 0.008, z), (width, 0.006, height), role, 0.002)
    p.box((0, 0.034, z), (width, 0.006, height), role, 0.002)
    p.box((-width / 2 + 0.002, 0.021, z), (0.006, 0.03, height), role, 0.002)
    p.box((0.002, 0.021, z), (width - 0.008, 0.022, height - 0.01), "bone", 0.0)


def _prop_book(p: Held) -> None:
    _book(p, 0.086, 0.104, "cover_red")
    p.mark((0, 0.0375, -0.04), (0.05, 0.002, 0.012), "gold")


def _prop_ledger(p: Held) -> None:
    _book(p, 0.1, 0.122, "cover_green")
    p.box((0, 0.039, -0.066), (0.104, 0.004, 0.018), "gold", 0.001)


def _prop_drone(p: Held) -> None:
    z = -0.054
    for a in (-1.0, 1.0):
        arm = p.k.box((0, 0.02, z), (0.13, 0.008, 0.012), "gunmetal", 0.001, label="prop")
        arm.matrix_world = Matrix.Rotation(a * math.pi / 4, 4, (0, 1, 0)) @ arm.matrix_world
        arm.matrix_world.translation = (0, 0.02, z)
        p._own(arm)
    p.box((0, 0.022, z), (0.05, 0.022, 0.05), "gunmetal", 0.008)
    p.disc(0, 0.036, z, 0.012, "lens", 0.004)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            p.disc(sx * 0.044, 0.028, z + sz * 0.044, 0.029, "glare", 0.004, 12)


def _prop_radio(p: Held) -> None:
    p.box((0, 0.018, -0.05), (0.06, 0.032, 0.096), "olive", 0.005)
    p.cyl((0.02, 0.018, -0.004), (0.02, 0.018, 0.08), 0.007, 0.004, "gunmetal", 6)
    p.mark((0, 0.036, -0.066), (0.04, 0.002, 0.03), "gunmetal")
    p.mark((-0.014, 0.036, -0.028), (0.016, 0.002, 0.012), "ember")


def _prop_helm(p: Held) -> None:
    p.egg((0, 0.028, -0.06), (0.062, 0.058, 0.05), "gunmetal", 6, 12)
    p.egg((0, 0.018, -0.086), (0.076, 0.07, 0.012), "gunmetal", 4, 12)
    p.mark((0, 0.08, -0.05), (0.03, 0.006, 0.024), "gold")


def _prop_plane(p: Held) -> None:
    p.cyl((0, 0.022, 0.024), (0, 0.022, -0.112), 0.017, 0.015, "steel", 8, 0.002)
    p.cyl((0, 0.022, -0.112), (0, 0.022, -0.132), 0.015, 0.005, "gold", 8)
    wings = [
        (-0.008, -0.1),
        (0.008, -0.1),
        (0.086, -0.038),
        (0.086, -0.018),
        (0.0, -0.044),
        (-0.086, -0.018),
        (-0.086, -0.038),
    ]
    p.flat(wings, "team_light", 0.009, 0.002, 0.022)
    p.flat(
        [(-0.038, 0.022), (0.038, 0.022), (0.03, 0.006), (0.0, -0.002), (-0.03, 0.006)],
        "team_light",
        0.008,
        0.002,
        0.022,
    )
    p.box((0, 0.038, 0.018), (0.008, 0.024, 0.024), "team", 0.002)


def _prop_coins(p: Held) -> None:
    p.egg((0, 0.016, -0.056), (0.05, 0.036, 0.052), "strap", 5, 10)
    p.cyl((0, 0.016, -0.008), (0, 0.016, 0.008), 0.02, 0.014, "gold", 6)
    p.disc(-0.022, 0.054, -0.058, 0.027, "gold", 0.007)
    p.disc(0.024, 0.06, -0.07, 0.027, "gold", 0.007)


def _prop_whistle(p: Held) -> None:
    p.cyl((-0.034, 0.016, -0.03), (0.02, 0.016, -0.03), 0.014, None, "brass", 8, 0.002)
    p.egg((0.022, 0.016, -0.034), (0.024, 0.02, 0.024), "brass", 5, 10)
    p.box((-0.01, 0.016, -0.012), (0.012, 0.012, 0.02), "ribbon", 0.002)


def _prop_compass(p: Held) -> None:
    p.disc(0, 0.016, -0.056, 0.042, "brass", 0.014, 12)
    p.disc(0, 0.026, -0.056, 0.033, "bone", 0.004, 12)
    p.box((0, 0.016, -0.01), (0.012, 0.008, 0.012), "brass", 0.002)
    p.mark((0.004, 0.03, -0.048), (0.008, 0.002, 0.03), "ribbon")
    p.mark((-0.004, 0.03, -0.066), (0.008, 0.002, 0.02), "gunmetal")


def _prop_scales(p: Held) -> None:
    p.cyl((0, 0.016, 0.014), (0, 0.016, -0.046), 0.008, None, "gold", 6)
    p.box((0, 0.016, -0.018), (0.15, 0.012, 0.012), "gold", 0.003)
    for side in (-1.0, 1.0):
        p.box((side * 0.068, 0.016, -0.05), (0.007, 0.007, 0.06), "gold", 0.0)
        p.disc(side * 0.068, 0.016, -0.09, 0.03, "gold", 0.01, 10)


def _prop_monocle(_p: Held) -> None:
    """Worn, not held: `_monocle` draws it on the face."""


PROPS = {
    "none": _prop_none,
    "sabre": _prop_sabre,
    "dagger": _prop_dagger,
    "baton": _prop_baton,
    "axe": _prop_axe,
    "hammer": _prop_hammer,
    "wrench": _prop_wrench,
    "anchor": _prop_anchor,
    "pipe": _prop_pipe,
    "cigar": _prop_cigar,
    "medal": _prop_medal,
    "card": _prop_card,
    "book": _prop_book,
    "ledger": _prop_ledger,
    "drone": _prop_drone,
    "radio": _prop_radio,
    "helm": _prop_helm,
    "plane": _prop_plane,
    "coins": _prop_coins,
    "whistle": _prop_whistle,
    "compass": _prop_compass,
    "scales": _prop_scales,
    "monocle": _prop_monocle,
}


def build_prop(k: Kit, name: str, grip: Vector) -> None:
    PROPS[name](Held(k, grip, SIZES.get(name, SMALL)))
