class_name EditorTable3D
extends TextureRect
## The draft on the war table: the board the editor paints, set out in the light
## and the models a match plays it in. `EditorBoard` lays this under its cursor in
## place of the flat miniature wherever the 3D board is the player's.
##
## It has a world and a viewport of its own, drawn at the window's own pixels since
## the page around it is laid out at a third of them. A building or a unit is swapped
## the moment it is painted. The ground is one mesh, too dear to cut again for every
## cell of a stroke, so it waits for the brush to rest and `pending` names the cells
## the board should mark until then.

## The table was dressed again or the lens moved: whatever is drawn over it is stale.
signal shifted

const PITCH_DEG := 60.0
const FOV_DEG := 28.0
## How much of the frame a board that fits it fills.
const FILL := 0.94
## How far from the middle of the frame the cursor walks before the lens follows.
const SLACK := 0.8
const GLIDE_RATE := 9.0
## How long the brush has rested when the ground is cut again.
const REST_SECONDS := 0.2

var _map: MapData
## The board the ground was last cut from.
var _laid: MapData
var _rested := 0.0
var _stage := SubViewport.new()
var _lens := Camera3D.new()
var _atmosphere := BoardAtmosphere3D.new()
var _ground: Node3D
## What stands on each cell, by the words that say what it is.
var _standing: Dictionary[String, Node3D] = {}
var _identity: SideIdentity
var _units: UnitDB
var _aim := Vector3.ZERO
var _aim_goal := Vector3.ZERO
var _reach := 0.0
var _reach_goal := 0.0


static func wanted() -> bool:
	return offered() and Settings.board_3d


## Whether this build has the look at all, and so a view to switch.
static func offered() -> bool:
	return RenderTier.cinematic() and PaintedArt.on()


func _init(identity: SideIdentity, units: UnitDB) -> void:
	_identity = identity
	_units = units
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	show_behind_parent = true
	_stage.own_world_3d = true
	_stage.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	_lens.fov = FOV_DEG
	_lens.near = 0.05
	_lens.far = 260.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	PaintedModels3D.keep_shaders()
	add_child(_stage)
	_stage.add_child(_lens)
	_lens.make_current()
	_stage.add_child(_atmosphere)
	var world := WorldEnvironment.new()
	world.environment = _atmosphere.environment
	_stage.add_child(world)
	_atmosphere.set_mood(BoardAtmosphere3D.mood_for("", 1))
	_atmosphere.show_on(_stage, _lens, true)
	Settings.graphics_changed.connect(_on_graphics_changed)
	texture = _stage.get_texture()


func _process(delta: float) -> void:
	if _map == null:
		return
	var pixels := Vector2i(size * get_viewport().get_screen_transform().get_scale())
	if pixels != _stage.size and pixels.x > 1 and pixels.y > 1:
		_stage.size = pixels
		shifted.emit()
	_rested += delta
	if _laid != _map and _rested >= REST_SECONDS:
		_lay_ground()
	_glide(delta)
	_atmosphere.advance(delta, _lens, _reach, 0.0)


## Shows `map`, whichever way it differs from the one on the table.
func show_draft(map: MapData) -> void:
	_map = map
	_atmosphere.ambience.map = map
	_rested = 0.0
	_stand_everything()
	if _laid == null or _laid.size() != map.size():
		_lay_ground()
	elif not _ground_differs():
		_laid = map


## Points the lens at the draft, `zoom` times closer than the whole of it, keeping
## `cursor` in the frame. `cut` lands it at once.
func frame(cursor: Vector2i, zoom: float, cut: bool) -> void:
	if _map == null or size.x < 1.0 or size.y < 1.0:
		return
	var cells := Vector2(_map.size())
	var aspect := size.x / size.y
	var whole := framing(cells, aspect)
	_reach_goal = whole.y / zoom
	_aim_goal = Vector3(cells.x / 2.0, 0.0, whole.x)
	if zoom > 1.0:
		var half_height := _reach_goal * tan(deg_to_rad(FOV_DEG) / 2.0)
		var spot := BoardSpace3D.cell_centre(cursor)
		var deep := half_height / sin(deg_to_rad(PITCH_DEG))
		_aim_goal.x = hold(_aim.x, spot.x, half_height * aspect, cells.x)
		_aim_goal.z = hold(_aim.z, spot.y, deep, cells.y)
	if cut or _reach == 0.0 or BoardBeat.still():
		_aim = _aim_goal
		_reach = _reach_goal
		_place()


## The cell under a point of this control, off the board when the ray misses it.
func cell_at(point: Vector2) -> Vector2i:
	if _map == null:
		return Vector2i(-1, -1)
	var at := point * _pixel_scale()
	return BoardSpace3D.pick_along(_map, _lens.project_ray_origin(at), _lens.project_ray_normal(at))


## A cell's four corners as this control draws them, clockwise from its north-west.
func outline(cell: Vector2i) -> PackedVector2Array:
	var points := PackedVector2Array()
	var top := BoardSpace3D.stand_top(_map.terrain_at(cell).id) + 0.02
	for corner: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.DOWN]:
		var at := Vector2(cell) + corner
		points.append(_lens.unproject_position(Vector3(at.x, top, at.y)) / _pixel_scale())
	return points


## The cells whose ground is painted but not cut yet.
func pending() -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	if _laid == _map or _laid == null or _laid.size() != _map.size():
		return cells
	for y in _map.height:
		for x in _map.width:
			var cell := Vector2i(x, y)
			if _laid.terrain_at(cell).id != _map.terrain_at(cell).id:
				cells.append(cell)
	return cells


