"""Lyra Quill: a platinum bob, round glasses and her book."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "pale platinum bob glasses none none mandarin placket book",
    woman=True,
    mood="calm",
    iris="grey",
    jaw="lean",
    build=0.92,
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
