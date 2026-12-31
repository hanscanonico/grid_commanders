class_name CombatVolley3D
extends RefCounted
## How one side's fire looks on the 3D stage, drawn into `CutinFx3D` as a pure
## function of the clock: every figure's muzzle flash, the rounds each kind of
## weapon throws (tracer, flak, shell, rocket, bomb, torpedo), what they leave
## on whatever they hit, and the blast that takes a squad. Paths and timing are
## `CutinBallistics3D`'s; the look is the `BattleStyle` the rules' weapon slot
## resolved to — tint, muzzle, burst, chips, cadence — never decided here.

const FIRE_CORE := Color("#fff7d6")
const FIRE := Color("#ffb04a")
const FIRE_DEEP := Color("#e0501c")
const SMOKE := Color("#66646a")
const SMOKE_LIGHT := Color("#8d8a88")
const SMOKE_WARM := Color("#5a3f2e")
const DUST := Color("#8f7a5c")
## What a burst throws up: turned earth, and the plate it tore off.
const SOIL := Color("#30271d")
const PLATE := Color("#2c2d31")
const EMBER := Color("#ffb45a")
const SOOT := Color("#2b2829")
const WRECK_PUFFS := 15
## How far under a hull's middle the ground it burns on is.
const WRECK_FOOT := 0.27
## How long a scorch mark takes to spread under a burst, as a share of its life.
const SCORCH_IN := 0.2
const SPRAY := Color("#eef7ff")
## Thrown water is blended, not added, and a shade of the sea: a column of
## pure white over bright water saturated into a blank.
const SPLASH := Color("#bcdcf0")
const WAKE := Color("#dff0ff")
const SHELL := Color("#3a3a3e")
const ROCKET_BODY := Color("#e9e6df")
const ROCKET_NOSE := Color("#c8402c")
const TORPEDO := Color("#2d3338")
## How long a barrel stays alight after a round leaves, as on the flat cut-in.
const FLASH_HOLD := 0.12
## How long a burst burns and its smoke hangs, in seconds.
const BURST_LIFE := 0.5
const SPARK_LIFE := 0.16
## A rocket's trail: how many puffs it leaves and how far apart, in flight.
const TRAIL_PUFFS := 16
const TRAIL_STEP := 0.022
const BLAST_STAGGER := 0.06
const SPLASH_PUFFS := 5
const WAKE_PUFFS := 8


## One side's volley: `from` its barrels (nearest the foe last), `targets` the
## foe's figures, fired at `fire` with rounds `flight` seconds in the air.
class Volley:
	var style: BattleStyle
	var from := PackedVector3Array()
	var targets := PackedVector3Array()
	var fire := 0.0
	var flight := 0.3
	var lobbed := false
	## The water's top under the target, for a torpedo's run and a splash; the
	## ground's under it otherwise.
	var floor_y := 0.0
	var wet := false
	var airborne := false
	## Whether the shot cost the target anything: a miss leaves no burst.
	var harmed := true

	func shots() -> int:
		return style.shots_per_figure * (2 if style.sustained else 1)

	func stagger() -> float:
		return minf(style.fire_stagger, 0.22 / maxf(from.size() - 1, 1.0))

	func progress(t: float, figure: int, shot: int) -> float:
		return CutinBallistics3D.round_progress(
			t, fire, flight, figure, shot, stagger(), style.sustained
		)


## Every barrel alight at `t`, and the light they throw.
static func draw_muzzles(fx: CutinFx3D, v: Volley, t: float, toward: Vector3) -> void:
	var radius := CutinBallistics3D.cells(v.style.muzzle) * 0.75
	if radius <= 0.0:
		return
	var lit := 0.0
	for f in v.from.size():
		var strength := 0.0
		for s in v.shots():
			var since := v.progress(t, f, s) * v.flight
			if since >= 0.0 and since < FLASH_HOLD:
				strength = maxf(strength, 1.0 - since / FLASH_HOLD)
		if strength <= 0.0:
			continue
		var at := v.from[f]
		var dir := (toward - at).normalized()
		var flicker := 0.8 + 0.2 * sin(t * 97.0 + f)
		fx.star(at, dir, radius * (0.6 + 0.6 * strength) * flicker, Color(v.style.tint, strength))
		fx.glow_ball(at, radius * 0.35 * strength, Color(FIRE_CORE, strength))
		lit = maxf(lit, strength)
	if lit > 0.0:
		fx.light(0, v.from[v.from.size() - 1], 2.2 * lit, v.style.tint)


