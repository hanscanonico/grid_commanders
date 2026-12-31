class_name CutinStage3D
extends Node3D
## The set the 3D cut-ins are played on: its own lens, sky, lights and ground,
## stood far off the board in the same world, so it renders through the window's
## own viewport at full resolution — a SubViewport would be the 640x360 canvas,
## pixelated.
##
## A director dresses it per cut-in (`plot`, `squad`, `dress`), frames it every
## frame (`frame`), takes the lens with `enter` and hands it back to the board
## with `leave`; `clear` strips the last cut-in's dressing. It decides nothing:
## what stands on it and when is the director's, off its own clock.
##
## Built by `Board3D` on the first 3D cut-in and freed with it.

## Where the set stands: far enough off the board that neither lens can see
## the other's world past its far plane.
const ORIGIN := Vector3(0.0, 0.0, -400.0)
const FOV_DEG := 34.0
const WATER_SHADER := preload("res://scenes/board3d/cutin/stage_water_3d.gdshader")
const FAR := 400.0
const KEY_COLOUR := Color("#fff0dc")
const FILL_COLOUR := Color("#b9cdf0")
const AMBIENT := Color("#c2d0e6")
## How far the stage's lens throws its background out of focus, against the board's.
const LENS_SHALLOW := 1.2
## The haze that parts the squads from the hills, over whatever the mood brings.
const STAGE_HAZE := 0.0032
## The stage's sun stands where the shots want it, never behind them, but as low as
## the board's.
const KEY_YAW := -32.0

## True while a 3D cut-in is playing, from its first frame to its last — the
## board holds `V`, `C` and `B` under it, as it does under a story scene.
var rolling := false
## True while the stage has the lens.
var on_air := false
var camera: Camera3D

## The mood the board is in, worn here too: set before a cut-in is dressed.
var mood: BoardMood3D:
	set(value):
		mood = value
		_wear_mood()

var _board_lens: Camera3D
var _board_sun: DirectionalLight3D
var _hud: CanvasLayer
var _hud_was_visible := true
var _db: TerrainDB
var _materials: Array[Material] = []
var _dressing: Node3D
var _water: ShaderMaterial
var _kept: Array[Material] = []
var _key: DirectionalLight3D
var _fill: DirectionalLight3D
## Under Forward+: the open sky, the lens, the rain, and each plot's own water.
var _sky: ShaderMaterial
var _glass: CameraAttributesPractical
var _rain: RainVeil3D
var _pools: Array[ShaderMaterial] = []


## `board_lens` gets the lens back on `leave`; the board's own sun is put out
## while the stage has the lens, which lights itself; `hud` goes off the screen
## with it. `ground` holds the board's land material; the stage's water is its
## own, calmer and run off the cut-in's clock (`set_clock`).
func setup(
	board_lens: Camera3D,
	board_sun: DirectionalLight3D,
	hud: CanvasLayer,
	db: TerrainDB,
	ground: Array[Material]
) -> void:
	_board_lens = board_lens
	_board_sun = board_sun
	_hud = hud
	_db = db
	_water = ShaderMaterial.new()
	_water.shader = WATER_SHADER
	_materials = [ground[0], _water]
	name = "CutinStage3D"
	position = ORIGIN
	visible = false
	camera = Camera3D.new()
	camera.fov = FOV_DEG
	camera.near = 0.1
	camera.far = FAR
	camera.environment = _environment()
	add_child(camera)
	add_child(StageBackdrop3D.build())
	_add_lights()
	if RenderTier.cinematic():
		_glass = CameraAttributesPractical.new()
		camera.attributes = _glass
		_rain = RainVeil3D.new()
		add_child(_rain)
		Settings.graphics_changed.connect(_wear_tier)
		_wear_tier()
	_keep_shaders()
	_dressing = Node3D.new()
	_dressing.name = "Dressing"
	add_child(_dressing)


## Takes the lens and the screen. Safe to call every frame.
func enter() -> void:
	if on_air:
		return
	on_air = true
	visible = true
	camera.current = true
	_board_sun.visible = false
	_hud_was_visible = _hud.visible
	_hud.visible = false


## Hands the lens and the screen back to the board. Safe to call every frame.
func leave() -> void:
	if not on_air:
		return
	on_air = false
	visible = false
	_board_sun.visible = true
	_hud.visible = _hud_was_visible
	_board_lens.current = true


## Moves the water's swell to `t` on the playing cut-in's clock, so a posed
## still over the sea is the same still every run.
func set_clock(t: float) -> void:
	_water.set_shader_parameter(&"clock", t)
	for pool in _pools:
		pool.set_shader_parameter(&"clock", t)


## Frees everything the last cut-in stood on the stage.
func clear() -> void:
	_pools.clear()
	for child in _dressing.get_children():
		_dressing.remove_child(child)
		child.queue_free()


