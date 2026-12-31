class_name PaintedFigure3D
extends RefCounted
## Where a painted general's landmarks are, in the actor's own space:
## `generators/models/modelgen/figure.py`'s `Body`, which no general's build moves.
## The code figure's are `CommanderFigure3D`'s. An officer here stands five and a
## half heads tall, so a face is a smaller part of them than a code figure's is.

const HEIGHT := 0.735
## The head bone's joint, and how far over it the hair's top, the eyes and the chin are.
const HEAD_PIVOT_Y := 0.573
const HEAD_TOP := HEIGHT - HEAD_PIVOT_Y
const EYE_Y := 0.078
const CHIN_Y := 0.585
