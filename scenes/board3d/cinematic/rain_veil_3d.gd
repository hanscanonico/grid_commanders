class_name RainVeil3D
extends GPUParticles3D
## Rain over whatever the lens frames: streaks falling through a box that travels
## with it, thinned by `strength`. The wet ground, its puddles and its rings are
## the ground's own shaders'.

const DROPS := 2600
const FALL := 15.0

var strength := 0.0:
	set(value):
		strength = value
		amount_ratio = clampf(value, 0.0, 1.0)
		emitting = value > 0.02
		visible = emitting


func _init() -> void:
	name = "RainVeil3D"
	amount = DROPS
	lifetime = 0.9
	preprocess = 0.9
	local_coords = false
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	transform_align = GPUParticles3D.TRANSFORM_ALIGN_Y_TO_VELOCITY
	var drift := ParticleProcessMaterial.new()
	drift.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	drift.direction = Vector3(0.18, -1.0, 0.05)
	drift.spread = 1.5
	drift.initial_velocity_min = FALL * 0.85
	drift.initial_velocity_max = FALL * 1.15
	drift.gravity = Vector3.ZERO
	process_material = drift
	var streak := QuadMesh.new()
	streak.size = Vector2(0.008, 0.42)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = Color(0.78, 0.86, 0.95, 0.24)
	material.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	streak.material = material
	draw_pass_1 = streak
	strength = 0.0


## Keeps the box over what a lens `reach` from its subject looks at.
func follow(lens: Camera3D, reach: float) -> void:
	if not emitting:
		return
	var span := maxf(reach * 0.75, 6.0)
	var box := process_material as ParticleProcessMaterial
	box.emission_box_extents = Vector3(span, 0.5, span)
	var subject := lens.global_position - lens.global_basis.z * reach
	global_position = Vector3(subject.x, 11.0, subject.z)
	visibility_aabb = AABB(
		Vector3(-span * 1.5, -14.0, -span * 1.5), Vector3(span * 3.0, 16.0, span * 3.0)
	)
