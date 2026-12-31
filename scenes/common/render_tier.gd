class_name RenderTier
extends RefCounted
## How much of the desktop renderer a frame spends: the Graphics setting's ladder
## and the one answer to whether the cinematic look is there to spend on at all.
##
## Forward+ is the desktop build's renderer. The browser, a phone and the stream
## draw with the compatibility renderer, which has none of the effects a tier
## turns on, so there every tier is the look that renderer has always drawn.

const LOW := &"low"
const MEDIUM := &"medium"
const HIGH := &"high"
const ULTRA := &"ultra"
const IDS: Array[StringName] = [LOW, MEDIUM, HIGH, ULTRA]
const LABELS: Dictionary[StringName, String] = {
	LOW: "Low", MEDIUM: "Medium", HIGH: "High", ULTRA: "Ultra"
}
const DEFAULT := HIGH
const FORWARD_PLUS := "forward_plus"

static var _forward := -1


## Whether this process draws with Forward+. A headless run draws nothing.
static func cinematic() -> bool:
	if _forward < 0:
		var drawn := DisplayServer.get_name() != "headless"
		var method := RenderingServer.get_current_rendering_method()
		_forward = 1 if drawn and method == FORWARD_PLUS else 0
	return _forward == 1


static func label(id: StringName) -> String:
	return LABELS.get(id, LABELS[DEFAULT])


## `id`, or the default for a name no tier answers to.
static func known(id: StringName) -> StringName:
	return id if id in IDS else DEFAULT


## The tier `step` places along the ladder from `id`, wrapping.
static func stepped(id: StringName, step: int) -> StringName:
	return IDS[wrapi(IDS.find(known(id)) + step, 0, IDS.size())]


## Whether `id` is `wanted` or better.
static func at_least(id: StringName, wanted: StringName) -> bool:
	return IDS.find(known(id)) >= IDS.find(wanted)
