"""Ivar Thorne: long hair, a beard, a scar and an axe."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "light darkbrown long scar none beard v sash axe",
    mood="scowl",
    iris="brown",
    jaw="square",
    build=1.1,
    boots="leather",
    mantle="fur",
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
