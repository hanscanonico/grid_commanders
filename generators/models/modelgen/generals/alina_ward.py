"""Alina Ward: long auburn hair, a sash and a sabre."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "light auburn long none none none v sash sabre", woman=True, age="young", mood="smile", iris="blue", gloves=True
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
