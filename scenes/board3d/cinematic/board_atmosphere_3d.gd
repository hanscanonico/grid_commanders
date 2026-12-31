class_name BoardAtmosphere3D
extends Node3D
## The Forward+ look around the 3D board: the sun, the sky its water mirrors, the
## environment's effects, the lens, and the weather. `Board3D` stands one up when
## `RenderTier.cinematic()` says the renderer has the effects, and keeps its plain
## sun and flat fill everywhere else.
##
## It reads the match for one thing, the day, and only to choose the light.

const SKY := preload("res://scenes/board3d/cinematic/board_sky_3d.gdshader")
const GRADE := preload("res://scenes/board3d/cinematic/cinema_grade_3d.gdshader")
## Under the HUD's layers and over the 3D frame.
const GRADE_LAYER := -1
## How long a change of weather takes to roll over the board, in seconds.
const CHANGE_SECONDS := 6.0
## The sharp band of the tilt-shift lens, in shares of the lens's reach.
const FOCUS_FAR := 1.3
const FOCUS_NEAR := 0.62
## A storm's lightning: seconds between strikes, how long one lights the board for,
## how much it adds to the sun, and how long its thunder takes to arrive.
const STRIKE_EVERY := Vector2(11.0, 28.0)
const STRIKE_SECONDS := 0.42
const STRIKE_GAIN := 0.9
const THUNDER_AFTER := Vector2(0.7, 2.4)
const MOOD_ARG := "--mood"
## The shader globals the ground, the water and the grass read.
const GLOBALS: Dictionary[StringName, StringName] = {
	&"mood_wind": &"wind",
	&"mood_wet": &"wet",
	&"mood_cloud_shadow": &"cloud_shadow",
	&"mood_cloud_cover": &"cloud_cover",
	&"mood_lamps": &"lamps",
}

var sun: DirectionalLight3D
var environment: Environment
var mood := BoardMood3D.new()
var lamps := BoardLamps3D.new()
var ambience := BoardAmbience.new()

var _sky: ShaderMaterial
var _lens := CameraAttributesPractical.new()
var _grade: CanvasLayer
var _rain: RainVeil3D
var _from: BoardMood3D
var _to: BoardMood3D
var _change := 1.0
var _next_strike := STRIKE_EVERY.x
var _since_strike := INF
var _thunder_in := INF


func _init() -> void:
	name = "BoardAtmosphere3D"
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.9
	sun.light_specular = 0.6
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 1.1
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 70.0
	add_child(sun)
	_sky = ShaderMaterial.new()
	_sky.shader = SKY
	environment = make_environment(_sky)
	_rain = RainVeil3D.new()
	add_child(_rain)
	add_child(lamps)
	add_child(ambience)


func _ready() -> void:
	_grade = CanvasLayer.new()
	_grade.layer = GRADE_LAYER
	var veil := ColorRect.new()
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var material := ShaderMaterial.new()
	material.shader = GRADE
	veil.material = material
	_grade.add_child(veil)
	add_child(_grade)


## Stands the look up on `viewport` and `lens`, or takes it down again.
func show_on(viewport: Viewport, lens: Camera3D, on: bool) -> void:
	_grade.visible = on
	lens.attributes = _lens if on else null
	apply_tier(viewport, Settings.graphics if on else RenderTier.LOW)
	if on:
		_apply(mood)
	else:
		ambience.hush()


## Puts a window back to what the flat screens draw with.
static func stand_down(viewport: Viewport) -> void:
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	viewport.scaling_3d_scale = 1.0


## Spends what `tier` allows. Safe to call on a running board: the Graphics row
## answers on the press.
func apply_tier(viewport: Viewport, tier: StringName) -> void:
	CinematicQuality.apply(viewport, tier)
	CinematicQuality.dress(environment, tier)
	sun.directional_shadow_max_distance = 90.0 if tier == RenderTier.ULTRA else 70.0


## Cuts to a mood: the board's opening, a capture, a title screen.
func set_mood(id: StringName) -> void:
	_change = 1.0
	_to = null
	_apply(BoardMood3D.of(id))


## Lets the weather roll over to `id` while the match goes on.
func change_to(id: StringName) -> void:
	if (_to.id if _to != null else mood.id) == id:
		return
	if BoardBeat.still():
		set_mood(id)
		return
	_from = mood
	_to = BoardMood3D.of(id)
	_change = 0.0


