"""Nia Rowan: a brown braid, a headband and a monocle."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "tan brown braid headband none none v pouch monocle", woman=True, mood="smile", iris="green", boots="leather"
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
