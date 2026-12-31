extends GutTest
## The Graphics ladder and the setting that stands on it. A headless run draws
## nothing, so what is checked is the arithmetic and the preference, never a frame.

const SETTINGS_SCRIPT := preload("res://autoload/settings.gd")


func test_a_headless_run_never_has_the_cinematic_look() -> void:
	assert_false(RenderTier.cinematic())
	assert_false(Board3D.can_photograph(), "nor a lens worth handing over")
	assert_false(TitleDiorama.wanted(), "nor a table behind the title")


func test_a_press_walks_the_ladder_and_wraps() -> void:
	var walked: Array[StringName] = []
	var tier := RenderTier.LOW
	for _step in RenderTier.IDS.size():
		walked.append(tier)
		tier = RenderTier.stepped(tier, 1)
	assert_eq(walked, RenderTier.IDS)
	assert_eq(tier, RenderTier.LOW, "round to the start")
	assert_eq(RenderTier.stepped(RenderTier.LOW, -1), RenderTier.ULTRA, "and back the other way")


func test_a_stranger_is_the_default() -> void:
	assert_eq(RenderTier.known(&"cinema"), RenderTier.DEFAULT)
	assert_eq(RenderTier.stepped(&"cinema", 0), RenderTier.DEFAULT)
	assert_true(RenderTier.at_least(RenderTier.HIGH, RenderTier.MEDIUM))
	assert_false(RenderTier.at_least(RenderTier.LOW, RenderTier.MEDIUM))


func test_the_flag_outranks_a_capture_pin() -> void:
	var fresh = autofree(SETTINGS_SCRIPT.new())
	fresh.apply_args(PackedStringArray(["--graphics=ultra"]))
	fresh.pin(GameSpeed.DEFAULT_ID)
	assert_eq(fresh.graphics, RenderTier.ULTRA)


func test_a_pin_stands_the_players_tier_back() -> void:
	var fresh = autofree(SETTINGS_SCRIPT.new())
	fresh.graphics = RenderTier.LOW
	fresh.pin(GameSpeed.DEFAULT_ID)
	assert_eq(fresh.graphics, RenderTier.DEFAULT)
