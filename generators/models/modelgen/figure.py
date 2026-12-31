"""A general as a painted figure: an officer at five and a half heads, on a skeleton.

Every bone stands straight up in the rest pose, so the game's `ActorPose3D` poses it
by angle alone: +X on a limb swings it forward. The clips live in the game, as pure
functions of its clock. The figure faces +Y here, which is the game's -Z, and its
right hand is on +X.

A general's module is one `Look`: the row `CommanderLooks3D` holds for them, plus the
few things that row cannot say and a face needs. The head is `face.py`, the hair and
what is worn on it `hair.py`, the uniform `uniform.py`, the prop `props.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import bpy
from mathutils import Vector

from .kit import Kit
from .paint import Role, grey

BONES = {
    "hips": None,
    "torso": "hips",
    "head": "torso",
    "arm_l": "torso",
    "fore_l": "arm_l",
    "arm_r": "torso",
    "fore_r": "arm_r",
    "prop": "fore_r",
    "leg_l": "hips",
    "shin_l": "leg_l",
    "leg_r": "hips",
    "shin_r": "leg_r",
}


# Every general's bake: paint and normal map sizes, how far the rays start out and reach
# in, and how many times over it is drawn before it is averaged down.
BAKE = (1024, 768, 0.0075, 0.024, 2)


@dataclass(frozen=True)
class Body:
    """A figure's proportions, in cells."""

    hip: float = 0.345
    waist: float = 0.425
    shoulder: float = 0.545
    neck: float = 0.585
    knee: float = 0.185
    elbow: float = 0.425
    wrist: float = 0.322
    head_unit: float = 0.0665
    chest_w: float = 0.083
    chest_d: float = 0.058
    waist_w: float = 0.066
    hip_w: float = 0.072
    shoulder_x: float = 0.09
    arm_r: float = 0.0235
    leg_x: float = 0.039
    leg_r: float = 0.036
    neck_r: float = 0.028
    hem: float = 0.304

    @property
    def head_z(self) -> float:
        return self.neck + self.head_unit


# The heights are the game's landmarks too (`PaintedFigure3D`): no body moves them.
MAN = Body()
WOMAN = Body(
    head_unit=0.064,
    chest_w=0.07,
    chest_d=0.052,
    waist_w=0.052,
    hip_w=0.069,
    shoulder_x=0.0745,
    arm_r=0.0188,
    leg_x=0.035,
    leg_r=0.033,
    neck_r=0.0215,
    hem=0.316,
)

# `CommanderLooks3D`'s tables: `portraitgen/head.py` SKIN_BASES, `portraitgen/hair.py` HAIR_BASES.
SKIN_BASES = {
    "dark": (138, 90, 60),
    "light": (242, 201, 160),
    "medium": (217, 160, 102),
    "pale": (246, 220, 194),
    "tan": (198, 134, 66),
}
HAIR_BASES = {
    "auburn": (140, 74, 47),
    "black": (38, 38, 38),
    "blonde": (224, 184, 76),
    "brown": (90, 60, 40),
    "darkbrown": (51, 37, 26),
    "grey": (189, 189, 189),
    "platinum": (231, 224, 204),
    "steel": (165, 165, 165),
}
# Flesh is redder than the flat tone a drawing uses for it: how far each skin leans.
FLESH = {
    "dark": (0.92, 0.8, 0.78),
    "light": (0.88, 0.79, 0.8),
    "medium": (0.86, 0.8, 0.92),
    "pale": (0.88, 0.8, 0.79),
    "tan": (0.9, 0.86, 1.22),
}
SKIN_CONTRAST = 34.0
HAIR_RUNGS = (1.0, 0.68, 0.40)

IRISES = {
    "blue": (0.06, 0.2, 0.36),
    "ice": (0.24, 0.42, 0.52),
    "green": (0.09, 0.25, 0.11),
    "hazel": (0.24, 0.15, 0.05),
    "brown": (0.14, 0.06, 0.025),
    "dark": (0.05, 0.028, 0.018),
    "grey": (0.2, 0.25, 0.28),
    "amber": (0.42, 0.21, 0.04),
    "cyan": (0.07, 0.34, 0.42),
}


@dataclass(frozen=True)
class Look:
    """The row `CommanderLooks3D` holds, then what only a face can say."""

    skin: str
    hair: str
    style: str
    acc: str
    acc2: str
    facial: str
    collar: str
    chest: str
    prop: str
    woman: bool = False
    age: str = "adult"  # young, adult, old
    mood: str = "calm"  # a key of `face.MOODS`
    iris: str = "brown"
    jaw: str = "round"  # a key of `face.JAWS`
    build: float = 1.0  # shoulders and limbs; the landmarks do not move
    gloves: bool = False
    boots: str = "boot"
    side: float = 1.0  # which way hair is swept or hung: +1 is the figure's right
    freckles: bool = False
    scar_side: float = 1.0
    mantle: str = "none"  # none, cape, fur: what is worn over the shoulders

    def wears(self, *names: str) -> bool:
        return self.acc in names or self.acc2 in names


