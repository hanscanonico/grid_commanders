extends GutTest
## EditorTable3D's framing and BoardSpace3D's ray walk: where the lens over a draft
## stands, and which cell a press lands on. Statics over sizes and a parsed board, so
## the arithmetic is checked without a viewport.

const ASPECT := 1.85
const SIZES: Array[Vector2] = [Vector2(5, 5), Vector2(12, 9), Vector2(49, 32), Vector2(8, 32)]


func test_every_board_fits_its_frame_and_fills_one_way_of_it() -> void:
	for cells in SIZES:
		var pose := EditorTable3D.framing(cells, ASPECT)
		var most := Vector2.ZERO
		for corner: Vector2 in [Vector2.ZERO, Vector2(cells.x, 0), cells, Vector2(0, cells.y)]:
			var seen := EditorTable3D.seen_at(
				corner, Vector2(cells.x / 2.0, pose.x), pose.y, ASPECT
			)
			most = most.max(seen.abs())
		assert_true(most.x <= 1.0 and most.y <= 1.0, "%s is all in the frame: %s" % [cells, most])
		assert_almost_eq(maxf(most.x, most.y), EditorTable3D.FILL, 0.02, "%s fills it" % cells)


func test_a_board_the_frame_has_room_for_is_centred() -> void:
	assert_eq(EditorTable3D.hold(1.0, 0.5, 10.0, 12.0), 6.0)


func test_the_lens_moves_only_when_the_cursor_leaves_the_slack() -> void:
	assert_eq(EditorTable3D.hold(20.0, 22.0, 5.0, 40.0), 20.0, "inside it, still")
	assert_eq(EditorTable3D.hold(20.0, 26.0, 5.0, 40.0), 22.0, "past it, the least that shows it")


func test_the_lens_stops_at_the_board_s_ends() -> void:
	assert_eq(EditorTable3D.hold(20.0, 0.5, 5.0, 40.0), 5.0)
	assert_eq(EditorTable3D.hold(20.0, 39.5, 5.0, 40.0), 35.0)


func test_a_ray_picks_the_first_surface_it_meets() -> void:
	var map := MapData.parse("[terrain]\n...\n.M.\n...", Fixture.terrain_db())
	var down := Vector3(0.0, -1.0, 0.0)
	assert_eq(BoardSpace3D.pick_along(map, Vector3(0.5, 9, 2.5), down), Vector2i(0, 2))
	# Over the plain behind the peak, on the way down into the peak's own cell.
	var slant := Vector3(0.0, -1.0, -1.0).normalized()
	var over := Vector3(1.5, 5.0 + BoardSpace3D.MOUNTAIN_PICK, 6.1)
	assert_eq(BoardSpace3D.pick_along(map, over, slant), Vector2i(1, 1))
	assert_eq(BoardSpace3D.pick_along(map, over, Vector3.UP), Vector2i(-1, -1), "at the sky")
