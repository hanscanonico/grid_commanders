"""Ines Calder: a bun over a green eyeshade, glasses and the ledger."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "dark black bun glasses visor none mandarin mapcase ledger", woman=True, mood="smirk", iris="dark", jaw="soft"
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
