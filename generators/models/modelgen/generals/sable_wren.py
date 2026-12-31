"""Sable Wren: the hood, a scarf and a dagger; nothing given away."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "pale black hood hood none none v scarf dagger",
    woman=True,
    age="young",
    mood="calm",
    iris="dark",
    jaw="heart",
    gloves=True,
    build=0.9,
    mantle="cape",
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