## A puff of gun smoke off each heavy barrel, drifting up after the shot.
static func draw_gun_smoke(fx: CutinFx3D, v: Volley, t: float) -> void:
	if v.style.sustained or v.style.muzzle < 14.0:
		return
	for f in v.from.size():
		var since := t - (v.fire + f * v.stagger())
		if since <= 0.0 or since >= 0.6:
			continue
		var q := since / 0.6
		for k in 2:
			var at := CutinBallistics3D.puff(v.from[f], f * 4 + k, q, 0.35)
			fx.smoke_ball(at, 0.07 + 0.12 * q, Color(SMOKE_LIGHT, 0.55 * (1.0 - q)))


## Every round in the air at `t`.
static func draw_rounds(fx: CutinFx3D, v: Volley, t: float) -> void:
	var kind := v.style.projectile
	if kind == BattleStyle.NONE:
		return
	var peak := CutinBallistics3D.peak_of(v.style, v.lobbed)
	for f in v.from.size():
		for s in v.shots():
			var p := v.progress(t, f, s)
			if p <= 0.0 or p >= 1.0:
				continue
			var index := f * 8 + s
			var from := v.from[f]
			var to := CutinBallistics3D.hit_point(v.targets, index)
			if kind == BattleStyle.TORPEDO:
				from.y = v.floor_y
				to.y = v.floor_y
			elif kind == BattleStyle.BOMB:
				from += Vector3.DOWN * 0.12
			var at := CutinBallistics3D.path(kind, from, to, p, peak)
			var dir := CutinBallistics3D.heading(kind, from, to, p, peak)
			_round(
				fx,
				v,
				kind,
				at,
				dir,
				CutinBallistics3D.path(kind, from, to, maxf(p - 0.1, 0.0), peak),
				p
			)
			if kind == BattleStyle.ROCKET:
				_trail(fx, kind, from, to, p, peak, index)
			elif kind == BattleStyle.TORPEDO:
				_wake(fx, from, at, v.floor_y)


static func _round(
	fx: CutinFx3D, v: Volley, kind: StringName, at: Vector3, dir: Vector3, back: Vector3, p: float
) -> void:
	var tint := v.style.tint
	match kind:
		BattleStyle.TRACER, BattleStyle.FLAK:
			fx.streak(at - dir * 0.5, at, 0.055, Color(tint, 1.0))
			fx.glow_ball(at, 0.04, Color(FIRE_CORE, 1.0))
			if kind == BattleStyle.FLAK and p > 0.82:
				var q := (p - 0.82) / 0.18
				fx.glow_ball(at, 0.08 + 0.16 * q, Color(FIRE, 0.8 * (1.0 - q)))
				fx.smoke_ball(at, 0.06 + 0.14 * q, Color(SMOKE, 0.7))
		BattleStyle.SHELL:
			fx.solid_box(at, dir, Vector3(0.12, 0.06, 0.06), SHELL)
			fx.streak(back, at, 0.05, Color(tint, 0.55))
			fx.glow_ball(at - dir * 0.05, 0.04, Color(tint, 0.9))
		BattleStyle.ROCKET:
			fx.dart(at, dir, 0.28, 0.035, ROCKET_BODY, ROCKET_NOSE)
			fx.glow_ball(at - dir * 0.16, 0.035, Color(FIRE_CORE, 0.9))
			fx.glow_ball(at - dir * 0.2, 0.05, Color(FIRE, 0.75))
		BattleStyle.BOMB:
			fx.dart(at, dir, 0.24, 0.055, SHELL, SHELL)
			fx.solid_box(at - dir * 0.12, dir, Vector3(0.04, 0.14, 0.14), SHELL)
		BattleStyle.TORPEDO:
			fx.dart(at, dir, 0.36, 0.045, TORPEDO, TORPEDO)