## Stands one side's ground: `terrain` the cell's, `ground` what the squad
## stands on, `owner` a property's theme, `side` -1 left of the seam or +1 right.
func plot(
	terrain: TerrainType, ground: TerrainType, owner: CommanderVisuals.FactionTheme, side: int
) -> StagePlot3D:
	var built := StagePlot3D.new()
	_dressing.add_child(built)
	built.setup(terrain, ground, owner, _db, side, _materials)
	if built.water != null:
		_pools.append(built.water)
	return built


## Stands a squad of `posted` figures of `type` on `on`, `standing` of which
## survive.
func squad(
	type: UnitType,
	theme: CommanderVisuals.FactionTheme,
	posted: int,
	standing: int,
	on: StagePlot3D
) -> StageSquad3D:
	var built := StageSquad3D.new()
	_dressing.add_child(built)
	built.setup(type, theme, posted, standing, on)
	return built


## Adds anything else a director stands on the stage for one cut-in (its
## effects), freed with the rest by `clear`.
func dress(node: Node3D) -> void:
	_dressing.add_child(node)


## Stands the lens at `eye` looking at `target`, both in the stage's frame.
func frame(eye: Vector3, target: Vector3) -> void:
	if eye.is_equal_approx(target):
		return
	camera.look_at_from_position(to_global(eye), to_global(target), Vector3.UP)
	if _glass != null:
		BoardAtmosphere3D.focus(_glass, eye.distance_to(target), LENS_SHALLOW)
		_rain.follow(camera, eye.distance_to(target))


## A stage point on the screen, for a label pinned over it.
func screen_of(point: Vector3) -> Vector2:
	return camera.unproject_position(to_global(point))


## Whether a stage point is in front of the lens at all.
func sees(point: Vector3) -> bool:
	return not camera.is_position_behind(to_global(point))


## The board's light on the stage: its sun's height and colour, its sky, its rain.
func _wear_mood() -> void:
	if mood == null or not RenderTier.cinematic():
		return
	_key.light_color = mood.sun_colour
	_key.light_energy = mood.sun_energy * 1.1
	_key.rotation_degrees = Vector3(mood.sun_angle.x * 0.8, KEY_YAW, 0.0)
	_fill.light_color = mood.sky_top.lerp(Color.WHITE, 0.5)
	_fill.light_energy = 0.16
	BoardAtmosphere3D.paint_sky(_sky, mood)
	BoardAtmosphere3D.light_environment(camera.environment, mood)
	camera.environment.fog_enabled = true
	camera.environment.fog_density = STAGE_HAZE + mood.haze
	_rain.strength = mood.rain


func _wear_tier() -> void:
	CinematicQuality.dress(camera.environment, Settings.graphics)


func _environment() -> Environment:
	if RenderTier.cinematic():
		_sky = ShaderMaterial.new()
		_sky.shader = BoardAtmosphere3D.SKY
		_sky.set_shader_parameter(&"indoors", false)
		return BoardAtmosphere3D.make_environment(_sky)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = StageBackdrop3D.HORIZON
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = AMBIENT
	env.ambient_light_energy = 0.3
	env.fog_enabled = true
	env.fog_light_color = StageBackdrop3D.HORIZON
	env.fog_density = 0.0045
	env.fog_sky_affect = 0.0
	return env


## Holds one of each kind of material a cut-in builds and frees with its
## dressing. Godot drops a material's shader with the last material using it, so
## without these every play would build them again, each a stalled frame on the
## web — and the warm-up's work would be gone before the first play.
func _keep_shaders() -> void:
	var fading := MeshKit.flashable(MeshKit.vertex_material(), Color.BLACK)
	fading.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_kept = [
		MeshKit.flashable(MeshKit.vertex_material(), Color.BLACK),
		fading,
		CaptureRig3D.flag_material(),
		CutinFx3D.glow_material(),
	]
	# A material builds its shader only once asked for its RID, which a mesh
	# normally does; never asked, it would hold nothing.
	for material in _kept:
		material.get_rid()


## A warm key from the lens's front left, casting, and a cool fill from behind
## the stage so the far side of a hull is not black.
func _add_lights() -> void:
	var key := DirectionalLight3D.new()
	key.name = "Key"
	key.rotation_degrees = Vector3(-42.0, -32.0, 0.0)
	key.light_color = KEY_COLOUR
	key.light_energy = 0.78
	key.shadow_enabled = true
	add_child(key)
	_key = key
	if RenderTier.cinematic():
		key.light_angular_distance = 0.8
		key.directional_shadow_max_distance = 45.0
		key.shadow_normal_bias = 1.2
	var fill := DirectionalLight3D.new()
	fill.name = "Fill"
	fill.rotation_degrees = Vector3(-28.0, 150.0, 0.0)
	fill.light_color = FILL_COLOUR
	fill.light_energy = 0.22
	add_child(fill)
	_fill = fill
