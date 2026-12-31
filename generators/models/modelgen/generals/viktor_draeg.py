"""Viktor Draeg: bald, one eye, a grey mustache and a medal."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "light grey bald eyepatch none mustache v boards medal",
    age="old",
    mood="scowl",
    iris="ice",
    jaw="square",
    gloves=True,
    build=1.1,
    mantle="cape",
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