## A rocket's smoke, laid where the rocket has been.
static func _trail(
	fx: CutinFx3D, kind: StringName, from: Vector3, to: Vector3, p: float, peak: float, index: int
) -> void:
	for k in range(1, TRAIL_PUFFS + 1):
		var q := p - k * TRAIL_STEP
		if q <= 0.0:
			break
		var at := CutinBallistics3D.path(kind, from, to, q, peak)
		var drift := Vector3(0.0, 0.015 * k, 0.0)
		var size := 0.035 + 0.01 * k + 0.015 * SquadFormation3D.scatter(index * 20 + k, 71)
		var fade := 1.0 - float(k) / (TRAIL_PUFFS + 1)
		fx.smoke_ball(at + drift, size, Color(SMOKE_LIGHT, 0.6 * fade))


## The white wake a torpedo draws on the surface over its run.
static func _wake(fx: CutinFx3D, from: Vector3, at: Vector3, water: float) -> void:
	var start := Vector3(from.x, water + 0.01, from.z)
	var head := Vector3(at.x, water + 0.01, at.z)
	for k in WAKE_PUFFS:
		var back := float(k) / WAKE_PUFFS
		var at_k := head.lerp(start, back * 0.6)
		fx.smoke_ball(at_k, 0.05 + 0.08 * back, Color(SPLASH, 0.55 * (1.0 - back)))


## What each landed round leaves on its target at `t`: a burst with smoke, chips
## and a kick of dirt or a column of spray for a heavy round; a stitch of sparks
## for a stream of small ones. A shot that cost nothing leaves nothing.
static func draw_impacts(fx: CutinFx3D, v: Volley, t: float) -> void:
	if not v.harmed or v.style.projectile == BattleStyle.NONE:
		return
	var burst := CutinBallistics3D.cells(v.style.impact_radius)
	var brightest := 0.0
	var centre := Vector3.ZERO
	for f in v.from.size():
		for s in v.shots():
			var since := (v.progress(t, f, s) - 1.0) * v.flight
			var index := f * 8 + s
			var at := CutinBallistics3D.hit_point(v.targets, index)
			if burst > 0.0 and since >= 0.0 and since < BURST_LIFE:
				_burst(fx, v, at, burst, since / BURST_LIFE, index)
				brightest = maxf(brightest, 1.0 - since / BURST_LIFE)
				centre = at
			elif burst <= 0.0 and since >= 0.0 and since < SPARK_LIFE:
				_sparks(fx, v, at, since / SPARK_LIFE, index)
				brightest = maxf(brightest, 0.5 * (1.0 - since / SPARK_LIFE))
				centre = at
	if brightest > 0.0:
		fx.light(1, centre + Vector3.UP * 0.3, 3.0 * brightest, FIRE)


static func _burst(
	fx: CutinFx3D, v: Volley, at: Vector3, radius: float, q: float, index: int
) -> void:
	var grow := 1.0 - pow(1.0 - q, 3.0)
	var fade := 1.0 - q
	var flare := clampf(1.0 - q * 2.2, 0.0, 1.0)
	fx.glow_ball(at, radius * (0.3 + 0.5 * grow), Color(fire_at(q * 2.0), 0.9 * flare))
	fx.glow_ball(at, radius * 0.3 * flare, Color(FIRE_CORE, flare))
	for k in 3:
		var puff := CutinBallistics3D.puff(at, index * 5 + k, q, radius * 1.2)
		fx.smoke_ball(puff, radius * (0.2 + 0.4 * grow), Color(smoke_at(q), 0.75 * fade))
	for k in v.style.impact_debris:
		var chip := CutinBallistics3D.debris(at, index * 7 + k, q, radius * 1.6)
		if v.wet:
			fx.smoke_ball(chip, radius * 0.09, Color(SPLASH, 0.7 * fade))
		else:
			var size := radius * (0.08 + 0.12 * SquadFormation3D.scatter(index * 7 + k, 91))
			fx.shard(chip, index * 7 + k, q, size, PLATE if k % 3 == 0 else SOIL)
	if not v.wet:
		_embers(fx, at, index, q, radius * 1.9, 9)
	if v.airborne:
		return
	var base := Vector3(at.x, v.floor_y, at.z)
	if v.wet:
		_splash(fx, base, radius, grow, fade, index)
	else:
		fx.stain(base, radius * 1.1, 0.6 * minf(q / SCORCH_IN, 1.0) * minf(fade * 3.0, 1.0), index)
		for k in 2:
			var kick := CutinBallistics3D.puff(base, index * 3 + k + 20, q, radius)
			fx.smoke_ball(kick, radius * (0.3 + 0.35 * grow), Color(DUST, 0.7 * fade))


