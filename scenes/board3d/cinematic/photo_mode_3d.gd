class_name PhotoMode3D
extends Node
## The match held still and the lens handed to the player: orbit, pan, pull focus,
## change the weather, and keep the picture.
##
## It stops the whole tree while it runs, so nothing on the board moves on behind a
## picture and no key reaches the battle; the wind and the water, which are the
## renderer's clock, carry on. It only ever moves the lens and the light, and hands
## both back as they stood.

## Told once the lens has been given back.
signal closed

const FOLDER := "Grid Commanders"
const ORBIT_RATE := 0.006
const PAN_RATE := 0.0011
const KEY_PAN := 0.55
const KEY_ORBIT := 1.2
const ZOOM_STEP := 1.1
const REACH := Vector2(3.0, 70.0)
const PITCH := Vector2(5.0, 88.0)
## The lens's blur settings, off to strong, stepped by F.
const BLURS: Array[float] = [0.0, 0.7, 1.4, 2.4]
const NOTE_SECONDS := 4.0
const LEGEND := (
	"DRAG  TURN    RIGHT DRAG  MOVE    WHEEL  ZOOM    F  FOCUS    M  WEATHER"
	+ "    SPACE  SAVE    ESC  LEAVE"
)

var _camera: BoardCamera3D
var _atmosphere: BoardAtmosphere3D
var _pose: CinemaPose3D
var _was: CinemaPose3D
var _was_mood: StringName
var _blur := 1
var _hidden: Array[CanvasLayer] = []
var _chrome: CanvasLayer
var _note: Label
var _note_left := 0.0
var _saving := false


func _init(camera: BoardCamera3D, atmosphere: BoardAtmosphere3D) -> void:
	name = "PhotoMode3D"
	process_mode = Node.PROCESS_MODE_ALWAYS
	_camera = camera
	_atmosphere = atmosphere


func _ready() -> void:
	_was = _camera.pose_now()
	_pose = _camera.pose_now()
	_was_mood = _atmosphere.mood.id
	_hide_chrome()
	_build_legend()
	get_tree().paused = true


func _exit_tree() -> void:
	get_tree().paused = false


func close() -> void:
	for layer in _hidden:
		if is_instance_valid(layer):
			layer.visible = true
	_atmosphere.set_mood(_was_mood)
	# Handed back where it was taken from; the board's own framing glides on from it.
	_camera.direct(_was)
	closed.emit()
	queue_free()


func _process(delta: float) -> void:
	var push := Input.get_vector(&"cursor_left", &"cursor_right", &"cursor_down", &"cursor_up")
	_pan(push * KEY_PAN * _pose.reach * delta)
	_pose.yaw += Input.get_axis(&"turn_view_left", &"turn_view_right") * KEY_ORBIT * delta
	_camera.direct(_pose)
	_atmosphere.advance(delta, _camera.camera, _pose.reach, BLURS[_blur])
	_note_left -= delta
	_note.visible = _note_left > 0.0


func _input(event: InputEvent) -> void:
	get_viewport().set_input_as_handled()
	if event is InputEventMouseMotion:
		_drag(event as InputEventMouseMotion)
	elif event is InputEventMouseButton and event.is_pressed():
		_wheel((event as InputEventMouseButton).button_index)
	elif event.is_action_pressed(&"photo_mode") or event.is_action_pressed(&"cancel"):
		close()
	elif event.is_action_pressed(&"confirm"):
		save()
	elif event is InputEventKey and event.is_pressed() and not event.is_echo():
		_press((event as InputEventKey).keycode)


