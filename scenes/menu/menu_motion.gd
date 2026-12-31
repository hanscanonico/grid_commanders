class_name MenuMotion
extends RefCounted
## The shipped board drifting under the main menu, and the one switch that holds it:
## a capture poses a still frame (the animator's `capturing` precedent, plan MN2/R3)
## and the Menu motion preference asks for the same stillness, so `set_moving` is
## where either answer lands.
##
## Where the renderer has the look, what is behind the menu is a live table
## (`TitleDiorama`) instead, and the title stands to its left.

## Canvas px per cell in the drifting terrain field, and how much bigger than the
## canvas the field is drawn so panning never exposes an edge.
const BACKDROP_TILE := 4
const BACKDROP_SPAN := Vector2(680, 400)

## How dark the live table goes behind the title's own edge, and behind a page.
const SCRIM_TITLE := 0.86
const SCRIM_PAGE := 0.74
## How much of the width the title's column keeps beside the live table.
const TITLE_SHARE := 0.44

var _drift: Tween
var _scenery := Control.new()
var _board: MapData
var _diorama: TitleDiorama
var _scrim: TextureRect
var _title: Control
var _column: Control
var _moving := true


## Stands the scenery behind `host`'s page, and swaps it when the player's board
## view does.
func paint_backdrop(host: Control, board: MapData) -> void:
	_board = board
	_scenery.set_anchors_preset(Control.PRESET_FULL_RECT)
	_scenery.mouse_filter = Control.MOUSE_FILTER_IGNORE
	host.add_child(_scenery)
	Settings.board_view_changed.connect(_repaint)
	_repaint()


## Lays the title's column out beside the live table, or in the middle of the flat
## one, and tells the scrim when a page has taken the title's place.
func frame_title(title: Control, column: Control) -> void:
	_title = title
	_column = column
	column.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	title.visibility_changed.connect(_shade)
	_shade()


func _repaint() -> void:
	for child in _scenery.get_children():
		child.queue_free()
	_drift = null
	_diorama = null
	if TitleDiorama.wanted():
		_stand_diorama()
	else:
		_paint_flat(_scenery, _board)
	_shade()
	set_moving(_moving)


func _stand_diorama() -> void:
	_diorama = TitleDiorama.new()
	_scenery.add_child(_diorama)
	_scrim = TextureRect.new()
	var dip := ColorRect.new()
	for veil: Control in [_scrim, dip]:
		veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_scenery.add_child(veil)
	_scrim.stretch_mode = TextureRect.STRETCH_SCALE
	dip.color = Color(UiTheme.SLATE_900, 0.0)
	_diorama.dipped.connect(func(dark: float) -> void: dip.color.a = dark)


func _shade() -> void:
	if _column != null:
		_column.set_anchor(SIDE_RIGHT, 1.0 if _diorama == null else TITLE_SHARE, true)
	if _diorama == null:
		return
	var on_title := _title == null or _title.is_visible_in_tree() or not _title.is_inside_tree()
	var gradient := Gradient.new()
	gradient.set_color(0, Color(UiTheme.SLATE_900, SCRIM_TITLE if on_title else SCRIM_PAGE))
	gradient.set_color(1, Color(UiTheme.SLATE_900, 0.0 if on_title else SCRIM_PAGE))
	if on_title:
		gradient.add_point(0.3, Color(UiTheme.SLATE_900, SCRIM_TITLE * 0.8))
		gradient.set_offset(gradient.get_point_count() - 1, 0.62)
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.width = 256
	texture.height = 1
	_scrim.texture = texture


## The backdrop the menu sits on: a radial-lit slate floor (a brighter pool at
## top-centre so the header reads against light, the panels against dark) with
## `board` baked to a texture and drifting faintly behind everything — the
## boot-screen game feel of the mockup. A null board is the floor alone.
func _paint_flat(host: Control, board: MapData) -> void:
	var floor := TextureRect.new()
	var gradient := Gradient.new()
	gradient.set_color(0, UiTheme.SLATE_800)
	gradient.set_color(1, UiTheme.SLATE_900)
	var tex := GradientTexture2D.new()
	tex.gradient = gradient
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.12)
	tex.fill_to = Vector2(1.05, 1.05)
	tex.width = 128
	tex.height = 72
	floor.texture = tex
	floor.stretch_mode = TextureRect.STRETCH_SCALE
	floor.set_anchors_preset(Control.PRESET_FULL_RECT)
	host.add_child(floor)

	if board == null:
		return
	var period := Vector2(board.width * BACKDROP_TILE, board.height * BACKDROP_TILE)
	var field := TextureRect.new()
	field.texture = MapThumbnail.bake(
		board, UiTheme.menu_identity(board.player_count()), BACKDROP_TILE
	)
	field.stretch_mode = TextureRect.STRETCH_TILE
	field.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	field.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	field.modulate = Color(1, 1, 1, 0.14)
	# Oversized by one tiling period so the screen stays covered across a full pan;
	# at −period the tiled field is pixel-identical to its start, so the loop is
	# seamless.
	field.size = BACKDROP_SPAN + period
	host.add_child(field)
	_drift = field.create_tween().set_loops()
	_drift.tween_property(field, "position", -period, 40.0).from(Vector2.ZERO)


## Lets the board drift, or holds it where a still page wants it.
func set_moving(moving: bool) -> void:
	_moving = moving
	if _diorama != null:
		_diorama.set_moving(moving)
	if _drift == null:
		return
	if moving:
		_drift.play()
	else:
		_drift.pause()
