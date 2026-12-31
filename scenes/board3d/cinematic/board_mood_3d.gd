class_name BoardMood3D
extends RefCounted
## The light and weather the board is seen in: where the sun stands and what
## colour it is, the sky its water mirrors, the haze, the wind and the rain.
##
## Presentation only, and read by nothing under `core/` or `ai/`: a storm costs no
## unit a step. A match opens in fair light picked by its board and the weather
## moves on every few days, so the same board is not the same picture all war.

const CLEAR := &"clear"
const DAWN := &"dawn"
const GOLDEN := &"golden"
const OVERCAST := &"overcast"
const STORM := &"storm"
const DUSK := &"dusk"
## The order a long match's days walk, from whichever opening its board is dealt.
const CYCLE: Array[StringName] = [DAWN, CLEAR, OVERCAST, GOLDEN, DUSK, STORM]
## The openings: a player's first look at a board is in fair light.
const OPENINGS: Array[int] = [0, 1, 3]
const DAYS_PER_MOOD := 3

var id := CLEAR
## Pitch and yaw of the sun, in degrees.
var sun_angle := Vector2(-48.0, -115.0)
var sun_colour := Color("#ffeed6")
var sun_energy := 1.55
var sky_top := Color("#2f6fc4")
var sky_horizon := Color("#bcd7ee")
var ambient := 0.4
var exposure := 1.0
var haze_colour := Color("#c9dcec")
var haze := 0.0
## How dark a passing cloud's shadow falls, how much of the sky it covers, and
## how hard the wind blows the grass and the water.
var cloud_shadow := 0.35
var cloud_cover := 0.45
var wind := 1.0
var wet := 0.0
var rain := 0.0
## How far the lamps are up: windows, headlights and the table's own lamp.
var lamps := 0.0
var saturation := 1.12


static func of(id: StringName) -> BoardMood3D:
	var mood := BoardMood3D.new()
	mood.id = id
	match id:
		DAWN:
			mood._sun(Vector2(-27.0, -125.0), Color("#ffc99a"), 1.7)
			mood._sky(Color("#5a7fc0"), Color("#f7c9a4"), 0.4, Color("#f2cdb0"), 0.002)
			mood.wind = 0.6
		GOLDEN:
			mood._sun(Vector2(-31.0, -104.0), Color("#ffcc96"), 1.85)
			mood._sky(Color("#3f6db4"), Color("#ffd59a"), 0.36, Color("#ffd8a4"), 0.0015)
			mood.saturation = 1.12
		OVERCAST:
			mood._sun(Vector2(-58.0, -115.0), Color("#e6edf5"), 0.95)
			mood._sky(Color("#8398ae"), Color("#d3dde6"), 0.55, Color("#c4d0da"), 0.0016)
			mood.cloud_cover = 0.75
			mood.wind = 1.6
			mood.saturation = 1.0
		STORM:
			mood._sun(Vector2(-55.0, -120.0), Color("#c9d8ea"), 0.75)
			mood._sky(Color("#4b5b6e"), Color("#93a5b6"), 0.75, Color("#76879a"), 0.0035)
			mood.cloud_cover = 0.9
			mood.cloud_shadow = 0.25
			mood.wind = 2.6
			mood.wet = 1.0
			mood.rain = 1.0
			mood.lamps = 0.45
			mood.exposure = 1.18
			mood.saturation = 0.98
		DUSK:
			mood._sun(Vector2(-24.0, -98.0), Color("#ffb07c"), 1.2)
			mood._sky(Color("#2b4688"), Color("#a98aa8"), 0.62, Color("#6a6590"), 0.003)
			mood.lamps = 1.0
			mood.wind = 0.7
			mood.exposure = 1.08
	return mood


static func known(id: StringName) -> bool:
	return id in CYCLE


## What a match on `board` is seen in on `day`: a fair opening its name deals, then
## the cycle from there.
static func on_day(board: String, day: int) -> StringName:
	var opening: int = OPENINGS[posmod(board.hash(), OPENINGS.size())]
	var moved := floori(maxi(day - 1, 0) / float(DAYS_PER_MOOD))
	return CYCLE[(opening + moved) % CYCLE.size()]


## This mood `share` of the way toward `to`, for a change of weather that is
## watched rather than cut to.
func toward(to: BoardMood3D, share: float) -> BoardMood3D:
	var mood := BoardMood3D.new()
	mood.id = to.id
	mood.sun_angle = sun_angle.lerp(to.sun_angle, share)
	mood.sun_colour = sun_colour.lerp(to.sun_colour, share)
	mood.sky_top = sky_top.lerp(to.sky_top, share)
	mood.sky_horizon = sky_horizon.lerp(to.sky_horizon, share)
	mood.haze_colour = haze_colour.lerp(to.haze_colour, share)
	for key: StringName in [
		&"sun_energy",
		&"ambient",
		&"exposure",
		&"haze",
		&"cloud_shadow",
		&"cloud_cover",
		&"wind",
		&"wet",
		&"rain",
		&"lamps",
		&"saturation"
	]:
		mood.set(key, lerpf(get(key), to.get(key), share))
	return mood


func _sun(angle: Vector2, colour: Color, energy: float) -> void:
	sun_angle = angle
	sun_colour = colour
	sun_energy = energy


func _sky(top: Color, horizon: Color, fill: float, mist: Color, density: float) -> void:
	sky_top = top
	sky_horizon = horizon
	ambient = fill
	haze_colour = mist
	haze = density
