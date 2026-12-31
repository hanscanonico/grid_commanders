---
paths:
  - "scenes/**"
  - "autoload/**"
  - "assets/**"
  - "data/battle_anim/**"
  - "generators/sprites/**"
  - "generators/portraits/**"
  - "export_presets.cfg"
  - "docs/sprite_legibility.md"
  - "docs/mobile_soak.md"
---

# Presentation — designs of record

These are the `## Designs of record` entries of `CLAUDE.md` that own the board, the HUD, the
cut-ins, the menus, the art pipeline and the touch builds. Read the owning entry before an
architectural decision in its area; the plans themselves are under `.lavish/`, and the long
forms named in the root index are in `docs/design_record.md`.

- `game-speed-plan.html` — the game-speed setting GS1–GS3. D1: a device preference in
  `user://settings.cfg`, never the `MatchRequest` a launch is staged as and never a save. Standing
  invariant: **nothing under `core/` or `ai/` may import `GameSpeed` or read `Settings`** — pacing
  can never move an outcome, a save or a replay. Instant is an explicit branch, not an animation
  scale of zero. **The GS3 subjective retune landed from playtest (COM-226/230)**: the tiers are
  **Normal / Quick / Instant**, Normal carrying the old Slow's numbers, Quick the old Normal's and
  Slow dropped — a stored `slow` needs no migration, since `GameSpeed.by_id` answers a stranger with
  the default and the default is now the tier holding the numbers that preference asked for. COM-230
  is the other half: **the cut-in clock obeys the tier, and `CutscenePlayback` is the one place it
  does** — the two directors own beat sheets only, those sheets are authored in seconds at the
  default tier, and `GameSpeed.cutscene_rate()` states a tier as a *rate* on that clock rather than
  as `anim_scale` on the sheet, which would stretch a two-second exchange to six. Skip stays
  `t = total` at any rate, and Instant never reaches a cut-in at all.
- **Commander art is pixel art** (COM-269, 2026-09-08). The busts are authored on their own
  110x134 grid by `generators/portraits`, painted in **sixteen tones per bust**, and every
  finished raster is snapped onto them — there is no supersample and no downsample left in that
  pipeline. **How much of the board a tone is, is per material**: the army's six rungs are
  `generators/sprites`' own faction ramp and the gunmetal's two are its gunmetal ramp, rung for
  rung; skin's four and hair's three are off no board ramp at all — those bases and their value
  ladder are the portraits' own (`head.SKIN_BASES`, `hair.HAIR_BASES`, `light`), and only the
  **shaper** is shared, the board's `build_ramp` with its chroma curve, its hue rotation and its
  cool sky; the ink is off no ladder. Each of those clauses is pinned by
  `generators/portraits/tests/test_palette_mirror.py`. **Four of the army rungs are not the
  board's**, and `palette.BUST_RUNGS` is the one place that is said: gold's three lit rungs come
  off the funds gold, because the board's Gilded ramp is authored a band low on purpose and a coat
  painted on it is olive; Iron's field rung comes up to where every other army's sits, because
  Iron's is the inverted ramp and a window that dark puts three Iron faces under one black blob at
  chip size. Both are spent inside the sixteen.
  Two rules follow on this side. **`CommanderVisuals.ART_FILTER` is nearest** for a general's own
  art, and the bust and chip imports carry **no mip chain** — at a whole-number scale there is no
  level between the rungs to sample. `EMBLEM_FILTER` is the one exception: a 64px badge drawn at 22
  has no whole rung under it, it is geometry rather than pixels, and its import keeps
  `mipmaps/generate=true`.
  **The design system's three ink weights are two pens on this grid.** `canvas.INK_SILHOUETTE`
  / `INK_FEATURE` / `INK_DETAIL` are 4/3/2 design units and `pen` floors them onto the bust at
  2/1/1 pixels and onto the chip at 1/1/1, so feature and detail are the same single texel and
  stay apart by tone rather than by width. The art was authored against those pens and is not
  moving; `generators/portraits/tests/test_raster.py` measures all six so a change to the ladder
  or a divisor is caught.
  **No surface fits a bust freely**: it asks `CommanderVisuals.art_scale` for a whole-number rung
  and `CommanderBust` (`scenes/ui/commander_bust.gd`) draws it at exactly that, centred on both
  axes and falling to the field's top only when the art is taller than the field, so a field too
  short clips the chest rather than the chin or half a texel.
  **What "too small for a bust" means is measured off the art and stated once**, in
  `CommanderVisuals.WHOLE_BUST_FIELD` / `fits_whole_bust`: the drawing's full width, and every row
  down to `FACE_REGION`'s bottom edge — a narrower field clips both ears of a centred bust and a
  shorter one takes the chin. `CommanderBust` asks it against **the larger of the field's drawn size
  and its minimum** rather than the size a caller named, because the roster tile names none and
  learns its band a frame later. A surface too small for a bust draws the **baked face chip**
  (`assets/portraits/faces`, 31x31) — the same drawing repainted on the chip's own coarser grid,
  never the bust sampled down or cut up — and the empty seat has one like everybody else.
  `FACE_REGION` moved once, for the new grid; from here the rule is what it always was, the
  geometry moves and the rectangle does not — `generators/portraits` scrapes that rectangle out of
  `commander_visuals.gd` and measures every general's chin against it, so a rename fails loudly.
- `faction-identity-plan.html` — armies wear their commander's faction, FI1–FI3 shipped. D1:
  **identity is presentation-only** — the sim keeps its team ints; `scenes/common/side_identity.gd`
  (`SideIdentity`) resolves `team → {theme, display name, atlas row}` once per match from the
  commander picks and is the single authority every surface reads — ask it, never re-derive a
  side's colour or name. Its fallbacks are load-bearing and total: a no-CO match is
  board-identical to before factions. The atlas-row order (`0 neutral, 1 meridian, 2 aurora,
  3 iron, 4 verdant, 5 gold`) is a contract between `SideIdentity._ROW_FOR_KEY` and the art
  pipeline — since 2026-08-14 `generators/sprites`, whose `palette.FACTIONS` tuple mirrors it
  row for row and reads this game's own `CommanderVisuals` themes; the original "rows 0–2 stay
  byte-for-byte" clause retired with the PixVoxel art it froze. **That mirror is a test rather
  than a comment** — `generators/sprites/tests/test_palette_mirror.py`, run by `make sprites-test`,
  parses `commander_visuals.gd` and `side_identity.gd` and fails on the drifted key by name.
  **The generator lives at `generators/sprites` since 2026-08-28** and every "generator `<hash>`"
  citation below names a commit of the archived sibling repo, now also this repo's history through
  the subtree; a change to the art is an ordinary PR here from that date on.
  **A property column of that atlas is a transparent overlay** (generator `e26154e`, adopted
  2026-08-18): the building, its plinth and an opaque shadow (solid since the clause below), alpha
  everywhere else, so a
  city on road or beach no longer wears a baked green square. Two rules follow and neither is a
  per-cell judgement. **`TerrainDB.GROUND_ID` / `ground()` is the single answer to what is
  underneath** — the *default* ground everywhere, never a per-context one, because a map has one
  terrain per cell and the property *is* that terrain; inventing a context would be a map-format
  change. And **every surface that draws a property composes ground-then-building**:
  `BattleView.ground_layer` is a second `TileMapLayer` under `terrain_layer` painted only on
  property cells — under rather than instead, so the property keeps its cell in `terrain_layer`
  and `repaint_property`, `_last_seen_owner` and the fog pass are untouched — `MapThumbnail`
  answers `ground_region` beside `sheet_region` (and its `bake` must `blend_rect` the building,
  since `blit_rect` copies alpha and would punch the ground back out), `HudBottomBar` stacks two
  `TextureRect`s, and `LegibilityArt.board_cell` hands the composite an `under` cell. The
  out-of-bounds backdrop needed nothing: it already substitutes plains for a team-tinted cell.
  **`CutsceneScenery.cell_tint` skips `a == 0`** for the same reason — the capture cut-in's roof
  window is always aimed at a property column, and transparent pixels read as black dragged a city
  roof a third of the way to it. D5: **"Red"/"Blue" survive only as developer slot vocabulary** (the Balance Lab's
  `--red`/`--blue` grammar, identifiers, comments) — never on a screen a player sees.