def look(row: str, **traits) -> Look:
    """A `Look` from its `CommanderLooks3D` row, written as the game writes it."""
    return Look(*row.split(), **traits)


def body_of(lk: Look) -> Body:
    """Width is the only thing a body may vary: every height is a landmark."""
    base = WOMAN if lk.woman else MAN
    s, half = lk.build, 0.5 + lk.build * 0.5
    return replace(
        base,
        chest_w=base.chest_w * s,
        chest_d=base.chest_d * half,
        waist_w=base.waist_w * s * (1.06 if lk.age == "old" else 1.0),
        hip_w=base.hip_w * half,
        shoulder_x=base.shoulder_x * half,
        arm_r=base.arm_r * s,
        leg_r=base.leg_r * half,
        neck_r=base.neck_r * s,
    )


def linear(r: int, g: int, b: int) -> tuple[float, float, float]:
    def one(c: int) -> float:
        v = c / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (one(r), one(g), one(b))


def _luma(rgb: tuple[float, float, float]) -> float:
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def stood_off(hair: tuple[int, int, int], skin: tuple[int, int, int]) -> tuple[int, int, int]:
    """`CommanderLooks3D.stood_off`: a hair mass never ties with the cheek it frames."""
    tone = hair
    for rung in HAIR_RUNGS:
        tone = tuple(round(c * rung) for c in hair)
        if abs(_luma(tone) - _luma(skin)) >= SKIN_CONTRAST:
            break
    return tone


def _times(rgb, factors) -> tuple[float, float, float]:
    return tuple(c * m for c, m in zip(rgb, factors))


def _paints(lk: Look):
    """The general's skin and hair, as linear paint."""
    skin = SKIN_BASES[lk.skin]
    hair = tuple(max(c, 0.02) for c in linear(*stood_off(HAIR_BASES[lk.hair], skin)))
    if lk.hair == "blonde":
        # A rung down, blonde goes olive under the wash: hold on to its warmth.
        hair = _times(hair, (0.86, 0.74, 0.62))
    return _times(linear(*skin), FLESH[lk.skin]), hair


def looks_roles(lk: Look) -> dict[str, Role]:
    skin, hair = _paints(lk)
    plain = {"edge": 0.0, "dust": 0.0}
    cloth = {"team": True, "edge": 0.45, "dust": 0.12, "mottle": 0.55}
    return {
        "skin": Role(skin, wash=0.5, mottle=0.28, **plain),
        "hair": Role(tuple(min(1.0, c * 1.3) for c in hair), wash=0.75, mottle=0.4, **plain),
        "eye": Role((1.0, 1.0, 1.0), wash=0.3, mottle=0.0, **plain),
        "teeth": Role((0.8, 0.76, 0.68), wash=0.5, mottle=0.2, **plain),
        "patch": Role((0.02, 0.018, 0.018), wash=0.5, **plain),
        "cloth": Role(grey(0.46), **cloth),
        "cloth_light": Role(grey(0.7), **cloth),
        "cloth_dark": Role(grey(0.2), **cloth),
        "trouser": Role((0.042, 0.04, 0.046), edge=0.2, wash=0.7, dust=0.2, mottle=0.6),
        "fur": Role((0.12, 0.085, 0.06), edge=0.0, wash=1.0, dust=0.0),
        "ink": Role((0.012, 0.01, 0.012), wash=0.0, **plain),
        "gold": Role((0.66, 0.44, 0.13), edge=1.2, wash=0.7, dust=0.0, mottle=0.5),
        "wire": Role((0.09, 0.075, 0.06), wash=0.2, **plain),
        "boot": Role((0.035, 0.026, 0.022), edge=1.0, dust=0.3),
        "polish": Role((0.018, 0.018, 0.02), edge=1.0, dust=0.0, mottle=0.4),
        "glove": Role((0.05, 0.036, 0.028), edge=0.8, dust=0.0),
        "shirt": Role((0.66, 0.63, 0.56), edge=0.2, wash=0.8, dust=0.0, mottle=0.4),
        "tie": Role((0.03, 0.028, 0.034), edge=0.3, wash=0.7, dust=0.0),
        "strap": Role((0.17, 0.088, 0.042), edge=1.0, wash=0.8, dust=0.1),
        "lens": Role((0.3, 0.52, 0.64), edge=0.5, wash=0.2, dust=0.0),
        "glare": Role((0.035, 0.075, 0.09), edge=1.0, wash=0.2, dust=0.0),
        "shade": Role((0.05, 0.22, 0.12), edge=0.7, wash=0.5, dust=0.0),
        "ember": Role((1.0, 0.36, 0.06), edge=0.0, wash=0.0, dust=0.0),
        "ribbon": Role((0.45, 0.04, 0.04), edge=0.4, wash=0.7, dust=0.0),
        "ribbon_blue": Role((0.05, 0.1, 0.32), edge=0.4, wash=0.7, dust=0.0),
        "cover_red": Role((0.28, 0.035, 0.03), edge=1.2, dust=0.0),
        "cover_green": Role((0.04, 0.14, 0.06), edge=1.2, dust=0.0),
        "olive": Role((0.11, 0.14, 0.06), edge=1.2, dust=0.1),
    }


