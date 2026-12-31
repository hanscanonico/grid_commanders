class_name TitleDiorama
extends Node3D
## The table behind the title screen: a board set out mid-battle under the match's
## own light, water and weather, and a lens that wanders over it, cutting from shot
## to shot. Scenery: no match runs on it and nothing on it is a rule's answer.
##
## Stood only where the renderer has the look (`RenderTier.cinematic`) and the
## player's board is the 3D one; everywhere else `MenuMotion` drifts its flat map.

## How far down the picture is on its way through a cut: 0 clear, 1 black.
signal dipped(dark: float)

const BOARD_PATH := "res://maps/title/title_board.txt"
## Opens a capture this many seconds in, so any shot can be photographed.
const AT_ARG := "--title-at"
const SHOT_SECONDS := 11.0
## How long a cut takes to dip to black and back.
const DIP_SECONDS := 0.55
const FOV_DEG := 28.0
const OPENINGS: Array[StringName] = [BoardMood3D.GOLDEN, BoardMood3D.DAWN, BoardMood3D.DUSK]
## A flight crossing the table, over and over: where from, where to, how long.
const FLIGHT_FROM := Vector3(-14.0, 3.0, 15.0)
const FLIGHT_TO := Vector3(38.0, 3.4, -3.0)
const FLIGHT_SECONDS := 17.0
const WINGMEN: Array[Vector3] = [Vector3.ZERO, Vector3(-1.1, -0.1, 0.95), Vector3(-1.1, 0.1, -0.95)]
const FLIGHT_SCALE := 1.15
## Hulls burnt out between the lines before the curtain went up.
const WRECKS: Array[Vector2] = [Vector2(12.45, 5.4), Vector2(14.6, 5.9)]

## Each shot's first pose and its last: subject on the ground, reach, yaw and pitch
## in degrees. The menu stands on the left, so every subject is framed right of it.
const SHOTS: Array[Array] = [
	[Vector3(9.8, 0.2, 7.4), 9.5, 24.0, 16.0, Vector3(10.6, 0.2, 6.8), 7.6, 8.0, 13.0],
	[Vector3(17.0, 0.0, 11.2), 9.0, -34.0, 15.0, Vector3(17.4, 0.0, 11.6), 7.4, -14.0, 19.0],
	[Vector3(3.0, 0.3, 8.2), 9.5, 38.0, 20.0, Vector3(1.8, 0.4, 7.9), 7.6, 58.0, 15.0],
	[Vector3(10.5, 0.0, 8.0), 31.0, 18.0, 34.0, Vector3(10.5, 0.0, 8.0), 27.0, -4.0, 29.0],
	[Vector3(11.4, 0.2, 4.4), 8.2, 160.0, 15.0, Vector3(11.0, 0.2, 5.4), 7.4, 184.0, 14.0],
]

var _map: MapData
var _lens := Camera3D.new()
var _atmosphere := BoardAtmosphere3D.new()
var _world := WorldEnvironment.new()
var _fx := CutinFx3D.new()
var _flight: Array[Node3D] = []
var _afloat: Array[Node3D] = []
var _aloft: Array[Node3D] = []
var _clock := 0.0
var _moving := true


static func wanted() -> bool:
	return RenderTier.cinematic() and PaintedArt.on() and Settings.board_3d


func _ready() -> void:
	name = "TitleDiorama"
	_map = MapData.load_from_file(BOARD_PATH, TerrainDB.load_default())
	PaintedModels3D.keep_shaders()
	PaintedBoard3D.dress(self, _map, null, null)
	WarTable3D.lay(self, Vector2(_map.size()))
	_lens.fov = FOV_DEG
	_lens.near = 0.05
	_lens.far = 260.0
	add_child(_lens)
	_lens.make_current()
	add_child(_atmosphere)
	_world.environment = _atmosphere.environment
	add_child(_world)
	add_child(_fx)
	_stand_properties()
	_stand_units()
	_atmosphere.ambience.map = _map
	_atmosphere.set_mood(_opening())
	_atmosphere.show_on(get_viewport(), _lens, true)
	Settings.graphics_changed.connect(
		func() -> void: _atmosphere.apply_tier(get_viewport(), Settings.graphics)
	)
	_clock = CmdArgs.value(CmdArgs.user(), AT_ARG).to_float()
	_frame(0.0)


func _exit_tree() -> void:
	BoardAtmosphere3D.stand_down(get_viewport())


func _process(delta: float) -> void:
	if _moving:
		_clock += delta
	_frame(delta)


## Holds the lens and everything on the table where they stand, or lets them go.
func set_moving(moving: bool) -> void:
	_moving = moving


func _dip() -> float:
	var at := fposmod(_clock, SHOT_SECONDS)
	var edge := minf(at, SHOT_SECONDS - at)
	return 0.0 if _clock < DIP_SECONDS else 1.0 - smoothstep(0.0, DIP_SECONDS, edge)