- `tile-info-panel-plan.html` + `.lavish/hud/SPEC.md` — the tile info panel and the docked HUD
  (`HudTopBar`, `HudBottomBar` under `scenes/ui/`, built in code; `show_tile()` is the bottom
  bar's). Presentation-only; the fog/doctrine gate stays in `battle_view.gd`'s `refresh_panel`,
  which nulls units the viewer cannot see before the panel gets them. Every metric — bar heights,
  the pad and gap, the chip, the rule heights, the portrait, the two icons and the charge meter —
  plus the colour tokens and the shared builders (`hud_divider`, `hud_spacer`, `hud_label`) live in
  `UiTheme`: the bar scripts hardcode no colour and no size, which COM-98 made true of the size half
  as well. The bars' one metric disagreement resolved with it — `_PAD` was declared 7 on the top bar
  and 6 on the bottom, and the 6 had never reached a pixel, because `hud_spacer` floors a negative
  width at zero and each bar is inset by its own gap; one `HUD_PAD` of 7 is what both had always
  drawn. The terrain chip asks `BattleView` for the atlas and its cell size rather than mirroring
  them. `BoardCamera._apply_board_offset` is the **only writer**
  of `camera.offset` (the combat shake composes through `BoardCamera.shake_offset`), and both bars
  swallow the pointer (`MOUSE_FILTER_STOP`) so events can't fall through to cells rendered behind
  them.
- `battle-animations-plan.html` — the combat cut-in BA1–BA4, all shipped. **Long form:
  `docs/design_record.md` § `battle-animations-plan.html`** — the snapshot-field list and how COM-83
  arrived at it, the scenery departure's argument, the figure sheet's history, the ground-line
  measurement and the three solid-shadow readings with their moved-frame counts. D1: **the cut-in
  replays a snapshot, it computes nothing** — `core/` gained only snapshot fields on `CombatResult`
  (`attacker_hp_before` / `defender_hp_before` and their `_after` siblings, the two weapon slots the
  rules selected, `attacker_indirect`, and the two `_cover_stars`); `AttackRange` stays the one
  authority on who is indirect, `CombatResolver` on how much cover a cell actually gives, and
  `BattleStyleDB.for_weapon` the one map from a weapon to a style, none ever re-decided at replay
  time. D2: board art, blown up; nothing redrawn — with **one recorded departure, the cut-in's
  scenery**, where a terrain either *paves* the ground or *stands* on it, said by two presentation
  keys on `TerrainType` beside `atlas_col` (`cutin_ground` / `cutin_scenery`) and asked through
  `stands_in_cutin()`, never by terrain id; `tests/unit/test_terrain_db.gd` lints the pair together.
  D5: how a weapon looks is a `BattleStyle` under `data/battle_anim/`, `UnitType.battle_style` /
  `secondary_battle_style` are presentation keys like `atlas_col`, and no gameplay number may ever
  appear in a style. **An idle figure is that art minus the shadow the tile needed** —
  `UnitSprite.figure_texture_for` is the one way to ask for it,
  `assets/tiles/units_atlas_figures.png` and its frame-B sibling the sheets it cuts from, the pixels
  **subtracted by the generator** and never by a redraw or a colour-keyed shader in `scenes/`;
  `tests/unit/test_figure_sheet.gd` is the pin. **That subtract-only rule is the idle PAIR's alone**
  (animation-frames S4/S5): `units_atlas_figures_ko.png` and the `units_atlas_figures_fire.png`
  pair are *authored* art merely composed the same shadowless way, so `ko_figure_texture_for` and
  `fire_figure_texture_for` are their own accessors — but `UnitSprite._region_of` stays the one
  path to any of the five figure sheets, and `CutsceneSide` decides whether an authored cell may
  be shown. **The two authored clips gate opposite ways, and that is the fallback contract, not a
  quirk**: the KO cut is nulled for a flying unit (air authors no wreck in v1, so its columns
  carry a STANDING pose that must never be drawn as a casualty), while the fire pair is bound for
  every unit including the unarmed — the fire fallback is taken PER FRAME (FIRE_A → A,
  FIRE_B → B), so `apc`/`t_copter`/`lander` carry their own idle pair byte for byte, bob included,
  and an attacker's fire window may open on any unit without asking whether it carries a gun.
  `generators/sprites/docs/move_clip.md` owns the manifest side of that split.
  **`UnitSprite.CELL_GROUND_PX` (7) is the cell's ground line, and it is not the cell's bottom
  edge** — it is where a cut-in centres its own contact
  ellipse. **Only what is AIRBORNE casts** (COM-270, 2026-09-09): the generator's
  `sun.casts_shadow` is the one statement of it, a unit standing on the tile and a hull in the water
  are drawn flat — the ships' displacement ellipse went with it, a hull reading by waterline foam,
  wake and bow wave — and **the air units' cast shadow and the buildings' drop shadow are SOLID**,
  measured through the board's own sampling rather than argued. The tone and the parity are the
  generator's alone: there is no shadow tone and no parity anywhere in `scenes/`, which is what
  keeps the figure sheet's subtraction exact.
  **The beat sheet is `CombatBeats` and it is Node-free** (2026-08-31):
  `scenes/battle/cutscene/combat_beats.gd`, a `RefCounted` whose
  `plan(result, atk_style, def_style, tail, rate)` is pure, is **the single statement of what
  windows exist and when** — nothing else under `scenes/battle/cutscene/` computes one, and
  `tests/unit/test_combat_beats.gd` is the first check the cut-in's timing has ever had without a
  scene. It added an **arrive** beat (0.20 → 0.34, opening where the wipe's own inward slide *ends*,
  since two opposed translations on one axis make the squad jerk) and a **per-weapon aim** beat
  whose *length* is `BattleStyle.aim_seconds`; `aim_lift` and `aim_pitch` are **two** signed scalars
  rather than one reinterpreted per domain. The recoil ramp ends as the barrel lights and runs back
  `max(0.4 × aim, 0.10)`, allowed to open inside the arrive. The **casualty** beat gates the
  counter (`settled = max(impact.y, casualty.y)`) and its tail is flat and capped at two steps —
  0 / +0.10 / +0.20 — so a single loss **does** cost 0.10 s and four figures buy only ~0.10 s more
  than one; multi-figure losses read *better*, not fully, and the lever if playtest disagrees is a
  third cap step, never the uncapped per-figure form.
  **The streak lever's shape is now recorded correctly**: `CutsceneDirector._process` advances the
  clock by `delta * speed`, so `cutscene.speed` is a **global rate over the whole sheet** and
  compresses the volley, the impact and the HP tick along with everything else — only `tail_scale`
  is selective, and it takes the closing hold and wipe. The claim that the lever spares the volley
  and the impact was false and is not to be re-recorded. The one beat defended is the wind-up:
  `CombatBeats.aim_stretch` multiplies it by `max(1, rate / AIM_RATE_CEILING)` (ceiling 1.5), so a
  style's *real* wind-up floors at `aim_seconds / 1.5`. `rate` is read **once** in
  `CombatCutscene._pose` before `run()` — a per-frame read would re-plan the sheet mid-run — and
  `FastForward` is deliberately out of it. Long form, with the budget table, the pose constants and
  the rejected mechanisms: `docs/design_record.md` § `battle-animations-plan.html`.
  **The howitzer is a seventh signature** (2026-09-01): `data/battle_anim/artillery.tres`, named by
  Artillery and Battleship, since `battle_style` is a presentation key like `atlas_col` and the
  split moved no rule and no stat. Its `arc` is **62, not 90**, because artillery is always indirect
  and what is drawn is `arc × INDIRECT_LOB` — 93 px, inside the band. It fires at 0.62, which is
  **after the frame `VOLLEY_POSE` used to take**, so that constant is re-measured to **0.633**,
  between the howitzer's barrel lighting and small arms' stream arriving at 0.6465; the cannon's
  flash going out at 0.62 is what gives way, no value holding both, and a round in flight is what
  the frame exists for. Four look scalars ship with it — `fire_stagger`, `arrive_scale`, `dust`,
  `impact_debris` (capped at 5) — and **`small_arms` and `autocannon` are told apart by cadence, not
  by wind-up length**; widening their 0.06/0.09 to compensate is the rejected answer.
  **Since S1 (2026-09-01, animation-frames) `_style_pose` copies `arrive_scale` and `dust` from
  the style** — the literals are gone — and `_on_foot()` keys off `dust > FOOT_DUST`. One rule
  governs which style that is: **a chassis arrives as itself.** The arrival scalars are always the
  unit's own primary (`CombatCutscene._chassis_style`, the one read); everything about the *shot* —
  projectile, aim scalars, tint, muzzle, cadence, chip label — stays with the slot the rules
  resolved. Otherwise a hull's arrival changes with its target, since a tank shelled by artillery
  resolves no slot at all and a tank firing on infantry resolves its `small_arms` secondary, and
  both trudged in on foot. Three splits ride with it, presentation keys only on the artillery
  split's precedent, and none of the three changes a name-plate chip: **`pintle`** off `small_arms`
  at dust 0.3 for Recon (label still `MG`), **`bazooka`** off `rocket` at 0.15 for Mech's shoulder
  tube, so a foot squad marches (label still `MISSILE`; Rockets and Missiles keep `rocket` at 0.4),
  and **`convoy`** off `unarmed` at 0.35 for the APC, so the one land hull with no weapon still
  rolls — the silent fallback itself is untouched, `BattleStyleDB.unarmed()` and `unarmed.tres`
  being one answer. Autocannon's 0.25 nudge is the fourth. `test_battle_styles.gd` is the gate:
  every land unit sits under `FOOT_DUST` exactly when it walks.
  Two more S1 seams: **how many figures a casualty window was sized for is
  CombatBeats' answer** (`def_lost`/`atk_lost`, copied onto `CutsceneSide.casualty_lost`), never
  re-derived from squad counts; and `muzzle_points()` composes the full standing pose — the
  wind-up's shear at the mouth's height included — so the flash rides the drawn barrel.
- `capture-animation-plan.html` — the capture cut-in CP1–CP3, the combat cut-in's structural
  sibling: same D1 (replays a snapshot), same gate (`capturing`, Instant, viewer visibility via
  `BattlePerspective`). `core/` gained only the `CaptureCommand.result` snapshot; the mash chips
  are a presentation split of `points_before − points_after`, never a call back into
  `capture_strength`; the property flip is a `SideIdentity.atlas_row` swap. Deliberately does not
  tier-scale (structural parity with the combat sibling). Faction tinting for its buildings and
  all art families has one authority — the generator's faction ramps, read from
  `CommanderVisuals` (see `assets/LICENSES.md` "Board sprites — generated").
- `range-preview-plan.html` — the range preview RP1–RP3, shipped. D1: **the fire ring is the
  single authority's geometry, never a second opinion** — `AttackRange.threat_cells` /
  `firing_cells` / `ring_cells` in `core/rules/` own "every cell a unit could bring under fire
  this turn", and `ai/threat_map.gd` is rebuilt on them (keeping only its dry/unarmed filter and
  per-enemy attribution), so the red overlay and the planner's fear are one computation. That one
  computation answers for two sets of eyes: `MovementResolver.reachable` takes a `sight_team`
  (default `MOVER_SIGHT`, threaded down through `firing_cells` / `threat_cells`) naming whose
  knowledge of **occupancy** fills it — the planner and every committed move keyed to the mover's
  own sight, a preview of **another side's** unit keyed to the **viewer's**, because a
  fill keyed to the mover is walled by the units that mover can see and planned through the ones it
  cannot, so a previewed silhouette alone would report which of the viewer's own pieces that unit
  has spotted (COM-57). Terrain, budget and doctrine stay the mover's throughout. So this slice
  does reach into `core/` and that parameter is the whole of it — a second, fog-redacted board for
  the fill to walk is still the rejected answer. Everything else is presentation, gated by the same
  `perspective.can_see_unit` fog rule targeting uses and then masked to scouted ground by
  `BattlePerspective._viewer_safe`; `make screenshot` stays byte-stable.
  **The fire paint is an opaque red edge round the fired-at set, with no fill** (playtest ED-24,
  2026-10-02): a translucent wash took its hue from the ground — orange on grass, purple on water
  and bridges — and tinted the mint reach under it, so `BattleOverlays.paint_attack` keys each
  cell's tile to its eight neighbours and draws only the outline. A denser wash is the rejected
  answer: it hid the reach and the targets' sprites.
- **Field overlays** (no plan artifact; the *Field Overlays* design handoff, and this entry is its
  record) — the threat lens, the arrowed movement path and the capture pip. **Nothing under `core/`
  or `ai/` was touched, because the handoff's rules helpers already existed**: its `threat()` /
  `ring()` / `pathTo()` are `AttackRange.threat_cells` / `ring_cells` and
  `MovementResolver.Reach.path_to`, same indirect rule and all. So the whole slice is presentation,
  and its four decisions are:
  D1: **the lens is a union over the one per-unit authority, never a second walk** —
  `BattlePerspective.all_threat_overlay_cells` calls `threat_overlay_cells` once per hostile unit
  the viewer can see, so it inherits both the sight rule the fill is keyed to and the scouted-ground
  mask, and the range preview's D1 keeps holding without being restated. It repaints from
  `Battle.refresh_fog`, the pass that already reruns after every committed command and turn change,
  and costs nothing while the lens is down. It belongs to no unit and no selection: nothing clears
  it but the player, because a lens that switched itself off when a unit was picked up would be off
  exactly when the question it answers is being asked.
  D2: **the lens gets its own layer, striped** — `attack_layer` is already two things (R's fire ring
  *and* the pickable targets during `TARGETING`), so a lens sharing it would either erase a target
  list or be mistaken for one. `T` raises it; `R` still shows one unit's ring, indirect units
  included, which is why the handoff's separate min–max ring needed no code at all.
  **`R` answers from rest as well as from a unit in hand** (added after this entry): with nothing
  selected it reads the cell under the cursor **through `_enter_preview`**, so the ring costs one
  key rather than a confirm and then `R`, and every unit a click may only inspect — an enemy's, one
  of ours that has already acted — is one press away. Routing it through the preview rather than
  painting from IDLE is the whole of the decision: `R` then inherits the click's `can_see_unit`
  gate (it can no more probe fog than a click can), the ring cannot outlive its subject, and `ESC`
  keeps meaning what it meant. **The cursor names the subject in both rest states, not just IDLE**:
  from a preview `R` already put up, a cursor that has walked onto a *different* visible unit
  re-enters the preview on that one rather than toggling the last one's ring off — otherwise
  scanning a second unit costs `ESC` and then `R`, which is the two presses this whole entry exists
  to retire, and the ring outlives its subject exactly as the preview route promises it cannot. A
  cursor still on the same unit keeps the momentary-lens toggle, and a unit in hand
  (`UNIT_SELECTED`) is untouched: there the cursor is planning a move, not scanning, so `R` stays
  that unit's ring and a plain toggle. Because `R` now does the same thing in every board
  context, it is stated **once as a chip beside `T`'s** (`ControlHints.RANGE_CHIP`, lit while
  the ring is up) and is gone from the two legends that named it — `IDLE`'s was already at
  `MAX_CHARS` and could never have carried it. `Battle._range_shown` is setter-backed for that
  chip, the same shape as
  `Battle.state`'s: half a dozen sites clear the ring, and a chip only some of them told would
  advertise one that is not on the board. Nothing under `core/` moved; `scenes/battle/`'s
  `enemy_range_preview` smoke scenario is the gate, walking both units from rest.
  D3: **`scenes/battle/battle_overlays.gd` (`BattleOverlays`) owns the transient paint** — reach,
  fire, threat, route, capture chips — and `BattleView` keeps the board itself. The split is what
  the `max-public-methods` ratchet bought rather than a raise; ask `overlays` for anything laid
  *over* the board and `view` for the board.
  D4: **the two board marks are drawn, and every number in them was handed over.** `PathArrow`
  splits into a pure `segments(path)` (checked by `tests/unit/test_path_arrow.gd`, no scene) and a
  `_draw` that only paints what it returns; `CapturePips` is dumb like `UnitSprite` and never calls
  back into `capture_strength` — `BattleOverlays.show_capture_pips` puts `GameState.capture_progress`
  through the same fog gate the board uses and hands the result over (the gate sat in `Battle` until
  the objective marks paid for themselves by giving it to the class that owns the paint). Both wear
  outlined marks rather than filled panels: the
  handoff's ink chip is trim on its 44px tile and covers the building being captured on this
  board's 16. Every captured battle frame shifts, because the threat chip is permanent top-bar
  chrome and so is in all of them; the `capture` and new `field_overlays` frames additionally move
  on the board itself, the path no longer being a yellow polyline and capturing tiles now carrying
  a pip.