## A column of spray thrown up where a round hits the water: a few jets of
## different heights, a crown of droplets and a ring spreading on the surface.
static func _splash(
	fx: CutinFx3D, base: Vector3, radius: float, grow: float, fade: float, index: int
) -> void:
	for k in 4:
		var turn := TAU * (k + SquadFormation3D.scatter(index * 4 + k, 101)) / 4.0
		var foot := base + Vector3(cos(turn), 0.0, sin(turn)) * radius * 0.25
		var tall := radius * (1.6 + 1.6 * SquadFormation3D.scatter(index * 4 + k, 102)) * grow
		for step in SPLASH_PUFFS:
			var up := float(step + 1) / SPLASH_PUFFS
			var size := radius * (0.22 - 0.1 * up) * (0.6 + 0.4 * grow)
			fx.smoke_ball(foot + Vector3.UP * tall * up, size, Color(SPLASH, 0.5 * fade))
	fx.ring(base + Vector3.UP * 0.01, radius * (0.4 + 1.2 * grow), 0.05, Color(SPRAY, 0.3 * fade))


## A fireball's colour `q` of the way through its life: a white-hot core, to
## orange, to deep red as it burns out.
static func fire_at(q: float) -> Color:
	var at := clampf(q, 0.0, 1.0)
	if at < 0.3:
		return FIRE_CORE.lerp(FIRE, at / 0.3)
	return FIRE.lerp(FIRE_DEEP, (at - 0.3) / 0.7)


## Smoke off a fire: dark and warm as it leaves the flame, cooling to grey.
static func smoke_at(q: float) -> Color:
	return SMOKE_WARM.lerp(SMOKE, smoothstep(0.0, 0.6, q))


## Burning flecks flung out of a blast, arcing and going out one by one.
static func _embers(
	fx: CutinFx3D, at: Vector3, index: int, q: float, reach: float, count: int
) -> void:
	for k in count:
		var seed_by := index * 23 + k
		var life := 0.45 + 0.55 * SquadFormation3D.scatter(seed_by, 131)
		var p := q / life
		if p <= 0.02 or p >= 1.0:
			continue
		var here := CutinBallistics3D.debris(at, seed_by, p, reach)
		var was := CutinBallistics3D.debris(at, seed_by, maxf(p - 0.018, 0.0), reach)
		fx.streak(was, here, 0.014, Color(EMBER, 1.0 - p * p))


## What stands over a burnt-out hull at `t`: a flame licking at it and a column of
## black smoke leaning off on the wind.
static func draw_wrecks(fx: CutinFx3D, wrecks: Array[Vector4], t: float) -> void:
	for i in wrecks.size():
		var at := Vector3(wrecks[i].x, wrecks[i].y, wrecks[i].z)
		var burnt := wrecks[i].w
		for k in WRECK_PUFFS:
			var climb := fposmod(t * 0.55 + float(k) / WRECK_PUFFS + i * 0.37, 1.0)
			var drift := Vector3(0.55 * climb * climb, 0.12 + 1.7 * climb, -0.12 * climb)
			drift.x += 0.09 * sin(climb * 7.0 + i)
			var dense := burnt * smoothstep(0.0, 0.14, climb) * (1.0 - climb)
			fx.smoke_ball(at + drift, 0.13 + 0.42 * climb, Color(SOOT, 0.72 * dense))
		var lick := 0.75 + 0.25 * sin(t * 23.0 + i * 2.0)
		fx.glow_ball(at + Vector3.UP * 0.12, 0.2 * burnt * lick, Color(FIRE, 0.8 * burnt))
		fx.stain(Vector3(at.x, at.y - WRECK_FOOT, at.z), 0.95 * burnt, 0.75, i + 60)


