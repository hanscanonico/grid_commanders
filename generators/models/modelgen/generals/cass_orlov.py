"""Cass Orlov: buzzed and scarred, stubble and a cigar."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "light brown buzz scar none stubble v crossbelt cigar",
    mood="calm",
    iris="grey",
    jaw="square",
    scar_side=-1.0,
    build=1.04,
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