- **The zoom ladder is integers above its floor**, and the animation milestone's nine slices (no
  plan artifact; this entry is its record). **Long form: `docs/design_record.md` § The zoom ladder
  and the animation milestone** — the crawling-edge diagnosis, the playtest that overruled half of
  the first slice, every slice's measurements and moved-frame counts, and the rejected mechanisms.
  The board is sampled with nearest filtering, so a rung that is not a whole number of screen pixels
  per world pixel drops and doubles rows, and which rows it drops moves as the camera pans.
  **`BattleZoom` is the one statement of what rungs exist** — `rungs_for` is the ladder a board
  offers and `floor_for` its furthest-out rung, so `BoardCamera.min_zoom` asks rather than deriving
  a second answer; `set_zoom` settles on the nearest rung and a press steps one place, so nothing
  else can invent a level. **A playtest has since overruled half of that slice**:
  `window/stretch/scale_mode` is back off and the floor rung is the fit-whole one again, fractional,
  with every rung above it still whole — so a board the default rung fits inside is *fought* on
  whole rungs, and `boot_camp` and `quartet`, whose fit rung sits above the default, play on a
  fractional one. `tests/unit/test_texel_stability.gd` is the gate and states both weakenings and
  `scale_mode`'s absence in its own header, so re-forcing either is a decision rather than a drift.
  The remaining slices are all presentation and none touches `core/` or `ai/`.
  **The second slice parks the board on whole screen pixels**, four decisions: **A1** a continuous
  zoom is played on a rendered still, never on the camera (`scenes/battle/board_punch.gd`,
  `BoardPunch`, clipped to the band and best-effort; `camera.zoom` is now a rung and nothing else,
  and a `SubViewport` around the cut-in layer is the rejected mechanism); **A2** the board docks on
  a whole screen pixel (`MobileDock.board_lift_px()`, a lift of 12, the odd pixel to the bottom);
  **A3** the camera lands on the cell rather than gliding to it (no `position_smoothing`); **A4** an
  atlas cell is drawn on whole texels (`CaptureStage.FIGURE_PX` is `UnitSprite.SPRITE_W` and the
  draw origin is rounded — the mash squash is deliberately untouched, being drawn shapes rather than
  sampled texels).
  **The third slice is the board's ambient beat**, a two-frame flip over
  `assets/tiles/units_atlas_b.png` and nothing more: the beat is a **wall clock, not an
  accumulator**, **Instant is a still board and a capture is pinned**, and `UnitSprite.animates` is
  deleted so every sprite processes. `tests/unit/test_ambient_frames.gd` pins the sheets cell by
  cell on *drawn* pixels rather than bytes.
  **The fourth slice is the on-map muzzle flash** — `scenes/battle/muzzle_flash.gd` (`MuzzleFlash`),
  a dumb drawer in the `CapturePips` idiom posed by `BattleAnimator._flash_muzzle`, sized and tinted
  from the `BattleStyle` the result's own weapon slot names through `BattleStyleDB.shared()` so the
  cut-in and the board read one registry. **It obeys the cut-in's fog rule, both combatants
  visible**, and Instant draws nothing.
  **The board moments that used to snap got their flourishes (animation-frames S7, 2026-09-03)**,
  and every one hangs off a seam that already existed. **`MuzzleFlash.draw_star` is the one star
  the board draws** — the shot's flash, `scenes/battle/death_blast.gd` (`DeathBlast`) over a kill
  and `CapturePips`' flip flash all pose it, so nothing holds a second opinion about how thick an
  outlined mark is. `DeathBlast` and `scenes/battle/damage_callout.gd` (`DamageCallout`) are dumb
  in the same idiom: **the tint and the amount are the `CombatResult`'s own weapon slot and
  snapshot** (`BattleStyleDB.shared().for_weapon`, `defender_hp_before − defender_hp_after`),
  never re-decided, and both hang off `animate_combat`'s **existing** cut-in-gating branch rather
  than a second visibility condition — the map path's number exists because the cut-in prints its
  own and the board never did. Fog is `perspective.can_see_unit` on both combatants, the muzzle
  flash's rule again. **The flip flash rides `BattleView.property_flipped`**, emitted by
  `repaint_property` behind its `can_see_cell` early return, which is what honours the fog-deferred
  path: a capture finished out of sight flashes when the viewer scouts it, not when the sim
  recorded it. `BattleAnimator` poses `CapturePips` for that flash directly, so the pips are the
  one overlay node with two drivers — `BattleOverlays.show_capture_pips` for the progress badges
  (D3/D4 above, unchanged), the animator for the flash — and it runs one tween per cell, since a
  single repaint pass can flip many properties at once. **Cargo goes down with its transport**:
  `BattleView.drop_cargo_of` parts with the riders as the hull's own fade begins, where
  `sync_sprites` used to free them with none a whole fade later; the cut-in path pays the same debt
  through `sync_sprites`' new fade argument, the cut-in having shown no rider dying. **Every new duration is the tier's** —
  `GameSpeed.build_rise_seconds()` and `flag_flip_seconds()` — and every new tween short-circuits
  at `seconds <= 0`, which is the whole of Instant here; the acted scrim's `fade` uniform and the
  HP badge's punch read `Settings.speed.instant` directly instead, `refresh()` having no
  animator-threaded duration to take (`UnitSprite.SCRIM_FADE_SECONDS` states it). All of it is
  fire-and-forget: **the pipeline's apply path gains no `await`**.
  **The board's quiet moments got bodies (2026-09-29)**, four more snaps retired through seams
  that already existed, all presentation. **The unit in hand marches on the spot** — the move
  clip without the walk — from the pick-up to the order: `BattleView.hold` is the one writer of
  `UnitSprite.in_hand`, Battle picks up in `_select` and puts down in `clear_selection`, and the
  pipeline lets go the moment a command passes validation, so a unit carries its order out at
  rest. `UnitSprite.marches` is the clip policy and `BoardBeat.still()` — a pinned capture or
  Instant — parks a held unit, so no captured frame depends on who was picked up. **The map
  path's exchange has bodies**: a direct shot lunges at its target, a lobbed one kicks back from
  it (the snapshot's `attacker_indirect`; a counter never lobs), and the struck unit flinches —
  pushed along `UnitSprite.step_toward`'s dominant axis, over the hit flash's own two halves,
  under `_flash_muzzle`'s both-seen fog rule. **A rider boards and steps off**: `settle_move`
  fades a unit whose move ended aboard into its hull — a fade and never a sink, because the units
  layer is y-sorted and a rider drawn lower than its hull steps out in front of it — and a
  dropped rider walks its one leg off the transport through `animate_path`, fading in, only where
  both the hull and the landing are seen. That step is the one new `await`, beside the walk the
  pipeline already awaits. Every duration is one the tier already answers (`flash_in_seconds`,
  `flash_out_seconds`, `move_step_seconds`), so Instant moves nothing and no tier number was
  added.
  **The fifth slice is the 64x96 unit cell** — `UnitSprite.SPRITE_H` is 96 with every vertical
  landmark measured up from the cell's **bottom** edge, so the extra rows are sky and an unraised
  unit is byte-identical. **The headroom is spent on MASS, not height** (`docs/density_128.md`), and
  **a square icon slot shows the tile, not the cell** (`UnitSprite.tile_texture_for`); each cut-in
  carries a `FIGURE_H` beside its `FIGURE_PX`, pinned by `tests/unit/test_texel_stability.gd`.
  **The sixth slice is the animation install, the board's new ambient baseline**:
  **`scenes/battle/board_beat.gd` (`BoardBeat`) is the one clock every looping sheet reads** — the
  cadences it opened with (`AMBIENT_MS` 500, `MOVE_MS` 160, `SEA_MS` 900, deliberately not multiples
  of one another; S9's two below joined them), the frozen pin and the Instant rule, Node-free
  statics so a beat is checkable without a scene. **The constants stay hardcoded and
  `assets/tiles/anim.json` is *pinned*, never read at runtime**,
  `tests/unit/test_anim_manifest.gd` the one place it is consumed. **The legibility ruler
  read a REGRESSION** against the previous art; nothing was tuned in response, and it was **answered
  in the generator by the animation-frames plan's S8** (a board-scale contour band, no game code) —
  `docs/sprite_legibility.md`'s 2026-09-01 re-read is the record, and no baseline cell fails on
  purpose any more.
  **The seventh slice is the sea's swell**, and it costs one pointer:
  **`TerrainAutotiles.sheet_path(family, frame)` is the filename authority**, as it is for every
  other sheet, and frame 0 is what every surface has always read — the miniature and the legibility
  ruler are deliberately unedited, a time frame being another axis. **`scenes/battle/sea_beat.gd`
  (`SeaBeat`) is where the tick lands**, handed its source by `BattleView`, and the backdrop and the
  property ground swell by construction.
  **Rivers and shoals joined the sea's swell (animation-frames S9, 2026-09-03)**, the same idiom on
  the two remaining water families: a second sheet, only the moving tone changed, frame 0 the sheet
  every static surface has always read. `TerrainAutotiles.sheet_path`'s sea special-case retired
  into **`FRAME_B_PATHS`, a per-family frame table** (`SEA_B_PATH` is gone), and `SeaBeat.attach`
  generalised to `(parent, source, family, period_ms)` **keeping the class's name** — the sea was
  its first user, and a rename would have touched every doc and comment that already says "the
  sea's swell" for no behaviour change, where a sibling class per family would have been three
  copies of the same eight lines. `BattleView._ANIMATED_TERRAIN` is the one place a family is
  matched to its cadence, looping `SeaBeat.attach` over it rather than three call sites. Two new
  `BoardBeat` cadences, both disjoint from the other three and from each other: `RIVER_MS` 700,
  `SHOAL_MS` 1150 — `tests/unit/test_board_beat.gd` is the exhaustive pairwise check over all five
  now, rather than trusting each clip's own file to have covered every pair between them.
  A river's flow streaks slide **`RIVER_GLINT_SLIDE`** (4px, one board texel) along the arm they run
  on, a straight addition rather than the sea's wrap — a connection-keyed cell's own channel geometry
  leaves every streak enough clearance in its arm, so nothing needs `_slide_x`'s interior-band wrap.
  A shoal's foam shimmers instead: `_draw_shore`'s `slide` offsets only the coordinate `_foam_run`
  reads, never the one the water/sand boundary is drawn from, so the shoreline itself cannot move
  and only the foam toggles. `generators/sprites/tests/test_river_frames.py` and
  `test_shoal_frames.py` are the sea-frames suite's pattern, cloned per family over the sixteen
  connection masks rather than the sea's three phases. Game-side, `test_terrain_autotiles_beat.gd`
  is the sea's own beat suite (split out of `test_terrain_autotiles_water.gd`, which was already
  near the public-method ceiling) grown to cover all three families' frame cuts, cadences, pins and
  Instant. No woods canopy: the plan's own hesitancy stands as a follow-up, never drawn.
  **The eighth slice is the move clip**, played for exactly the length of
  `BattleAnimator.animate_path`'s tween. **It is a clip, not a second beat** —
  `UnitSprite._sheet_path(frame)` is the one answer to which sheet a sprite draws from, so no repaint
  mid-walk snaps a striding unit back to parked. **The clip's lifetime is the tween's, and since
  2026-08-29 its cadence is the tween's tier** — `BoardBeat.move_ms()` over
  `GameSpeed.clip_period_ms` restates `MOVE_MS` at the tier being played (160 ms at Normal, 107 at
  Quick); `MOVE_MS` itself stays the authored constant the manifest is held against, and the
  ambient beat and the sea's swell stay authored. **The sheets face screen-left and a rightward
  step mirrors them** — `UnitSprite.facing_for(delta, was)`
  is that policy, a purely vertical leg holds the previous facing, and facing is never set in
  `refresh()`. **The mirror is the CLIP'S and ends with it**: it was the ambient pair's off-centre
  cast shadow that bought that rule, and since COM-270 the ground casts nothing to swing, so what
  keeps it is art consistency — a parked unit faces the way the sheets are drawn. An unauthored unit
  needs no fallback code; `tests/unit/test_move_frames.gd` pins the rest of it.
  **The move clip grew from two frames to four (animation-frames S6, 2026-09-02)**, the plan's one
  structural slice: **`BoardBeat.frame_at`/`frame` took a defaulted `frames := 2` parameter**, so
  every ambient/sea call site reads unchanged, and **`UnitSprite._sheet_path(frame)` indexes a
  per-clip array** (`UNITS_ATLAS_SHEETS`, two entries; `UNITS_ATLAS_MOVE_SHEETS`, four —
  `units_atlas_move_c.png` / `_d.png` the new pair) rather than a ternary, with `_frame_count()`
  sized off whichever array is playing. The gait cadence (`MOVE_MS` 160) is unchanged, so the full
  cycle is 640 ms; `Instant` and the capture pin still land on frame A by construction, since both
  route through `BoardBeat.frozen`/`Settings.speed.instant` before the frame count is ever asked.
  On the generator side `units.pose.beat(pose)` changed shape with it: it answers a POSITION in the
  pose's own clip (0/1 ambient, 0-3 move) rather than a boolean, so a rotor disc can key a four-tick
  table off it directly (`parts.BLADES`) and a builder that only ever had one delta to repeat asks
  `beat(pose) % 2` for the old two-key alternation. **MOVE_A and MOVE_B stay the shipped art, pixel
  for pixel, in every family** — the legibility ratchet already holds a verdict on both, and moving
  either costs already-passing cells for no claim this slice makes about them — so every new thing a
  family has to say lives on MOVE_C and MOVE_D alone. Three readings, all pinned by
  `generators/sprites/tests/test_clips.py GaitPhases`: the **foot pair** (`infantry`, `mech`) earns a
  genuine four-key gait, but the two builders spend the constraint differently — `infantry`'s
  `beat(pose)` swaps the lead leg at index 1 and back at index 3 (`far` on the two middle frames,
  `near` on the two outer ones), so its own cycle already reads contact-L / passing / contact-R /
  passing across all four keys, while `mech`'s scissor has no passing key at all until S6
  (MOVE_A/MOVE_B are its shipped instant swap, `swing=1` then `swing=6`), so MOVE_C and MOVE_D are
  two PASSING steps back to back — `_mech_legs(m, gather=1)` then `gather=2`, two magnitudes rather
  than one repeated, since the pair sits between two already-fixed contacts and has to read as two
  distinct steps entirely on its own; the negative sign (gathered forward) was measured and dropped,
  reading closer to the rifleman's own silhouette than to the trooper's
  (`generators/sprites/tests/test_board_read.py Silhouette`). The **five tracked hulls** (`tank`, `md_tank`, `anti_air`,
  `artillery`, `apc`) keep their two-key chassis attitude (`beat(pose) % 2`) and gain a genuine
  quarter-phase tread step instead — `parts._track`'s link stripe steps `2 * phase` rather than
  `4 * phase`, with `_tread_phase` holding MOVE_A/MOVE_B at the exact two quarters they always stood
  at and handing MOVE_C/MOVE_D the two quarters between them, so the move clip's four visit all four
  quarter-positions of the run's own period once a cycle. Visiting all four is the claim, not a
  one-way lap: the two pinned quarters (2 and 0) sit a half-period apart, which rules out both
  monotone 4-cycles, so the sequence is 2, 0, 1, 3 and its single unambiguous `+1` step is what
  carries direction — a later slice free to move MOVE_A/MOVE_B could buy the lap. The **two
  copters** (`b_copter`,
  `t_copter`) read a real four-tick rotor off the same `beat(pose)` index, `parts.BLADES` grown from
  two ticks to four by the construction `_BLADE_B` already used from `_BLADE_A` — with ONE
  exception that must survive any later tick: `_BLADE_D` advances only the outer four points and
  HOLDS index 2 at `_BLADE_C`'s value, because `_rotor` turns that delta 90 degrees onto the
  clipped arm (`t_copter`'s tandem, `arm[:-2]`) where the naive fifth point opens a three-voxel gap
  and strands a rung-1 texel (`parts.py` states the measurement); every other family
  — wheeled (`recon`, `rockets`, `missiles`), the two fixed-wing jets and the four sea hulls —
  interpolates its existing two-frame motion across the extra pair (`GaitPhases.REUSED`), MOVE_C and
  MOVE_D byte-identical to MOVE_A and MOVE_B. `b_copter`'s S5-deferred fire-window rotor freeze is
  untouched: `beat`'s table answers FIRE_A and FIRE_B both 0, so the contour budget that deferred it
  (52.48% against the 52% bar) never re-opens.
  **The ninth slice is the cut-ins' idle beat** — `UnitSprite.figure_texture_for` grew a
  **defaulted** `frame` and stays the one way to ask for a figure, and
  **`BoardBeat.frame_at(period_ms, elapsed_ms)` is the arithmetic, read off the director's own `t`
  rather than the wall clock**, so a posed still and a skip both land on a fixed pose. The board's
  two stills stay `frame`'s and do not reach in.
  **Since 2026-08-29 the legibility ruler reads every STANDING unit sheet** — six then, eight since
  S6 grew the move clip (the two authored cut-in clips, S4's KO sheet and S5's fire pair, are
  deliberately out — the ruler asks how a standing figure separates from its ground, and neither a
  wreck nor a machine at full recoil is standing at rest):
  a `frame` axis names a clip and a beat (`idle_a`/`idle_b` and the gait's `walk_a`–`walk_d`), the
  view says which
  file draws it — the board's
  own cells, the cut-in's shadow-subtracted pair — and every report row and `--dump` key carries it
  (`LegibilityArt.BOARD_SHEETS` / `CUTIN_SHEETS`, `docs/sprite_legibility.md`'s 2026-09-02
  re-read). The sea's swell frames stay out, a *time* frame still being another axis.
- **The next-ready-unit key** (no plan artifact; the long form is `docs/design_record.md` § The zoom
  ladder and the animation milestone, where the index carried it) — `N` walks the cursor to the next
  unit on the side in hand that has not acted, so the last one is never hunted across a 49×32 board.
  **`scenes/battle/ready_units.gd` (`ReadyUnits`) is the one authority for who can still act and for
  the order they are walked in** — `of()` is the list the End Turn guard prints and `after()` is the
  step through it, one reading order (`precedes`) stated once; Node-free statics, so the walk is
  checked without a scene (`tests/unit/test_ready_units.gd`). **It moves the cursor and nothing
  else**: selecting stays the player's confirm press, no command is issued, nothing under `core/`
  learns it happened, and a board with nothing ready gets the ordinary `ActionFeedback` refusal
  rather than a dead key. Live in `IDLE` and `PREVIEW` only — never with a unit in hand, never over
  a computer turn, a replay or the guard. The guard's Review button is the same call, so pressing it
  repeatedly walks the list. Stated as a chip beside `T`, `R` and `O` (`ControlHints.NEXT_CHIP`)
  with **no lit state**, a jump not being a way of looking at the board.
- `menu-revamp-plan.html` — main-menu and commander-select redress MN1–MN3, shipped. D1:
  **design-system tokens live in one code authority, `scenes/common/ui_theme.gd` (`UiTheme`),
  never a `.tres` Theme** — it re-exports colours that already have an authority (faction hues,
  cream/ink) so there is exactly one value per colour. `scenes/ui/ui_kit.gd` (`UiKit`) is its
  sibling and the split is what each answers: `UiTheme` owns the *recipe* — a colour, a size, a
  stylebox — and `UiKit` owns the *widget* built from it (the padded box, the micro-label, the
  divider, the action button, the segmented control, the toggle row, the identity chip), so a
  screen assembles rather than draws. Two files because the kit depends on `Tooltip` and because
  `UiTheme` sits at the repo's public-method ceiling; a widget a screen keeps its own copy of is
  the drift D1 exists to prevent, which `pad` had already done in three files. The cut-in's shared
  colour vocabulary is `scenes/battle/cutscene/cutscene_palette.gd` (`CutscenePalette`), declared
  once, after a `SLATE_800` there held a different value from `UiTheme.SLATE_800`; the board's three
  overlay washes are its sibling, `scenes/battle/overlay_palette.gd` (`OverlayPalette`) — a
  translucent wash over art is a different vocabulary from the shell's opaque chrome, so neither
  belongs on `UiTheme` and both are declared once where they are painted. **The picker's Random cell
  is a menu action, not a selection state** — it rolls on `pressed`, as every map cell selects on
  `pressed` (focus only highlights since the 2026-10-02 playtest: a focus-select traded the board
  in hand for any cell a walk to the seats crossed, SK-03's class) through the pure
  static `MapPicker.random_index` and then calls the ordinary `select(index)`, so the request always
  names a concrete board and nothing outside the picker learns Random exists. Map thumbnails
  (`scenes/menu/map_thumbnail.gd`) draw from `TerrainAutotiles` × `SideIdentity.atlas_row` —
  a miniature can never be a second opinion, which is why an autotiled cell asks the board's own
  authority rather than reading `TerrainType.atlas_col` (a one-tile lake was a blue square in the
  picker and a coasted pond in the match). `TerrainAutotiles` owns the family sheets' paths and
  their contact-sheet cut, and every board read it takes is clamped to the rim — so it answers for
  a cell beyond the edge too, and `BattleView`'s out-of-bounds backdrop is autotiled by the same
  arithmetic as the board it continues. **A family is keyed by connection, by position, or by
  both, and `variant(map, cell)` is the ONLY place that knows which** — ask it, never `mask`, and
  `sheet_cells` is the matching statement of what a sheet holds, so the board, the backdrop, the
  miniature and the legibility harness cannot phase a cell differently. **Phase 0 of a
  phase-keyed family is that terrain's atlas column byte for byte**, which is what makes adopting
  a phase sheet additive: a surface that has not adopted it is unchanged. **`PHASE_COUNTS` is the
  one statement of which families are keyed by position and how many phases each holds**, so
  `variant`, `sheet_cells` and `atlas_coords` cannot disagree about which is which. Three families
  are keyed by position today — open water (generator `1216fd5`, adopted 2026-08-18), plains
  (`21175fc` at five phases, **eight since the animation install's `e16d261`**, the shipped maps
  being about 56% plains) and mountain (generator `8569ba4`, both adopted 2026-08-20) — because what
  a field of one tile repeats at is the tile, so the glints, the tufts or the peaks line up however
  they are spread inside it. The generator emits the
  phases and the game places them, `TerrainAutotiles.phase(cell, count)` hashing the cell so the
  lattice breaks deterministically and with no stored state; one hash serves every phase-keyed
  family, since a second would be a second opinion about the same lattice. A phase varies a
  ground's texture and never its value — plains is the reference ground most contrast pairs are
  read against — so `make legibility-check` is these families' gate and it reads every phase and
  reports the worst (`docs/sprite_legibility.md`'s two 2026-08-20 re-reads: no class, no cell
  moved either time). **Mountain's phases additionally may not move the horizon**: the ground line
  and the contact shadow are drawn at a fixed row in every phase, because a range whose peaks stood
  at different altitudes would read as a jumble rather than as a range — the generator owns that
  rule and pins it, and Bulwark's rampart (rows 16–18, four two-cell passes that are locked balance
  geometry) is the board it is read on.
  Variants may not be extra rows of the base terrain atlas: `BattleView._last_seen_owner` reads
  an atlas cell's y as the faction row.
  The shared `CommanderCard`'s deferred dress is that
  named follow-up, and it landed (COM-92/93): the card wears Pixelify for its name and rules copy
  and Silkscreen for its micro-labels and its cost, at `UiTheme` sizes and off `UiTheme.flat` —
  and because the card is also the in-battle info sheet, that one edit re-dressed commander
  select, the sheet and the gallery together, which is why it was one pass. What stays card-local
  is one colour, named and with its reason on the constant: `_MICRO_INK`, faint ink on *cream*,
  where the shell's `INK_3` is mixed for slate. The headline was card-local too (`_NAME_SIZE`,
  because the shell had no size between a button's and a banner's) and is not any more: COM-271
  added the missing rung, `UiTheme.SIZE_SUBTITLE` at 12, and the card's name band, the campaign
  hub's briefing title and the debrief's stars all read it. A page
  title, by contrast, *is* a shell token — `UiKit.page_title` off `UiTheme.SIZE_PAGE_TITLE`, built
  by every full-screen page rather than sized page by page. Fonts (Pixelify Sans, Silkscreen) are
  vendored, OFL, recorded in `assets/LICENSES.md`.
  **Body copy is `SIZE_BODY` at 10 and a tip is body copy** (COM-271): at 8 a rules paragraph was
  set at the size of the micro-labels captioning it, so `SIZE_TIP` is now `SIZE_BODY` rather than
  a size of its own and `tests/unit/test_ui_theme_sizes.gd` gates the ladder. Three surfaces pay
  for the taller line: the tooltip slab, which never sizes to its text, widens from the handoff's
  110 to 138 by the same 10/8 the face grew by, because inside the old frame the longest board
  blurb wrapped to six lines where it had wrapped to five; the map picker's viewport peeks half of
  the next cell's *picture* rather than half a whole cell; and the select page's roster strip
  reserves two caption lines under every face. **That strip is a fixed-width scrolling bust row
  since COM-280**: a tile is `CommanderVisuals.PORTRAIT_SIZE` wide and tall
  (`CommanderSelectPanel.MINI_FACE`, never a literal), so it clears `fits_whole_bust` and the
  picker draws the same bust the card, the cut-in and the info sheet draw, where dividing the
  column between a faction's members left a tile 61px wide over a 69px face field — both under
  `WHOLE_BUST_FIELD`'s 110×108 — so it fell back to the face chip at 2x. The
  row scrolls sideways inside a `ScrollContainer` with `follow_focus` on, and the cut-off third
  tile plus the thin bar under the row are the whole scroll cue — no arrows, no paging, and the
  card column keeps `CommanderCard.READING_WIDTH`. The two-line band is kept at the wider tile:
  a name still sets at up to 63 pixels at the body size, the band is what stops a long one
  clipping, and one reserved height on every tile is what keeps the faces one row.
  **Whole-pixel text on the web was not decided here**: `project.godot` stretches
  `canvas_items` with `aspect="keep"` and no `scale_mode`, so a fractional window scale does reach
  text today — but the only lever is the root stretch, which letterboxes every platform at once, so
  it is a project-wide window decision and the `improve/web-font-oversampling` branch owns it, not a
  size ladder.
- **The menu is a title and two setup steps** (no plan artifact; this entry is its record, user
  request 2026-10-31: "way too convoluted"), superseding the one surface of #744. Under a four-seat
  strip one 640x360 surface left the map shelf 104px and 45 controls on screen, and more polish could
  not pay for that. `MainMenu` is the **title** (Continue, Skirmish, Campaign, Replays, Map Editor,
  Settings, Quit); `SkirmishSetup` is the steps, **Map** then **Players**. **Start starts**: it stands
  on the last step and nothing comes after it, the flaw of the wizard #744 replaced being a walk
  hidden behind Start. Enter walks it (each step opens focused on its way forward), Esc and Back step
  back and lose nothing. **Fewer controls, not just more screens**: a seat is one selector
  (`SeatStrip.next_player`: Human, each CPU tier, Empty) and one general; grouping is the Mode row
  (`SeatStrip.presets_for`), with the side letters only under Custom or over a table no Mode
  describes (`SeatStrip.shows_sides`); a duel shows neither. This **retires COM-224's rule** that
  every board builds the same dead controls: that rule kept a fixed-height panel from reflowing, and
  a step with room has nothing to protect. PRESS START went with the Start it sat under.
- `ux-recovery-plan.html` — first-contact and new-player registers U-01–U-26; the onboarding
  slice (COM-12), the rejected-confirm feedback (COM-13, `scenes/ui/action_feedback.gd`), the
  end-turn ready-unit guard (COM-14/U-10, `scenes/ui/end_turn_guard.gd`), the transition-input
  convention (COM-15/U-11) and the visible match setup (COM-19/U-15) are shipped. The setup slice's
  one durable fact: **`MapCatalog.TUTORIAL_MAP_PATH` is the single authority for which board leads**
  — `ordered()` pins it at item zero and the menu reads the same key for its Tutorial badge, so
  order and explanation cannot drift; everything else it added (the caption, the per-option help,
  printed beside Speed and Fog again now the Players step has the room, and a seat naming a tier
  only while the computer plays it, asked of the seat strip) is presentation, gated by the `menu_setup_context` capture. D3 is the transition-input convention
  and it has one authority:
  `scenes/common/transition_input.gd` (`TransitionInput`) answers "was that a press?" for every
  boundary — a banner is an awaited blocking beat any press skips, no interactive menu may sit
  under a banner or cut-in, and the victory lockup (`scenes/battle/battle_outcome.gd`) opens
  unfocused and eats input for `INPUT_GUARD_MS` so a buffered press cannot restart a match. D1:
  everything in it is presentation-only, and tutorial state is a device preference
  (`user://settings.cfg`, never the match request, never a save). D6: the tutorial
  owns no rule and observes rather than instruments — steps retire off existing `EventBus`
  signals, filtered to human sides so the computer cannot retire a hint; nothing in `core/` or
  `ai/` gained a hook. **The strip runs on the tutorial board and nowhere else** (COM-122,
  superseding the plan's "no tutorial map"): `MapCatalog.teaches` is the one answer to which board
  that is, and the gate covers *retirement* as well as visibility, so an ordinary match can never
  burn steps of a tutorial its player has not opened. `maps/boot_camp.txt` is shaped to the promise
  — turn one can reach a neutral property and afford a build, checked by `tests/unit/test_maps.gd`.
  A capture pins the hint set (`Settings.pin_hints`, from `Battle._ready`) so
  `make smoke` frames don't depend on play history; its sibling `Settings.pin` does the same for
  the speed tier and stands the end-turn check, menu motion, battle animations, volume and the
  window mode back at their defaults, so no preference stored on the capturing machine reaches a
  frame — the window most of all, a full-screen machine otherwise framing every capture at its own
  monitor. **The window mode is a pause-menu row and the `F11` key, and on the main menu it is the
  key and the Settings page, never the options row**: that row holds the match's rules only —
  Speed and Fog of war — so a device preference has no place on it. The Settings page
  (`MenuSettingsPage`, SK-14) is the pause menu's own rows — `Settings.value_actions`, in the same
  `ActionMenu` — less Speed, which the Players step already holds, plus the two motion preferences, Battle
  animations and Menu motion, offered there alone (`Settings.menu_page_actions`). Hidden under
  `MobileProfile` — `Settings.offered_rows()` is the one answer to whether this device has a window
  to stand anywhere but full, and the row, the key and the `DisplayServer` call all sit behind it.
  `--reset-hints` is the one `Settings` flag that deliberately writes. The key legend
  (`scenes/ui/control_hints.gd`) is printed by
  **`Battle.state`'s setter** via `Battle.STATE_CONTEXT` — never refreshed from the dozen sites
  that assign the state.
- **Standing terrain is interactive; the ground plane is where ambient variety lives** (no plan
  artifact; the "Borrowed Doctrine" art research handoff, and this entry is its record) — a design
  invariant to hold before the tall-buildings plan is written, not a change to any shipped surface.
  Anything drawn rising off the cell's ground plane (a property, an HQ, a factory) reads to a player
  as a thing to interact with, so nothing that merely decorates a cell may stand: decoration —
  phase-keyed texture variety, mountain scenery, future biome dressing — stays flat in the ground
  plane the way `TerrainAutotiles.variant`/`stands_in_cutin()` already draw it. The moment a
  decorative tree "stands" the height a property does, a player will try to capture it. **The
  painted board's low dressing is the one allowance** (user ruling, 2026-10-31): grass tufts,
  pebbles, flowers and shore foam may rise off the ground, no higher than a unit's ankles and never
  near a building's height.
- **The 3D board** (no plan artifact; this entry is its record, 2026-09-29) — the battle drawn a
  second way, flipped with the flat board by `V`, the on-screen view chip or `--view=3d`.
  User rulings: **full 3D models** for units and buildings (the pixel sprites are not drawn on it)
  and a **crisp full-resolution** render, not pixelated. Everything is under `scenes/board3d/` and
  none of it touches `core/` or `ai/`. D1: **it is a view of the flat board, never of the sim.**
  `Board3D` keeps the flat board running and takes it off the screen with the window's
  `canvas_cull_mask` — the Battle node draws on `Board3D.BOARD_ROOT`, the layers it replaces on
  `SOLID` — and copies results rather than asking rules: terrain from `MapData` once, a property's
  owner off `TerrainLayer`'s atlas row (so a capture made in fog keeps its last-seen colour here
  too), units off their `UnitSprite`s (`UnitMirror3D` — every walk, lunge, fade, scrim and scripted
  beat plays on both boards by construction, and `UnitSprite.greyed()` is the one read it added),
  fog off `FogLayer`'s painted cells, and the flat marks — ranges, the threat lens, the path arrow,
  pips, flashes, callouts — rendered from above by a `SubViewport` sharing the window's `World2D`
  and laid on every upward face by `terrain_3d.gdshader`. **A new flat-board node that stands for a
  solid thing goes on `SOLID`; one left on the default bit is drawn into the overlay texture**, and
  one added under the Battle node at runtime (the meteor) is projected that way for free.
  D2: **the 3D board is the player's default; the flat board is the capture's and the authority
  on framing** (user request, 2026-10-01, superseding "the flat board stays the default").
  `Settings.board_3d` is a device preference beside the window mode, starting at `DEFAULT_BOARD_3D`
  and stored under `board_view_3d` — the old `board_3d` key was written on every save whether or
  not the player chose, so it is left unread. `pin` stands it back at `PINNED_BOARD_3D`, flat (and
  says so through `board_view_changed`, since a battle may already stand on the 3D board) unless
  `--view=` spoke, so every golden frame and smoke capture is the flat board. **The switch is on
  the screen, not in the pause menu**: `ViewChip` (`scenes/ui/view_chip.gd`) is an
  `UiKit.action_chip` that reads the view and relabels on `board_view_changed`, over the
  battle's End Turn (neither bar has a group's width to spare) and on the main menu's header. Its
  press is `V`, so in a battle it holds still wherever `V` does (`Board3D` answers it); the main
  menu has no board, so there the chip answers `V` itself — both through `Settings.set_board_3d`.
  `BoardCamera3D` frames the 2D
  cursor at the rung `BattleZoom` settled on — a zoom key, a pinch and `N` reach both boards by
  one route — and orbits in quarter turns (`C` / `B`); `BoardSpace3D.turned` turns the arrow keys
  and a touch pan with it, so up always walks away from the camera. **It frames with slack, never
  by centring on every step** (review, 2026-09-29): the cursor roams a box in the middle of the band
  and the camera moves only to keep it inside, re-centring when the cursor lands off the band (a
  jump, a new day) — a camera centred on the cursor makes mouse hover chase itself, the cell under a
  still pointer sliding away as the view follows the cursor it just set. And it **keeps the board in the
  band**, as the flat board's camera limits do: its goal is held in from each edge as seen from the
  side it looks from, so an edge shows the diorama's rim, not half a screen of table — across the
  screen by `KEEP_ACROSS`, up and down it by the board's projected outline landing on the band's
  edges (playtest 2026-10-02: a fraction of the reach let the near row slip under the bottom bar).
  The band is `BoardCamera3D.band`, cut below the tutorial strip while it shows, and **the floor
  rung frames the whole board** from whichever quarter it is seen, its reach measured off that
  outline rather than read off the rung. It **glides**, because the
  whole-texel rule behind A3 is about sampling pixel art, and **lands when `BoardBeat.still()`**, so
  no capture depends on its shutter frame. D3: **one seam per question the flat board already
  answered.** `BoardPointer._cell_under` asks `Board3D.pick` (a ray walked down onto each cell's
  `BoardSpace3D.pick_top`, a mountain answering most of its peaks' height so a click on a peak
  picks the mountain); `BoardCamera.screen_pos_for_cell`
  asks `Board3D.screen_of`, read off a **probe camera posed where the lens will come to rest**, so a
  menu opened mid-glide lands beside its cell. D4: **models are code**: `MeshKit`'s flat-shaded
  primitives merged into one mesh per unit or building (`UnitModels3D`, `PropertyModels3D`, their
  footprint and height contract pinned by `tests/unit/test_unit_models_3d.gd`), faction colour
  from `SideIdentity.theme_for_row`, and one material per unit the mirror tints in place.
  `scenes/board3d/model_gallery.tscn` is the dev sheet to look at them. **A unit's colours are
  placed by rule, not per model** (Claude Design review, 2026-10-01): `FactionRamp3D` derives an
  army's three tones from its theme without editing it — the lit one is the base raised
  `LIGHT_STEP` in lightness alone, so a top keeps the army's saturation, and the whole ramp is
  lowered to `LIT_CEILING`, which only deepens gold — and re-tones every face painted `base` by
  which way it looks (light up, dark down, base on the flanks); every other part wears its role's
  colour from `UnitPalette3D` (steel weapons, rubber running gear, gunmetal mounts, slate glass,
  white ordnance with an amber tip, mid-steel rotors), held clear of every army's ramp and pinned
  by the test. **White is ordnance's and an aircraft's livery alone**: no other part is lighter
  than `STEEL_LIGHT` (a vehicle's light panel), and cream is the battleship's deck alone.
  Weapons and rotor blades come out no thinner than `UnitParts3D.MIN_THICKNESS`, masts and
  antennae than the thinner `MAST_THICKNESS`, and every gun ends in `UnitParts3D.gun`'s dark
  muzzle ring. The bodies are split by
  domain (`LandModels3D`, `AirModels3D`, `SeaModels3D`) behind `UnitModels3D`, the tracked hulls
  in `TrackedModels3D` under `LandModels3D`. **The land tiers part by bulk**: a recon under a tank
  under a medium tank, which with the trucks reaches the cell's edge; the APC rides lower than the
  tank, and the artillery's barrel is the one land part allowed past the land ceiling — the
  sprite's identity is that tube, raised over everything — each separation pinned by the same test.
  **So do the air and sea tiers**: the bomber spans widest in the air, the transport flies on a
  tandem pair (`AirModels3D.ROTOR_HUBS` lists every rotor a type turns; `UnitModels3D.build`
  makes them for the board, the cut-in squads and the gallery alike, and `turn_rotors` spins them
  counter-rotating), the battleship fills the cell's length with the cruiser at four-fifths and the
  sub at a little more, and the sub's hull is sunk to its top third under a white wake.
  **Readability on the board is placement, not size** (playtest 2026-10-02, keeping those lengths):
  a ship at rest swings back broadside to the lens (`UnitMirror3D.BROADSIDE_RATE`), so a hull that
  sailed north is not a sliver; a hull on a port is lifted by its keel onto the quay; a dived sub
  rides just awash (`DIVE_DEPTH`) and so draws as the whole translucent hull its sprite's faint
  alpha asks for, every faded model writing its depth so it reads as one silhouette; a property a
  unit is seen on lowers to `Board3D.OCCUPIED_HEIGHT` of its height while occupied — read off where
  the shown models stand (`UnitMirror3D.standing_cells`), so a fogged unit lowers nothing — and
  rises when it leaves; and a unit the mission names wears the goal diamond standing over its model
  (`UnitMark3D`), the flat mark on its square being hidden under the model. A general's 3D hair
  stands off the cheek as the bust's mass does — down `CommanderLooks3D.HAIR_RUNGS` until it clears
  `SKIN_CONTRAST`, both held to the portrait generator by its mirror test. **Where a
  cut-in figure fires from is its builder's answer**: `UnitModels3D.muzzle_for` asks each domain's
  `muzzle_of`, computed from the constants the gun is built from, and only falls back to the
  front of the footprint for a gun that sits there. An aircraft flies
  `BoardSpace3D.AIR_ALTITUDE` over the ground under it (`fly_at`), low enough to read inside its
  own cell — over a mountain it still reads about half a cell north, the peaks setting that floor —
  and lays its silhouette straight down (`AirShadow3D`, drawn at `SPREAD` of the body about the
  cell's centre) in place of its sun shadow, which lands a cell away — the flat board's "only what
  is airborne casts" read in 3D, but as a darkening that keeps `SHADE` of the ground under it
  rather than the flat board's solid tone, which here read as a second aircraft. Every flyer's
  silhouette is a tile of one atlas drawn by one never-freed multiply material, and
  `UnitMirror3D` stands a speck of it before the lens for the board's first frames, so its shader
  is built as the board comes up, never when the first aircraft appears. The cut-in stage keeps
  its own cruise height and sun shadows. The ground's variety is
  per-sub-square shade, flat, by the standing-terrain rule below; the sea's is the shader's
  alone — one flat blue moved by world-space noise, so no cell seam or per-cell repeat shows on
  the board or the cut-in stage. A property nobody owns wears bare stone on the 3D board
  (`Board3D`), not row 0's grey, which sat a step off Iron's charcoal at full zoom-out. D5: **dialogue on the 3D board is a staged story scene, not a card** (user
  request, 2026-09-29: "cinematics like in Final Fantasy with music, dialogs"). A scripted beat's
  lines, the briefing read again, a Command Power's activation and — new — a fresh mission's opening
  (its title card over the board, then its briefing) play through `DialogueCinema3D` whenever the 3D
  board is up and the battle is not capturing; `BattleAnimator.speak_lines` /
  `speak_until_dismissed` / `show_power_banner` / `open_scene` stay the one seam and branch there,
  so the flat board, every golden frame and every smoke capture keep their cards and open as they
  always did. `BattleCampaign.open` owes the opening only to a board `open_board` saw start fresh.
  Each general steps out of their HQ as a little figure (`CommanderActor3D`, built from the same
  FACES traits their portrait is painted from and mirrored in `CommanderLooks3D`, posed by the pure
  clips of `ActorPose3D`) and acts their line — the gesture and the "!"/"?"/"..." emote are read off
  the words by `DialogueStaging`, since a line carries no stage directions — in a
  `DialogueWindow` that unfurls over their head and points at them, typed with a blip; the lens
  flies to a speaker the first time (`CinemaPose3D.glide`, a crane's arc, with a whoosh) and cuts
  between medium and closer shots after (`CinemaShot3D.actor`, the open third facing into the
  board); a general with no army on the board is projected as a hologram on a `Projector3D` at the
  viewer's post; **every figure stands on open ground beside its post** — never inside a building,
  a peak, a wood, water, a unit the viewer sees or another general, and with nothing in front of
  it toward the lens where a cell allows (`DialogueStaging.stand_cell`, playtest CA-11); the
  narrator speaks over an establishing shot. The story theme (`council`) comes in
  for the scene and the match's own track comes back after it (`Music.current`). A power is a limit
  break: under a flash and `power_sting` the general stands in a sparking pillar of light, raises a
  fist, two shockwaves roll out to the rim and the power's name slams in; the card is still bound so
  its quote rotation stays one rotation. **Where a voice stands is the battle's answer, handed
  over**: `DialogueCast` (`scenes/battle/`) reads the match so the 3D board keeps D1 — a general is
  framed at their home HQ while their army lives, else at their visible unit nearest the middle of
  their visible army; a voice with no seat on the board at the viewer's own post; and a beat's
  subject is only what the viewer can see. Moves run at `GameSpeed.cutscene_rate()`, a line holds
  `speech_seconds` of its own words, and `BoardBeat.still()` cuts, types whole, stands everyone on
  their mark and snaps the bars. A press finishes the typing or moves on and cancel skips; `V` / `C`
  / `B` hold still under it and the HUD's layer is off the screen for its length.
  `tests/unit/test_cinema_shot_3d.gd` and `test_dialogue_staging.gd` pin the framing and the
  staging. D6: **the cut-ins on the 3D board are a 3D battle stage** (user ruling, 2026-09-29,
  asked: Re-Boot Camp style over an on-board swoop). With the board up, a combat or a capture that
  passes the cut-in's own gate plays on `CutinStage3D` (`scenes/board3d/cutin/`) instead of the
  flat band: an off-board set in the board's own world — the root viewport renders it at window
  resolution, where a SubViewport would be 640x360 — with each side's ground meshed by the board's
  mesher in the board's materials (`StagePlot3D`, a property's building standing behind in its
  owner's theme) and a squad of the unit's models sized by `CutsceneSide.figures_for`
  (`StageSquad3D`, posed by the pure `SquadFormation3D`). The seam does not move:
  `animate_combat` / `animate_capture` ask `combat_cut_in_3d()` / `capture_cut_in_3d()` which
  director plays, keep the gate, the streak pacing and the single return, and skip the flat punch;
  the scenario driver asks the same helpers, so `--demo=cutin… --view=3d` and
  `--demo=capture_cutin… --view=3d` pose the stage the game plays (`--cutin-at=` poses any moment).
  `CombatCutin3D` and `CaptureCutin3D` are `CutsceneDirector`s on the flat directors' own sheets —
  `CombatBeats` and `CaptureBeats`, which the flat capture cut-in now reads too — so a 3D volley
  lands when the flat one does and the flat frames are byte-identical. Every visual is a function
  of the clock: the lens (`CombatShots3D`, `CaptureShot3D`), the rounds (`CutinBallistics3D`),
  the smoke, fire and spray rebuilt each frame by `CutinFx3D` under two soft shaders, and the
  stage's own water, whose swell reads a `clock` uniform rather than engine time, so a posed frame
  is the same frame every run — no tween, no particle. The plates are the flat cut-ins' look
  (`CutinPlates3D`, `CaptureHud`); the shell's dim stays off while the stage has the lens, and
  `V` / `C` / `B` hold still while it rolls. **The stage is drawn once, unseen, before it plays**
  (2026-09-30): a browser builds a shader the first time a frame needs it and stalls that frame,
  so the first 3D combat on the web ran 7.3 s for its 2.5 (8.4 s on a cold software GPU).
  `CutinWarmup3D` plays stand-ins over the board's first second up, each quarter second held for
  a frame and then drawn by `RenderingServer.force_draw(false)`, a frame never shown — held a
  frame first because a material takes a new look only as a frame ends, and a warm-up drawn in
  one frame built barely half. It steps aside for a real cut-in, a flip back to 2D or the battle
  closing, and does not run with battle animations off.
  `CutinStage3D` keeps one of each material a play builds and frees, since Godot drops a
  material's shader with the last material using it, which undid the warm-up and re-stalled every
  play at its first hit; a new throwaway material kind joins `_keep_shaders`. A flash raises the
  energy of an emission left on (`MeshKit.flashable`) rather than switching emission on, the
  switch being a shader swap. **Known gaps, left on purpose**:
  an attacker does not turn to face its target (the flat board never did either), a damage callout
  and a flash are projected flat onto the ground rather than stood up, the campaign card's
  `follow_cursor` still steps aside by the flat board's geometry (`Board3D.screen_rect_of` is the
  cell's projected rect it can ask instead), the 3D
  heights and shapes are keyed by terrain id in `BoardSpace3D` and `TerrainMesher3D` rather than
  by presentation keys on `TerrainType`, and the turn banner stays a
  flat overlay (`TurnBanner`, a title band across the frame on the cinematic board).
- **The painted miniatures** (no plan artifact; this entry is its record; user rulings, 2026-10-31:
  "redraw every 3D asset through Blender", painted-miniature look like a toy wargame on a tabletop,
  balanced budget of +20–30 MB, rigged and animated, low dressing allowed; the chibi
  generals of that ruling are superseded by D6). D1:
  **the models are generated, and the art is committed.** `generators/models` is Python inside
  Blender 5.2: a module under `modelgen/<folder>/` is built twice, `lo` for the game and `hi` for the
  bake, and Cycles bakes a painter's recipe (`modelgen/paint.py`) onto the low copy. CI, the mini PC
  and players never need Blender, and no asset library or AI generator is used. `modelgen/contract.py`
  fails a build that leaves its footprint, and `tests/unit/test_painted_models_3d.gd` holds the game
  to the same numbers as the code models. D2: **`PaintedArt.on()` is the one switch**, on by default since
  the user approved the set, with `--art=code` to see the code models, and off in a headless run, which draws nothing and
  whose geometry suites measure the code models. `UnitModels3D`, `PropertyModels3D`,
  `CommanderActor3D`, `Board3D`, `UnitMirror3D` and the cut-in stage's parts ask it, and nothing
  outside `scenes/board3d/` knows which art is up. The 3D board's D4 below still states the code
  models; they stay for `--art=code` and those suites, and this entry is what a player sees.
  D3: **one texture dresses every army.** The texture's alpha marks what wears the army's colour and
  there its grey is a place on `FactionRamp3D`'s ramp (`painted_miniature_3d.gdshaderinc`), so a
  shadow on red stays red. A capture's flip recolours the material and never swaps the mesh.
  **`ModelSkin3D` is the one way to tint, fade or flash a model**, whichever material it wears. D4:
  **parts move in the vertex shader, not on a skeleton**, so a unit stays one draw call and a
  posed frame stays a pure function of the clock: the second UV says which motion a vertex follows
  and about which pivot (`modelgen/kit.py`), and the board or the cut-in hands over `roll`, `gait`,
  `aim` and `recoil`. A rotor stays its own part, at `AirModels3D.ROTOR_HUBS`. **A general alone is
  on a real skeleton**, posed by the same `ActorPose3D` clips as before, because their figure bends
  at the elbow and the knee; every bone stands upright at rest, so a clip's angles mean the same on
  any build. D5: **the ground stays the mesher's**, so every
  map and the map editor's boards work unchanged. `PaintedBoard3D` wears its land and water in
  `painted_ground_3d.gdshader`: a top face takes a seamless baked tile from a 3x3 class lattice read
  through noise, so edges wander while the marks still read the true grid, and a vertex wander moves
  land and water together. **Dressing is flat-lit and low**: tufts, flowers and pebbles never rise
  above a unit's ankles (`PaintedBoard3D.TUFT_HEIGHT`), which is how they keep the standing-terrain
  rule below, and a phone draws a third of them. D6: **a painted general is an adult officer, not a
  chibi** (user ruling, 2026-12-31: the chibi figures were "too childish/amateurish"). They stand
  five and a half heads tall and are **sculpted, not assembled**: `modelgen/sculpt.py` samples one
  function twice, plain for the game and dense for the bake, and `face.py`, `hair.py` and
  `uniform.py` are those functions. Who a general is still comes from their `CommanderLooks3D` row
  and the few traits in their module, so the pixel portraits, the code figure and the sculpt agree.
  The code figure keeps its own proportions for `--art=code` and the geometry suites, so the two have
  separate landmarks: **ask `CommanderActor3D.head_top()` / `face_height()` or
  `PortraitShot3D.head_top_y()` / `chin_y()`, never `CommanderFigure3D` for a general on screen**;
  `PaintedFigure3D` mirrors `figure.py`'s `Body`. A general costs about 11,000 triangles, a 1024
  paint and a 768 normal map, since only a handful are ever on screen. **Known gap**: the face is
  painted on, so nobody blinks and no mouth moves with a line.
- **The cinematic look** (no plan artifact; this entry is its record; user goal, 2026-12-31: "make it
  an AAAA game") — the 3D board, its cut-ins and the title drawn with Forward+ on a desktop. Under
  `scenes/board3d/cinematic/`, and nothing under `core/` or `ai/` learns of it. D1:
  **`RenderTier.cinematic()` is the one switch**: Forward+ and not headless. `project.godot` names
  Forward+ for desktop and `gl_compatibility` for web and mobile; the stream's `override.cfg` and
  the capture container's entrypoint ask for Compatibility by name, so those four draw what they
  drew. Shaders branch on `CURRENT_RENDERER`, GDScript on the switch. D2: **the Graphics row is a
  tier, not switches** (`Settings.graphics`, a device preference, offered only where D1 holds);
  `CinematicQuality` is the one statement of what a tier spends. D3: **the weather is the day's and
  costs nothing.** `BoardMood3D.on_day` reads the board's name and the day; every board opens in
  fair light. `BoardAtmosphere3D` owns the sun, sky, lens, rain, lamps, lightning and sound
  (`BoardAmbience`), and hands the ground and the grass their mood through the `mood_*` shader
  globals. No lightning on a still board, so frames repeat. D4: **the true grid does not move.**
  `ShoreRelax3D` slides shore corners in the vertex shader by at most `MOST`; picking, marks and
  the mesh keep the square cell, and the rim and property plinths never slide. D5: **the cut-ins
  stay a function of the clock.** The stage wears the board's mood, its water takes the `clock`
  uniform, and a knocked-out land vehicle stays as a burnt hull (`StageSquad3D.leaves_wrecks`)
  where the plain look fades it. A plot's grass is sown once per ground and kept. D6: **the title
  is a live table** (`TitleDiorama`) on `maps/title/title_board.txt`, a picture and not a map:
  `MapCatalog` lists only the top of `maps/`. `MenuMotion` swaps it for the drifting flat board
  with `V`, and the Menu motion preference stills either.
  **The map editor paints on the same table** (`EditorTable3D`, under `EditorBoard`'s cursor and
  marks, `V` for the flat miniature): buildings and units swap as they are painted, and the ground,
  one mesh costing 60 ms on a small board and 400 ms on the largest, is cut again when the brush
  rests, painted cells wearing their flat tile until then. `BoardSpace3D.pick_along` is the one ray
  walk both boards pick by. D7: **photo mode stops the tree**
  (`PhotoMode3D`, `F9` or the pause row) and moves only the lens and the light. **Known gaps**: the
  look is measured on one desktop GPU; the cut-in's shards and lettering are shared with
  Compatibility, so those changed on the web too; macOS and Linux have no export preset.
- **3D commander portraits** (user request, 2026-10-01: "create portraits in 3D for 3D modes") —
  while `Settings.board_3d` is on, every field that shows a general draws a 3D still of their
  figure instead of the pixel bust. **One provider, one seam**: `CommanderPortraits3D`
  (`scenes/board3d/`) shoots the stills and `CommanderBust._place` is the only place that asks it
  (`showing`, `still_for`) — the card, the select roster, the HUD chip, the info sheet, the power
  banner, the speech column and the victory lockup all build on `CommanderBust`, so none of them
  decides. `CommanderVisuals.portrait_for` / `face_for` stay the pixel authority, untouched.
  **The still stands in for its drawing**: `PortraitShot3D` lays an orthographic lens over the
  bust's 110x134 grid (the chip is `FACE_SHOT` of it) and the still is laid out at the drawing's
  size by the same `fits_whole_bust` / `art_scale` rules, so a field frames both alike; the figure
  stands in the generator's inked window (`backdrop.WINDOW`) on the army's dark tone. It is the
  board's own figure, with one portrait-only addition: `CommanderHead3D.CLOSE_UP` on the look adds
  eye whites, irises, catchlights and lids, and nothing on the board, in a story scene or in a
  cut-in sets it. **Crisp**: rendered at five pixels a texel (eight for the chip), MSAA, read back
  with mipmaps and sampled linear. **Stills, cached**: each (general, drawing) is shot once with
  `force_draw` (an occluded window draws nothing otherwise), to an 8 ms budget a frame and at least
  one, the transforms handed to the renderer directly since a node's own reach it only at the
  frame's flush; the studio frees itself once nothing waits. A field shows its bare tint until its
  still lands, and asks for none before it is laid out — which drawing it needs is not known yet.
  The vertex material is held for the game's life so its shader is never rebuilt. The empty seat
  is the plain officer as a hologram, where the pixel art draws a silhouette. **Live switch**:
  `CommanderBust` listens to `board_view_changed`. A headless run never shoots and draws the
  pixel art. **Known gaps**: the prop is mostly out of shot (the pixel bust shows it whole), there
  is no idle motion, the window carries no treatment band, and the first still of a session builds
  the figure's shader (a single stall, measured ~0.2 s on desktop; not measured on the web).
- **3D unit icons in the buy menu** (user report, 2026-10-03: "when buying a unit in 3D mode we
  still see the 2D sprites") — the portraits' mechanics for units. `UnitIcons3D`
  (`scenes/board3d/`) is the one answer to a menu row's unit picture and `BattleMenus.build_actions`
  the only place that asks it (`icon_for`): a still of the unit's `UnitModels3D` model in its army's
  `SideIdentity.theme_for_row` while `showing()`, else `UnitSprite.tile_texture_for`, untouched.
  `UnitStillShot3D` frames it — a three-quarter orthographic lens, nose to the right, fitted to the
  model's box — and the still is **the icon slot in screen pixels** (`UiTheme.MENU_ICON` at the
  window's scale, rendered `SUPERSAMPLE` times over and filtered down), so the menu's nearest
  sampling draws it one pixel a pixel. Shot with `force_draw` to an 8 ms budget, cached per (unit,
  army, size), the studio freed once nothing waits; a still not shot yet answers with the tile and
  is queued, so a menu never waits, and `Board3D` warms the viewer's roster as the board comes up.
  A menu is built on each open, so the next open asks the current view; one already open keeps its
  icons through a `V` flip. A headless run never shoots. **Not yet retrofitted**: the HUD's unit
  card and every other surface that shows a unit tile.
- `mobile-builds-plan.html` — the whole command table in two hands: MB1–MB9, **all shipped** (MB7 a
  no-op under `keep`). **Long form: `docs/design_record.md` § `mobile-builds-plan.html`** — every
  slice's measurements, the packaging facts, the refutations, the known hit-area limits and the
  device proofs still owed. The engine profile was already right, so all of it is presentation and
  packaging. D1: **nothing under `core/` or `ai/` learns a phone exists** — no `OS`, no
  `DisplayServer`, no feature tag, no touch class, and a mobile build and a desktop build trade save
  files. D5: **the gate is `MobileProfile` and the bar is `make smoke` byte-stable** — mobile chrome
  is never *constructed* on desktop. D8: touch targets grow their **hit** rectangles, never their
  drawn heights, because a drawn height feeds `UiTheme.HUD_BARS_H` and therefore every board's floor
  rung. D9: the planner is not a mobile task. **Landscape only** (user decision) and
  **`aspect="keep"`** — an upright window on a touch build is covered by `RotateCard`
  (`scenes/ui/rotate_card.gd`, installed by `Settings`) until it turns, and a desktop window that
  is merely tall never gets one. A touch build's `UiKit.action_chip` stands on a plate
  (`UiTheme.touch_chip_plate`) drawn inside its bar, so a chip reads as a button without D8's
  drawn height moving; `window/stretch/scale_mode` stays **absent** on Android and iOS alike, both
  by measurement rather than by assumption. D7's mechanism is **refuted** — a feature-tagged autoload
  override does not clear an autoload on 4.7.1, the engine reading each `autoload/*` property raw, so
  unregistering the editor addon's runtime belongs to the addon that registers it. D4's safe-area
  half is a no-op under `keep`, which is why no `SafeArea` authority exists.
  The five authorities the plan left behind, to ask rather than re-derive: **`MobileProfile`** is the
  one answer to whether this build is played with a finger (the engine's `mobile` tag or the
  presentation-only `--mobile`, resolved once, and nothing under `core/` or `ai/` may ask it at
  all); **`TouchTarget.inflation` / `UiKit.touchable`** are the single statement of how far a hit
  rectangle grows, on the `UiTheme.TOUCH_MIN` (44) metric, claiming half of each gap to a neighbour
  and never past the canvas; **`MobileDock`** is the third docked bar, disabled rather than hidden,
  dispatching through `UiKit.action_chip` the same actions the keyboard dispatches and asking
  `BattleLegend` what a context permits — it also owns the docked chrome's geometry (`chrome_h()`,
  `board_lift_px()`, which retired `BattleView.BOARD_LIFT_PX`); **`TouchGestures` / `BoardPointer`**
  are the pure recogniser (fingers in, **whole cells and whole rungs** out, sensitivity per ladder
  via `gain_for`, `BattleZoom.settle_at` the one way onto a rung, a pan walking the cursor rather
  than the camera) and the one owner of both pointer doors, where the release confirms inside
  `TAP_SLOP_PX`; and **`TransitionInput.is_touch_press`** is the single answer to what a finger
  press is, with the touch branch live only while mouse emulation is off, since a tap arrives
  through both doors otherwise. `tools/run_mobile_soak.gd` (`make mobile-soak`) is an instrument out
  of `make verify` and `docs/mobile_soak.md` is its dated record, superseded wholesale by a later
  soak rather than edited.

## The autoloads

`project.godot` registers `_mcp_game_helper` beside the game's own singletons — the godot_ai editor
addon's runtime. It loads in every run today; keeping it out of export builds is an open decision,
recorded here so the extra autoload is never a surprise.

## The battle scene's seams — the long form

`CLAUDE.md`'s **Working in this repo** section states each of these in one or two lines. The full
shape lives here, where it loads with the files it governs.

- **`BattlePerspective` is the one adapter from the vision rules to viewer policy.**
  `scenes/battle/battle_perspective.gd` owns viewing team plus hot-seat blackout, firing geometry
  delegated to `AttackRange`, typed transport drop options, how much of a unit's reach and fire
  ring an overlay may show (that rule is the range-preview plan's, above), and — since the
  commander sheet grew a per-seat economy row — **both economy readings, which gate differently**.
  `can_see_funds` is the viewer's **own seat and no other, an ally's included**: funds are
  infrastructure, which a side never shares (maps D2). `can_see_holdings` covers the property count
  and the income it pays: **public with fog off**, where every flag on the board is drawn for
  everyone, and **the viewer's own side only under fog**, because a property captured inside the
  viewer's fog keeps its last-seen colour (`BattleView.repaint_property` refuses to paint the flip
  through, and the tile card falls back to the last-seen owner) and a live count would announce in
  numerals the expansion the board is hiding. So **a fogged property contributes nothing**: the
  seat's whole strip reads `--` rather than a partial total dressed as a full one, an ally's
  holdings being readable only because sight is unioned over the side. `Battle`, `BattleView`,
  `BattleAnimator`, `BattleCommandPipeline`, `BattleTargeting`, `BattleHandoff` and
  `BattleScenarioDriver` ask it; none re-derives visibility or reaches through a sibling's private
  helper, and the runner drives AI turns through `Battle`'s own named entry points. The rule
  authority itself is `core/rules/vision.gd` — its rationale is in `docs/design_record.md`.
- **A live command applies once.** `scenes/battle/battle_command_pipeline.gd`
  (`BattleCommandPipeline`) is the only live-scene owner of command validation, application and
  result presentation; both `Battle` and `BattleAiRunner` enter through `Battle.execute_command`.
  It captures combat/join/drop references before apply, replays `AttackCommand.result` and
  `CaptureCommand.result`, gates AI movement through `BattlePerspective`, and reconciles sprites,
  properties, fog, the panel and the HUD. Its typed `BattleCommandReceipt` returns validation,
  turn, winner, watch and ambush facts. The callers still own selection/input transitions, AI
  planning and pacing, save policy, and victory presentation — do not move those into the
  pipeline. The headless `BalanceMatchEngine` stays separate.
- **Which match to play is a typed request, not an autoload's fields.**
  `scenes/common/match_request.gd` (`MatchRequest`) states one launch in full — board, which of its
  seats play (`seats`, empty = every one; `--seats=` is read before `--co=` because the commander
  list is positional over the seats that play), who plays them, how they group into sides, fog,
  tier, commanders, resume, seed, watch, day cap, raw side specs, the recording to watch — and is
  built by one of four adapters: `from_menu`, `from_match` (a rematch, derived from the *live*
  `GameState`, so a match resumed from a save replays its own board and commanders), `from_replay`
  (a recording, which states its own board, seating, grouping, commanders and fog in its opening
  envelope, so naming the file is the whole request) and `apply_cmdline`, layered over any of them
  on **every** battle boot, which is how a headless capture and a menu launch reach the same board
  by the same route. `BattleSetup.build(request, …)` reads no autoload, scans no command line and
  writes nothing back; it returns `null` with a pushed error when the board or the state cannot be
  built (`assert` is stripped from a release build), and `Battle` disables itself rather than
  dereferencing a null map — **with `BattleLaunchFailure` raised over it**, a card on its own
  CanvasLayer at `PROCESS_MODE_ALWAYS` carrying the sentence `BattleSetup` composed on its
  `Failure` and one button into `BattleExit.to_main_menu`. A card that processes while the board
  does not is what keeps the disable an invariant rather than a dead end: an export build's
  `push_error` reaches only a log, so the player who resumed a campaign into a missing board had
  nothing to press. **A campaign mission's board is not substitutable** — the skirmish fallback to
  `MatchRequest.DEFAULT_MAP_PATH` is skipped when `MatchRequest.campaign_mission` says the launch
  is an authored mission, since the board, its objectives and its scripted beats are one thing;
  the flag is set by `MissionDefinition.to_request` and by nothing else, never inferred from a
  `res://maps/campaign` path a relocated board would defeat. `MatchConfig` carries exactly one
  staged request, and `take()` clearing is load-bearing rather than tidy: it is what makes a
  resume that found no save on disk unable to latch into the next boot.
- **The command line is parsed in one place.** `scenes/common/cmd_args.gd` (`CmdArgs`) — `user()`
  is the only `OS.get_cmdline_user_args()` call outside `tools/`, and the six inline scans it
  replaced are why one flag was last-wins and another first-wins with nobody deciding either.
  `value()` is last-wins, `flag()` matches a bare switch, and `has()` exists because an *empty*
  flag is not an *absent* one — `--co=` clears the commanders the menu picked and `--seed=` pins
  seed 0 — so gate an override on `has`, never on a non-empty value. `autoload/settings.gd`
  deliberately keeps its own ordered walk (its `pin()` latches, so there the *first* `--speed=`
  lands and `--reset-hints` must see the flags before it); a comment there says so.
- **The battle cut-in replays; it never decides.** `BattleAnimator.animate_combat` is the one
  seam — its one live call site, `BattleCommandPipeline`, `await`s it, and it returns exactly once,
  full-screen cut-in or on-map hit. Inside `scenes/battle/cutscene/` everything is a pure function
  of one clock: skipping sets the clock to the end rather than cancelling tweens, which makes "any
  press, at any beat, lands on the right board" true by construction. That clock is literally one
  object — `cutscene_playback.gd` (`CutscenePlayback`), the shell both directors compose: it owns
  the clock, the letterbox, the camera's return to rest, the cue ledger and what counts as a skip
  press, so no cut-in gets a second opinion on any of them. A director owns only its beat sheet and
  what it paints in the band. Every number the cut-in shows was handed to it (the result's two HP
  snapshots, the units themselves); none is recomputed from the damage chart or the RNG. It is
  suppressed while `capturing` — so `make screenshot` stays byte-stable, posed cut-ins go through
  `pose_at` — and it only plays when the *viewer* can see both combatants, asked of
  `BattlePerspective` (and so of `Vision`), never re-derived.
- **A computer turn is held between commands, never inside one.** `Battle.pause_gate` is the one
  point `BattleAiRunner` stops at, so Esc during an AI turn is *requested* and honoured at the next
  boundary — where the board has settled and nothing of that turn's own is on screen, which is what
  keeps "no interactive menu sits under a banner or a cut-in" (ux-recovery D3) true here rather
  than by luck. The press still gets an answer of its own, so a pause never reads as a dead key.
  `Battle.rest_state()` is the single answer to where a closing menu, sheet or banner lands — the
  player's board, or the frozen board of a paused turn — because IDLE mid-computer-turn hands over
  a board nobody may play; ask it, never spell `State.IDLE` for "back to rest" again. The pause is
  presentation and nothing else: no rule, no command and nothing under `core/` or `ai/` learns it
  happened, the runner picks its turn up where it stopped, and the only thing the menu itself
  changes is `BattleMenus.map_actions(game, commandable)` dropping the two rows that would act for
  the side on turn. The wake-up is a signal rather than a flag the runner polls, so leaving the
  match from the pause menu takes the parked await with the scene instead of resuming into a board
  that is gone. It matters most in a watched match, where every turn is a computer's and there was
  otherwise no route to a menu — or out — at all; `ai_pause` in `BattleTransitionScenario` is the
  driven proof, and the claim it exists for is that a resumed turn really resumes.
