"""Halden Marr: an old sailor's grey curls and beard, epaulettes and an anchor."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "tan grey curly none none beard double epaulette anchor",
    age="old",
    mood="calm",
    iris="blue",
    jaw="soft",
    build=1.12,
    mantle="cape",
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