static func _sparks(fx: CutinFx3D, v: Volley, at: Vector3, q: float, index: int) -> void:
	for k in 4:
		var turn := TAU * SquadFormation3D.scatter(index * 4 + k, 81)
		var lift := SquadFormation3D.scatter(index * 4 + k, 82) * 0.8 + 0.2
		var dir := Vector3(cos(turn), lift, sin(turn)).normalized()
		var tip := at + dir * (0.08 + 0.22 * q)
		fx.streak(at + dir * 0.18 * q, tip, 0.025, Color(v.style.tint, 1.0 - q))
	fx.glow_ball(at, 0.06 * (1.0 - q), Color(FIRE_CORE, 1.0 - q))


## The blast that takes a whole squad, `p` of the way through the death beat:
## a fireball on every figure a beat apart, smoke climbing off them, chips
## flung wide and a shockwave rolling out over the ground.
static func draw_blast(
	fx: CutinFx3D, points: PackedVector3Array, p: float, floor_y: float, wet: bool, airborne: bool
) -> void:
	if p <= 0.0 or p >= 1.0 or points.is_empty():
		return
	var middle := Vector3.ZERO
	var dry := not wet and not airborne
	for i in points.size():
		middle += points[i]
		var q := clampf((p - i * BLAST_STAGGER) / (1.0 - BLAST_STAGGER * points.size()), 0.0, 1.0)
		if q <= 0.0 or q >= 1.0:
			continue
		var at := points[i]
		var grow := 1.0 - pow(1.0 - q, 2.5)
		var fade := 1.0 - q
		var burn := clampf(1.0 - (q - 0.35) / 0.5, 0.0, 1.0)
		fx.glow_ball(at + Vector3.UP * 0.25 * q, 0.3 + 0.7 * grow, Color(fire_at(q), 0.7 * burn))
		fx.glow_ball(
			at + Vector3.UP * 0.1 * q, 0.25 + 0.3 * grow, Color(fire_at(q * 0.5), 0.5 * burn)
		)
		fx.glow_ball(at, 0.35 * (1.0 - q), Color(FIRE_CORE, 0.6 * (1.0 - q)))
		for k in 5:
			var puff := CutinBallistics3D.puff(at, i * 9 + k, q, 1.3)
			var shade := Color(smoke_at(q), 0.8 * minf(1.0, fade * 1.8) * smoothstep(0.05, 0.3, q))
			fx.smoke_ball(puff, 0.2 + 0.5 * grow, shade)
		for k in 6:
			var chip := CutinBallistics3D.debris(at, i * 11 + k, q, 1.2)
			fx.shard(
				chip, i * 11 + k, q, 0.05 + 0.07 * SquadFormation3D.scatter(i * 11 + k, 92), PLATE
			)
		_embers(fx, at, i + 40, q, 2.0, 16)
		if dry:
			var foot := Vector3(at.x, floor_y, at.z)
			fx.stain(foot, 0.95, 0.8 * minf(q / SCORCH_IN, 1.0), i + 40)
	middle /= points.size()
	var wave := clampf(p / 0.6, 0.0, 1.0)
	if not airborne and wave < 1.0:
		var ground := Vector3(middle.x, floor_y + 0.02, middle.z)
		fx.ring(ground, 0.3 + 3.0 * wave, 0.08, Color(SPRAY if wet else FIRE, 0.25 * (1.0 - wave)))
	fx.light(1, middle + Vector3.UP * 0.5, 6.0 * (1.0 - p), FIRE)