## Where the lens aims down the board (x) and how far off it stands (y) for all of
## `cells` to fill a frame of `aspect`. The near edge looms, so the aim is not the
## middle of the board.
static func framing(cells: Vector2, aspect: float) -> Vector2:
	var aim := cells.y / 2.0
	var reach := maxf(cells.x, cells.y) * 2.0
	var half := tan(deg_to_rad(FOV_DEG) / 2.0)
	for _i in 24:
		var low := INF
		var high := -INF
		var wide := 0.0
		for corner: Vector2 in [Vector2.ZERO, Vector2(cells.x, 0), cells, Vector2(0, cells.y)]:
			var seen := seen_at(corner, Vector2(cells.x / 2.0, aim), reach, aspect)
			low = minf(low, seen.y)
			high = maxf(high, seen.y)
			wide = maxf(wide, absf(seen.x))
		aim -= (low + high) / 2.0 * reach * half / sin(deg_to_rad(PITCH_DEG))
		reach *= maxf(wide, (high - low) / 2.0) / FILL
	return Vector2(aim, reach)


## Where a point on the ground falls in the frame, each axis from -1 to 1 and up
## positive, for a lens `reach` off `aim`.
static func seen_at(ground: Vector2, aim: Vector2, reach: float, aspect: float) -> Vector2:
	var pitch := deg_to_rad(PITCH_DEG)
	var off := ground - aim
	var depth := reach - off.y * cos(pitch)
	var half := depth * tan(deg_to_rad(FOV_DEG) / 2.0)
	return Vector2(off.x / (half * aspect), -off.y * sin(pitch) / half)


## One axis of the aim: moved the least that keeps `focus` inside the slack, held in
## from the board's ends, and centred on a board the frame has room for.
static func hold(aim: float, focus: float, half: float, length: float) -> float:
	if length <= half * 2.0:
		return length / 2.0
	var kept := clampf(aim, focus - half * SLACK, focus + half * SLACK)
	return clampf(kept, half, length - half)


func _pixel_scale() -> Vector2:
	return Vector2(_stage.size) / size


func _glide(delta: float) -> void:
	if _aim.is_equal_approx(_aim_goal) and is_equal_approx(_reach, _reach_goal):
		return
	var share := 1.0 if BoardBeat.still() else 1.0 - exp(-GLIDE_RATE * delta)
	_aim = _aim.lerp(_aim_goal, share)
	_reach = lerpf(_reach, _reach_goal, share)
	if _aim.distance_to(_aim_goal) < 0.002 and absf(_reach - _reach_goal) < 0.002:
		_aim = _aim_goal
		_reach = _reach_goal
	_place()


func _place() -> void:
	var pitch := deg_to_rad(PITCH_DEG)
	var eye := _aim + Vector3(0.0, sin(pitch), cos(pitch)) * _reach
	_lens.look_at_from_position(eye, _aim, Vector3.UP)
	shifted.emit()


func _ground_differs() -> bool:
	return not pending().is_empty()


func _lay_ground() -> void:
	if _ground != null:
		_ground.free()
	_ground = Node3D.new()
	_stage.add_child(_ground)
	PaintedBoard3D.dress(_ground, _map, null, null, false)
	WarTable3D.lay(_ground, Vector2(_map.size()))
	_laid = _map
	shifted.emit()


# --- what stands on it -------------------------------------------------------


## Builds what the draft gained and clears what it lost, leaving the rest standing.
func _stand_everything() -> void:
	var wanted_now: Dictionary[String, Callable] = {}
	var owners := _map.initial_owners()
	for cell in _map.property_cells():
		var id := _map.terrain_at(cell).id
		var row := _identity.atlas_row(owners[cell]) if owners.has(cell) else 0
		wanted_now["%s %s %d" % [cell, id, row]] = _property.bind(cell, id, row)
	for entry: Dictionary in _map.starting_units:
		var type := _units.by_symbol(entry.symbol)
		if type == null:
			continue
		var cell: Vector2i = entry.cell
		var row := _identity.atlas_row(entry.team)
		var ground := _map.terrain_at(cell).id
		wanted_now["%s %s %d on %s" % [cell, type.id, row, ground]] = _unit.bind(cell, type, row)
	for key: String in _standing.keys():
		if not wanted_now.has(key):
			_standing[key].queue_free()
			_standing.erase(key)
	for key: String in wanted_now:
		if not _standing.has(key):
			var model: Node3D = wanted_now[key].call()
			_stage.add_child(model)
			_standing[key] = model


func _property(cell: Vector2i, id: StringName, row: int) -> Node3D:
	var building := PropertyModels3D.build(id, Board3D.property_theme(row))
	var centre := BoardSpace3D.cell_centre(cell)
	building.position = Vector3(centre.x, BoardSpace3D.LAND_TOP, centre.y)
	return building


func _unit(cell: Vector2i, type: UnitType, row: int) -> Node3D:
	var model := UnitModels3D.build(type.id, SideIdentity.theme_for_row(row))
	var plane := BoardSpace3D.cell_centre(cell)
	var airborne := type.domain == UnitType.AIR
	var height := (
		BoardSpace3D.fly_at(_map, plane) if airborne else BoardSpace3D.stand_at(_map, plane)
	)
	model.position = Vector3(plane.x, height, plane.y)
	# Noses to the middle of the board, where the war will be.
	model.rotation.y = 0.0 if plane.x < _map.width / 2.0 else PI
	return model


func _on_graphics_changed() -> void:
	_atmosphere.apply_tier(_stage, Settings.graphics)
