"""Orin Flux: black spikes, a headset, a drone and a big grin."""

from .. import figure

TEXTURE, NORMAL_TEXTURE, CAGE, REACH, OVER = figure.BAKE
LOOK = figure.look(
    "medium black spiky headset none none mandarin lanyard drone", age="young", mood="beam", iris="cyan", build=0.94
)
ROLES = figure.looks_roles(LOOK)
rig = figure.rigger(LOOK)
build = figure.builder(LOOK)