def tones_of(lk: Look) -> dict[str, tuple[float, float, float]]:
    """What a face is tinted with: multipliers of its own skin, and the colour of its eyes."""
    skin, hair = _paints(lk)
    deep = lk.skin == "dark"

    def against(colour, amount):
        return tuple((s + (c - s) * amount) / s for s, c in zip(skin, colour))

    lip = (0.9, 0.55, 0.6) if deep else (0.84, 0.44, 0.46)
    if not lk.woman:
        lip = (0.86, 0.68, 0.7) if deep else (0.85, 0.62, 0.62)
    brow = _times(hair, (0.6, 0.55, 0.52)) if lk.age != "old" else _times(hair, (0.8, 0.8, 0.8))
    return {
        "warm": (1.0, 0.74, 0.7),
        "shade": (0.76, 0.66, 0.66),
        "lip": lip,
        "lid": (0.68, 0.5, 0.5),
        "freckle": (0.72, 0.5, 0.4),
        "stubble": against(_times(hair, (0.9, 0.95, 1.1)), 0.7),
        "brow": against(brow, 0.92),
        "scar": (0.98, 0.62, 0.58),
        "iris": IRISES[lk.iris],
    }


def pivots(b: Body) -> dict[str, tuple[float, float, float]]:
    return {
        "hips": (0, 0, b.hip),
        "torso": (0, 0, b.hip + 0.04),
        "head": (0, 0, b.neck - 0.012),
        "arm_l": (-b.shoulder_x, 0, b.shoulder),
        "fore_l": (-b.shoulder_x - 0.01, -0.003, b.elbow),
        "arm_r": (b.shoulder_x, 0, b.shoulder),
        "fore_r": (b.shoulder_x + 0.01, -0.003, b.elbow),
        "prop": (b.shoulder_x + 0.012, 0.006, b.wrist - 0.034),
        "leg_l": (-b.leg_x, 0, b.hip),
        "shin_l": (-b.leg_x, 0, b.knee),
        "leg_r": (b.leg_x, 0, b.hip),
        "shin_r": (b.leg_x, 0, b.knee),
    }


def build_figure(k: Kit, lk: Look) -> None:
    from . import props, uniform
    from .face import Face
    from .hair import Hair

    k.cull = False
    # Round forms are few-sided here; a wider angle keeps them soft and leaves boxes hard.
    k.smooth_angle = 62.0
    b = body_of(lk)
    uniform.build(k, b, lk)
    props.build_prop(k, lk.prop, Vector(pivots(b)["prop"]))
    face = Face(k, lk, (0.0, 0.007, b.head_z), b.head_unit)
    Hair(face).build()
    face.beard()
    face.build(tones_of(lk))


def builder(lk: Look):
    """A general module's `build`."""
    return lambda k: build_figure(k, lk)


def rigger(lk: Look):
    """A general module's `rig`: the skeleton, at this general's own joints."""
    return lambda low: _rig(low, body_of(lk))


def _armature(low: bpy.types.Object, b: Body) -> bpy.types.Object:
    data = bpy.data.armatures.new(f"{low.name}_rig")
    rig = bpy.data.objects.new("rig", data)
    bpy.context.scene.collection.objects.link(rig)
    for obj in bpy.data.objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    places = pivots(b)
    made = {}
    for name, parent in BONES.items():
        bone = data.edit_bones.new(name)
        head = Vector(places[name])
        bone.head = head
        bone.tail = head + Vector((0, 0, 0.04))
        bone.roll = 0.0
        if parent:
            bone.parent = made[parent]
        made[name] = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    for pose_bone in rig.pose.bones:
        pose_bone.rotation_mode = "XYZ"
    return rig


def _rig(low: bpy.types.Object, b: Body) -> None:
    rig = _armature(low, b)
    low.parent = rig
    modifier = low.modifiers.new("rig", "ARMATURE")
    modifier.object = rig
    for obj in bpy.data.objects:
        obj.select_set(False)
    rig.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = rig
