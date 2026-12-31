"""Mara Voss: a tight black bun, a bandolier and a scowl."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "medium black bun none none none v bandolier baton",
    woman=True,
    mood="scowl",
    iris="dark",
    jaw="lean",
    gloves=True,
    build=0.94,
    mantle="cape",
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