## The mood asked for on the command line, or the one `board` has on `day`.
static func mood_for(board: String, day: int) -> StringName:
	var asked := StringName(CmdArgs.value(CmdArgs.user(), MOOD_ARG))
	return asked if BoardMood3D.known(asked) else BoardMood3D.on_day(board, day)


## Moves the weather on and focuses the lens on what it frames, `reach` away.
## `shallow` is how much of the frame the tilt-shift throws out, 1 in play.
func advance(delta: float, lens: Camera3D, reach: float, shallow: float = 1.0) -> void:
	if _to != null:
		_change = minf(_change + delta / CHANGE_SECONDS, 1.0)
		_apply(_from.toward(_to, smoothstep(0.0, 1.0, _change)))
		if _change >= 1.0:
			_to = null
	_rain.follow(lens, reach)
	focus(_lens, reach, shallow)
	_storm(delta)
	ambience.advance(delta, mood, lens.global_position - lens.global_basis.z * reach, reach)


## Lightning over a full storm, its thunder a beat behind it. Two soft pulses rather
## than a strobe, and none on a still board, whose frames must repeat.
func _storm(delta: float) -> void:
	if mood.rain < 0.95 or BoardBeat.still():
		_since_strike = INF
		return
	_next_strike -= delta
	_since_strike += delta
	_thunder_in -= delta
	if _next_strike <= 0.0:
		_next_strike = randf_range(STRIKE_EVERY.x, STRIKE_EVERY.y)
		_since_strike = 0.0
		_thunder_in = randf_range(THUNDER_AFTER.x, THUNDER_AFTER.y)
	if _thunder_in <= 0.0:
		_thunder_in = INF
		ambience.clap()
	var lit := 0.0
	if _since_strike < STRIKE_SECONDS:
		var through := _since_strike / STRIKE_SECONDS
		lit = (1.0 - through) * (0.65 + 0.35 * cos(through * TAU * 2.0))
	sun.light_energy = mood.sun_energy * (1.0 + STRIKE_GAIN * lit)


## Throws everything past and before the band about `reach` out of focus.
static func focus(attributes: CameraAttributesPractical, reach: float, shallow: float) -> void:
	var soft := RenderTier.at_least(Settings.graphics, RenderTier.MEDIUM) and shallow > 0.0
	attributes.dof_blur_far_enabled = soft
	attributes.dof_blur_near_enabled = soft
	attributes.dof_blur_far_distance = reach * lerpf(FOCUS_FAR * 1.3, FOCUS_FAR, minf(shallow, 1.0))
	attributes.dof_blur_far_transition = reach * 0.9
	attributes.dof_blur_near_distance = reach * FOCUS_NEAR
	attributes.dof_blur_near_transition = reach * 0.3
	attributes.dof_blur_amount = 0.045 * shallow


func _apply(next: BoardMood3D) -> void:
	mood = next
	sun.rotation_degrees = Vector3(mood.sun_angle.x, mood.sun_angle.y, 0.0)
	sun.light_color = mood.sun_colour
	sun.light_energy = mood.sun_energy
	paint_sky(_sky, mood)
	light_environment(environment, mood)
	_rain.strength = mood.rain
	lamps.strength = mood.lamps
	for global: StringName in GLOBALS:
		RenderingServer.global_shader_parameter_set(global, mood.get(GLOBALS[global]))


static func paint_sky(sky: ShaderMaterial, mood_now: BoardMood3D) -> void:
	sky.set_shader_parameter(&"top", mood_now.sky_top)
	sky.set_shader_parameter(&"horizon", mood_now.sky_horizon)
	sky.set_shader_parameter(&"sun_colour", mood_now.sun_colour)


static func light_environment(env: Environment, mood_now: BoardMood3D) -> void:
	env.ambient_light_energy = mood_now.ambient
	env.tonemap_exposure = mood_now.exposure
	env.adjustment_saturation = mood_now.saturation
	env.fog_enabled = mood_now.haze > 0.0
	env.fog_light_color = mood_now.haze_colour
	env.fog_density = mood_now.haze


## Every setting the look has whatever the mood or the tier.
static func make_environment(sky_material: ShaderMaterial) -> Environment:
	var env := Environment.new()
	var sky := Sky.new()
	sky.sky_material = sky_material
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_white = 6.0
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.04
	return env
