class_name WarTable3D
extends RefCounted
## The table the board is played on: planks to the edge of the light, and the
## walnut tray with brass corners the diorama sits in.

const TABLE := preload("res://scenes/board3d/cinematic/war_table_3d.gdshader")
const TRAY := preload("res://scenes/board3d/cinematic/war_tray_3d.gdshader")
const SPAN := 400.0
## The tray's rail: its gap from the board, its width and its top, just under the
## lowest ground so it hides none of it.
const GAP := 0.05
const WIDE := 0.42
const RAIL_TOP := -0.11
const BEVEL := 0.07
const CORNER := 0.62


## Table and tray for a board of `size` cells, under `parent`.
static func lay(parent: Node3D, size: Vector2) -> void:
	var foot := BoardSpace3D.SLAB_BOTTOM
	var table := MeshInstance3D.new()
	table.name = "WarTable"
	var plane := PlaneMesh.new()
	plane.size = Vector2(SPAN, SPAN)
	table.mesh = plane
	table.position = Vector3(size.x / 2.0, foot - 0.01, size.y / 2.0)
	var planks := ShaderMaterial.new()
	planks.shader = TABLE
	planks.set_shader_parameter(&"pool_centre", size / 2.0)
	planks.set_shader_parameter(&"pool_reach", maxf(size.x, size.y) * 0.62 + 4.0)
	table.material_override = planks
	table.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(table)

	var tray := MeshInstance3D.new()
	tray.name = "WarTray"
	tray.mesh = _tray(size, foot)
	var wood := ShaderMaterial.new()
	wood.shader = TRAY
	tray.material_override = wood
	parent.add_child(tray)


## Four mitred rails with a bevel on both top edges, and a brass plate over each
## corner. Brass is told from wood by the vertex colour.
static func _tray(size: Vector2, foot: float) -> ArrayMesh:
	var st := MeshKit.begin()
	var inner := Rect2(Vector2.ZERO, size).grow(GAP)
	# Across the rail from the board outward: how far out, how high.
	var section: Array[Vector2] = [
		Vector2(0.0, foot),
		Vector2(0.0, RAIL_TOP - BEVEL * 0.6),
		Vector2(BEVEL * 0.6, RAIL_TOP),
		Vector2(WIDE - BEVEL, RAIL_TOP),
		Vector2(WIDE, RAIL_TOP - BEVEL),
		Vector2(WIDE, foot),
	]
	for i in section.size() - 1:
		var near := _ring(inner, section[i])
		var far := _ring(inner, section[i + 1])
		for side in 4:
			var next := (side + 1) % 4
			MeshKit.quad(st, near[next], near[side], far[side], far[next], Color.BLACK)
	for corner in 4:
		_brass(st, inner.grow(WIDE), corner)
	return st.commit()


static func _ring(inner: Rect2, at: Vector2) -> Array[Vector3]:
	var rect := inner.grow(at.x)
	var ring: Array[Vector3] = []
	for corner in 4:
		var spot := _corner_of(rect, corner)
		ring.append(Vector3(spot.x, at.y, spot.y))
	return ring


static func _corner_of(rect: Rect2, corner: int) -> Vector2:
	match corner:
		0:
			return rect.position
		1:
			return Vector2(rect.end.x, rect.position.y)
		2:
			return rect.end
	return Vector2(rect.position.x, rect.end.y)


## An L of brass wrapped over one corner, with a stud at each end.
static func _brass(st: SurfaceTool, outer: Rect2, corner: int) -> void:
	var spot := _corner_of(outer, corner)
	var inward := (outer.get_center() - spot).sign()
	var thick := 0.022
	var tall := 0.3
	var reach := CORNER
	for along: Vector2 in [Vector2(inward.x, 0.0), Vector2(0.0, inward.y)]:
		var across := inward - along
		var middle := spot + along * reach * 0.5 + across * (WIDE * 0.5 - 0.02)
		var plate := along.abs() * reach + across.abs() * (WIDE - 0.02)
		MeshKit.box(
			st,
			MeshKit.at(Vector3(middle.x, RAIL_TOP + thick * 0.5, middle.y)),
			Vector3(plate.x, thick, plate.y),
			Color.WHITE
		)
		var face := spot + along * reach * 0.5 - across * thick * 0.4
		var skirt := along.abs() * reach + across.abs() * thick
		MeshKit.box(
			st,
			MeshKit.at(Vector3(face.x, RAIL_TOP - tall * 0.5 + thick, face.y)),
			Vector3(skirt.x, tall, skirt.y),
			Color.WHITE
		)
		var stud := spot + along * (reach - 0.09) + across * WIDE * 0.5
		var dome := Transform3D(
			Basis.from_scale(Vector3(1.0, 0.5, 1.0)), Vector3(stud.x, RAIL_TOP + thick, stud.y)
		)
		MeshKit.ball(st, dome, 0.045, 5, 12, Color.WHITE)
