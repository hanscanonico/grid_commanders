class_name BoardAmbience
extends Node
## What the weather over the board sounds like: wind, rain, birds in fair light,
## crickets at dusk, and the sea where the lens has sea in front of it. Each is a
## loop held at a level the mood and the lens answer for, so a change of weather is
## heard rolling in as it is seen to.
##
## Beds under the music and far under every effect. The volume setting is the
## master bus's, as it is for `Sfx` and `Music`.

const DIR := "res://assets/ambience"
const NAMES: Array[StringName] = [&"wind", &"rain", &"surf", &"birds", &"night", &"thunder"]
const THUNDER := &"thunder"
## The level each plays at when its weather is at its height, in decibels.
const LEVEL_DB: Dictionary[StringName, float] = {
	&"wind": -15.0,
	&"rain": -11.0,
	&"surf": -10.0,
	&"birds": -16.0,
	&"night": -17.0,
	&"thunder": -9.0
}
const FADE_RATE := 1.4
## The wind of the hardest weather, which the loop's level is a share of.
const GALE := 2.6
## A lens this close hears everything at its fullest, and one this far a third of it.
const NEAR := 9.0
const FAR := 40.0
const SILENT := 0.001

## The board, for how much of what the lens sees is sea.
var map: MapData

var _players: Dictionary[StringName, AudioStreamPlayer] = {}
var _levels: Dictionary[StringName, float] = {}


func _ready() -> void:
	name = "BoardAmbience"
	# The photo mode stops the match, not the weather.
	process_mode = Node.PROCESS_MODE_ALWAYS
	for sound in NAMES:
		var path := "%s/%s.ogg" % [DIR, sound]
		if not ResourceLoader.exists(path):
			continue
		var stream: AudioStreamOggVorbis = load(path)
		stream.loop = sound != THUNDER
		var player := AudioStreamPlayer.new()
		player.stream = stream
		add_child(player)
		_players[sound] = player
		_levels[sound] = 0.0


## Moves every loop toward what `mood` sounds like from a lens `reach` off `subject`.
func advance(delta: float, mood: BoardMood3D, subject: Vector3, reach: float) -> void:
	var close := lerpf(1.0, 0.35, clampf((reach - NEAR) / (FAR - NEAR), 0.0, 1.0))
	var wanted := levels_for(mood, sea_share(map, subject, reach))
	var step := 1.0 - exp(-delta * FADE_RATE)
	for sound: StringName in wanted:
		if not _players.has(sound):
			continue
		var level := lerpf(_levels[sound], wanted[sound] * close, step)
		_levels[sound] = level
		var player := _players[sound]
		player.volume_db = LEVEL_DB[sound] + linear_to_db(maxf(level, SILENT))
		if level > SILENT and not player.playing:
			player.play(randf() * player.stream.get_length())
		elif level <= SILENT and player.playing:
			player.stop()


## Lets every loop fall silent at once: the flat board is up, or the battle is over.
func hush() -> void:
	for sound in _players:
		_players[sound].stop()
		_levels[sound] = 0.0


func clap() -> void:
	if _players.has(THUNDER):
		_players[THUNDER].volume_db = LEVEL_DB[THUNDER] - randf() * 7.0
		_players[THUNDER].pitch_scale = randf_range(0.85, 1.1)
		_players[THUNDER].play()


## How loud each loop is under `mood`, 0..1, with `sea` of the view water.
static func levels_for(mood: BoardMood3D, sea: float) -> Dictionary[StringName, float]:
	var dry := 1.0 - mood.rain
	var gloom := clampf(mood.cloud_cover * 2.0 - 1.0, 0.0, 1.0)
	return {
		&"wind": clampf(mood.wind / GALE, 0.0, 1.0),
		&"rain": mood.rain,
		&"surf": sqrt(clampf(sea, 0.0, 1.0)),
		&"birds": dry * (1.0 - mood.lamps) * (1.0 - gloom),
		&"night": dry * mood.lamps,
	}


## The share of the ground about `subject` that is sea, out to what a lens `reach`
## away frames.
static func sea_share(board: MapData, subject: Vector3, reach: float) -> float:
	if board == null:
		return 0.0
	var span := clampi(ceili(reach * 0.3), 2, 8)
	var middle := BoardSpace3D.cell_at(Vector2(subject.x, subject.z))
	var water := 0
	var seen := 0
	for y in range(middle.y - span, middle.y + span + 1):
		for x in range(middle.x - span, middle.x + span + 1):
			var cell := Vector2i(x, y)
			if board.in_bounds(cell):
				seen += 1
				water += int(board.terrain_at(cell).id in [&"sea", &"reef", &"port"])
	return float(water) / maxi(seen, 1)
