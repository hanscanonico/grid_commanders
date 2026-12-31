extends GutTest
## How far the painted board's shores slide: enough to round them, never enough to
## take the ground from under a unit or pull a plinth out of square.


func _map() -> MapData:
	return MapData.parse(
		"[terrain]\n........\n..SSS...\n..SSSP..\n..SS....\n........\n", Fixture.terrain_db()
	)


func test_a_shore_slides_and_never_past_its_bound() -> void:
	var slid := ShoreRelax3D.slides(_map())
	assert_gt(slid.size(), 0)
	for corner in slid:
		assert_lte(slid[corner].length(), ShoreRelax3D.MOST + 0.0001, str(corner))


func test_the_rim_and_a_propertys_plinth_stay_square() -> void:
	var map := _map()
	var slid := ShoreRelax3D.slides(map)
	var last := map.size() * ShoreRelax3D.PER_CELL
	for corner in slid:
		assert_true(corner.x > 0 and corner.y > 0 and corner.x < last.x and corner.y < last.y)
	var port := Vector2i(5, 2) * ShoreRelax3D.PER_CELL
	for step in ShoreRelax3D.PER_CELL + 1:
		assert_false(slid.has(port + Vector2i(0, step)), "the quay's edge")


func test_a_board_with_no_shore_does_not_move() -> void:
	assert_eq(
		(
			ShoreRelax3D
			. slides(MapData.parse("[terrain]\n....\n....\n....\n", Fixture.terrain_db()))
			. size()
		),
		0
	)
