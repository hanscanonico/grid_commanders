extends GutTest
## The weather a match is seen in, and what it sounds like: pure answers over a
## board's name, a day and a mood.


func test_every_board_opens_in_fair_light() -> void:
	for board in MapCatalog.paths():
		var mood := BoardMood3D.of(BoardMood3D.on_day(board, 1))
		assert_eq(mood.rain, 0.0, "%s opens dry" % board)
		assert_lt(mood.lamps, 0.5, "%s opens by day" % board)


func test_a_long_war_sees_all_of_it() -> void:
	var seen: Dictionary[StringName, bool] = {}
	for day in range(1, BoardMood3D.CYCLE.size() * BoardMood3D.DAYS_PER_MOOD + 1):
		seen[BoardMood3D.on_day("res://maps/boot_camp.txt", day)] = true
	assert_eq(seen.size(), BoardMood3D.CYCLE.size())


func test_the_same_day_is_the_same_weather() -> void:
	assert_eq(BoardMood3D.on_day("x", 9), BoardMood3D.on_day("x", 9))


func test_a_change_of_weather_ends_on_the_weather_it_changes_to() -> void:
	var from := BoardMood3D.of(BoardMood3D.CLEAR)
	var to := BoardMood3D.of(BoardMood3D.STORM)
	var there := from.toward(to, 1.0)
	for key: StringName in [&"sun_energy", &"rain", &"wind", &"wet", &"haze", &"lamps"]:
		assert_almost_eq(float(there.get(key)), float(to.get(key)), 0.0001, String(key))
	assert_almost_eq(from.toward(to, 0.5).rain, 0.5, 0.0001, "halfway in, it is half raining")


func test_birds_sing_in_fair_light_and_crickets_at_dusk() -> void:
	var clear := BoardAmbience.levels_for(BoardMood3D.of(BoardMood3D.CLEAR), 0.0)
	var dusk := BoardAmbience.levels_for(BoardMood3D.of(BoardMood3D.DUSK), 0.0)
	var storm := BoardAmbience.levels_for(BoardMood3D.of(BoardMood3D.STORM), 0.0)
	assert_gt(clear[&"birds"], 0.5)
	assert_eq(clear[&"night"], 0.0)
	assert_eq(dusk[&"birds"], 0.0)
	assert_gt(dusk[&"night"], 0.5)
	assert_eq(storm[&"rain"], 1.0)
	assert_eq(storm[&"birds"] + storm[&"night"], 0.0, "nothing sings in a storm")


func test_the_sea_is_heard_where_the_sea_is() -> void:
	var map := MapData.parse(
		"[terrain]\n......SSSSSS\n......SSSSSS\n......SSSSSS\n......SSSSSS\n", Fixture.terrain_db()
	)
	var ashore := BoardAmbience.sea_share(map, Vector3(1.5, 0.0, 1.5), 8.0)
	var afloat := BoardAmbience.sea_share(map, Vector3(10.5, 0.0, 1.5), 8.0)
	assert_eq(ashore, 0.0)
	assert_eq(afloat, 1.0)
	assert_eq(BoardAmbience.sea_share(null, Vector3.ZERO, 8.0), 0.0)