## Writes what the lens sees, with nothing drawn over it, as a PNG among the player's
## pictures, and says where.
func save() -> void:
	if _saving:
		return
	_saving = true
	_chrome.visible = false
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var picture := get_viewport().get_texture().get_image()
	_chrome.visible = true
	_saving = false
	var folder := folder_path()
	var stamp := Time.get_datetime_string_from_system().replace(":", "-").replace("T", " ")
	var path := folder.path_join("%s.png" % stamp)
	var made := DirAccess.make_dir_recursive_absolute(folder)
	var failed := made != OK or picture.save_png(path) != OK
	_say("COULD NOT SAVE TO %s" % folder if failed else "SAVED  %s" % path)


## Where pictures go: the system's own picture folder, or the game's when there is
## none to write to.
static func folder_path() -> String:
	var pictures := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES)
	if pictures.is_empty():
		return ProjectSettings.globalize_path("user://photos")
	return pictures.path_join(FOLDER)


func _drag(motion: InputEventMouseMotion) -> void:
	if motion.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_pose.yaw -= motion.relative.x * ORBIT_RATE
		_pose.pitch = clampf(
			_pose.pitch + motion.relative.y * ORBIT_RATE, deg_to_rad(PITCH.x), deg_to_rad(PITCH.y)
		)
	elif motion.button_mask & (MOUSE_BUTTON_MASK_RIGHT | MOUSE_BUTTON_MASK_MIDDLE):
		_pan(Vector2(-motion.relative.x, motion.relative.y) * PAN_RATE * _pose.reach)


func _wheel(button: MouseButton) -> void:
	if button == MOUSE_BUTTON_WHEEL_UP:
		_pose.reach = maxf(_pose.reach / ZOOM_STEP, REACH.x)
	elif button == MOUSE_BUTTON_WHEEL_DOWN:
		_pose.reach = minf(_pose.reach * ZOOM_STEP, REACH.y)


func _press(key: Key) -> void:
	match key:
		KEY_F:
			_blur = (_blur + 1) % BLURS.size()
			_say("FOCUS  %s" % ["ALL SHARP", "SOFT", "SHALLOW", "MINIATURE"][_blur])
		KEY_M:
			var at := BoardMood3D.CYCLE.find(_atmosphere.mood.id)
			var next := BoardMood3D.CYCLE[(at + 1) % BoardMood3D.CYCLE.size()]
			_atmosphere.set_mood(next)
			_say("WEATHER  %s" % String(next).to_upper())


## Slides the subject over the ground: `by.x` across the picture, `by.y` into it.
func _pan(by: Vector2) -> void:
	var ahead := Vector3(-sin(_pose.yaw), 0.0, -cos(_pose.yaw))
	var spot := _pose.target + _pose.across() * by.x + ahead * by.y
	var board := _camera.bounds
	_pose.target = Vector3(
		clampf(spot.x, board.position.x, board.end.x),
		spot.y,
		clampf(spot.z, board.position.y, board.end.y)
	)


## Every layer the battle draws over its board, whichever are up, but the grade.
func _hide_chrome() -> void:
	for found in get_tree().current_scene.find_children("*", "CanvasLayer", true, false):
		var layer := found as CanvasLayer
		if layer.visible and not _atmosphere.is_ancestor_of(layer):
			layer.visible = false
			_hidden.append(layer)


func _build_legend() -> void:
	_chrome = CanvasLayer.new()
	_chrome.layer = 90
	add_child(_chrome)
	var foot := PanelContainer.new()
	foot.add_theme_stylebox_override("panel", UiTheme.flat(Color(UiTheme.SLATE_900, 0.72)))
	foot.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	foot.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_chrome.add_child(foot)
	var lines := VBoxContainer.new()
	foot.add_child(lines)
	_note = UiTheme.hud_label("", UiTheme.SIZE_SEGMENT, UiTheme.WHITE)
	var legend := UiTheme.hud_label(LEGEND, UiTheme.SIZE_SEGMENT, UiTheme.NEUTRAL_LIGHT)
	for line: Label in [_note, legend]:
		line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lines.add_child(line)


func _say(words: String) -> void:
	_note.text = words
	_note_left = NOTE_SECONDS
