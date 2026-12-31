"""Dane Ferrow: a field cap, a scar, stubble and a purse of coins."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "dark black buzz fieldcap scar stubble mandarin plain coins",
    mood="scowl",
    iris="dark",
    jaw="square",
    build=1.1,
    scar_side=-1.0,
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
