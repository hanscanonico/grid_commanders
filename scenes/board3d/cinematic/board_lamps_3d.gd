class_name BoardLamps3D
extends Node3D
## The lights that come up on the board as the day goes down: a warm lamp in the
## yard of every property somebody holds. A neutral property stays dark, so at dusk
## whose ground is whose reads by its lights. `strength` follows the mood.

const HEIGHT := 0.42
const REACH := 1.5
const ENERGY := 0.5
const WARM := Color("#ffb060")

var strength := 0.0:
	set(value):
		strength = value
		for lamp: OmniLight3D in _lamps.values():
			_light(lamp)

var _lamps: Dictionary[Vector2i, OmniLight3D] = {}


## Hangs the lamp of the property on `cell`, or takes it down with its owner.
func hold(cell: Vector2i, owned: bool) -> void:
	if owned == _lamps.has(cell):
		return
	if not owned:
		_lamps[cell].queue_free()
		_lamps.erase(cell)
		return
	var lamp := OmniLight3D.new()
	var centre := BoardSpace3D.cell_centre(cell)
	lamp.position = Vector3(centre.x, HEIGHT, centre.y + 0.34)
	lamp.omni_range = REACH
	lamp.omni_attenuation = 1.4
	lamp.light_color = WARM
	lamp.light_specular = 0.3
	add_child(lamp)
	_lamps[cell] = lamp
	_light(lamp)


func _light(lamp: OmniLight3D) -> void:
	lamp.light_energy = ENERGY * strength
	lamp.visible = strength > 0.02