func _frame(delta: float) -> void:
	var shot: Array = SHOTS[int(_clock / SHOT_SECONDS) % SHOTS.size()]
	var along := fposmod(_clock, SHOT_SECONDS) / SHOT_SECONDS
	var pose := _pose_of(shot, 0).toward(_pose_of(shot, 4), along)
	_lens.look_at_from_position(pose.eye(), pose.target, Vector3.UP)
	_atmosphere.advance(delta, _lens, pose.reach, 1.35)
	_fly()
	for i in _afloat.size():
		_afloat[i].rotation.x = deg_to_rad(2.4) * sin(_clock * 1.3 + i * 1.9)
	for i in _aloft.size():
		UnitModels3D.turn_rotors(_aloft[i], _clock * UnitMirror3D.ROTOR_SPIN + i)
	_burn(pose.eye())
	dipped.emit(_dip())


func _fly() -> void:
	var along := fposmod(_clock / FLIGHT_SECONDS + 0.12, 1.0)
	var heading := (FLIGHT_TO - FLIGHT_FROM).normalized()
	var yaw := atan2(-heading.z, heading.x)
	for i in _flight.size():
		var station := WINGMEN[i].rotated(Vector3.UP, yaw)
		var bob := Vector3.UP * 0.08 * sin(_clock * 1.1 + i * 2.0)
		_flight[i].position = FLIGHT_FROM.lerp(FLIGHT_TO, along) + station + bob
		_flight[i].rotation = Vector3(0.12 * sin(_clock * 0.7 + i), yaw, 0.0)


func _burn(eye: Vector3) -> void:
	_fx.begin(eye, _clock)
	var hulls: Array[Vector4] = []
	for spot in WRECKS:
		hulls.append(Vector4(spot.x, 0.2, spot.y, 1.0))
	CombatVolley3D.draw_wrecks(_fx, hulls, _clock)
	_fx.commit()


static func _pose_of(shot: Array, from: int) -> CinemaPose3D:
	return CinemaPose3D.new(
		shot[from], shot[from + 1], deg_to_rad(shot[from + 2]), deg_to_rad(shot[from + 3])
	)


static func _opening() -> StringName:
	var asked := StringName(CmdArgs.value(CmdArgs.user(), BoardAtmosphere3D.MOOD_ARG))
	return asked if BoardMood3D.known(asked) else OPENINGS.pick_random()


# --- setting the table -------------------------------------------------------


func _stand_properties() -> void:
	var owners := _map.initial_owners()
	for cell in _map.property_cells():
		var held := owners.has(cell)
		var row := UiTheme.menu_identity().atlas_row(owners[cell]) if held else 0
		var building := PropertyModels3D.build(
			_map.terrain_at(cell).id, Board3D.property_theme(row)
		)
		var centre := BoardSpace3D.cell_centre(cell)
		building.position = Vector3(centre.x, BoardSpace3D.LAND_TOP, centre.y)
		add_child(building)
		_atmosphere.lamps.hold(cell, held)


func _stand_units() -> void:
	var units := UnitDB.load_default()
	for entry: Dictionary in _map.starting_units:
		var type := units.by_symbol(entry["symbol"])
		var model := _model(type, entry["team"])
		var plane := BoardSpace3D.cell_centre(entry["cell"])
		var airborne := type.domain == UnitType.AIR
		var height := (
			BoardSpace3D.fly_at(_map, plane) if airborne else BoardSpace3D.stand_at(_map, plane)
		)
		model.position = Vector3(plane.x, height, plane.y)
		model.rotation.y = _facing(entry["team"], plane)
		if type.domain == UnitType.SEA:
			_afloat.append(model)
		elif airborne:
			_aloft.append(model)
	for _wing in WINGMEN:
		var fighter := _model(units.by_id(&"fighter"), GameState.TEAMS[0])
		fighter.scale = Vector3.ONE * FLIGHT_SCALE
		_flight.append(fighter)
	for i in WRECKS.size():
		var hull := _model(units.by_id(&"tank"), GameState.TEAMS[1])
		hull.position = Vector3(WRECKS[i].x, -0.02, WRECKS[i].y)
		hull.rotation = Vector3(0.1, 2.4 + i * 1.7, 0.08)
		for skin in ModelSkin3D.materials_of(hull):
			ModelSkin3D.paint(skin, StageSquad3D.BURNT)


func _model(type: UnitType, team: int) -> Node3D:
	var row := UiTheme.menu_identity().atlas_row(team)
	var model := UnitModels3D.build(type.id, SideIdentity.theme_for_row(row))
	add_child(model)
	return model


## Every unit turned to the line between the armies, a little off true.
func _facing(team: int, plane: Vector2) -> float:
	var toward := Vector2(12.5, 5.0 if team == GameState.TEAMS[0] else 8.0) - plane
	var wander := 0.3 * sin(plane.x * 12.9 + plane.y * 7.7)
	return atan2(-toward.y, toward.x) + wander
