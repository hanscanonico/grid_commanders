# Testing exceptions — what may be unit-tested outside `core/` and `ai/`

`CLAUDE.md`'s **Testing** section states the rule: GUT tests target the Node-free layers, and
presentation is verified by playing the scene. This file is the full list of what else the suite
is allowed to test and why each one earns it. **Add to this list only when the subject is genuinely
Node-free (or a static, pure function on a Node type) — never to make a scene testable.**

## The Node-free layers themselves

`core/`, `ai/`, the offline balance harness in `tools/balance/`, the arena's grammar, scorer and
pools in `tools/arena/`, the replay analyser in `tools/replay/`, the composite legibility
metric in `tools/legibility/`, and the dialogue scorer in `tools/prose/` — all Node-free for
exactly this reason. That's where the rules live and where bugs hurt.

`ProseMetrics` and `ProseReport` are arithmetic over strings, and their suites are built from
crafted fixtures rather than shipped dialogue: `make prose` is a measurement, so a suite pinned to
authored lines would fail on a dialogue pass instead of on a bug. `docs/prose_slop.md` holds the
measured numbers.

`LegibilityMetric` is the arithmetic only. The render sweep it reports in is an offline instrument
like the Balance Lab and stays out of `make verify`; `LegibilityBaseline` is the committed verdict
digest that sweep is diffed against, and only a PASS turning FAIL is a failure.

## The launch layer

One launch, stated in full without booting one: objects a suite can build itself and flags it can
hand them, so a match starts here the way the command line starts it.

| subject | suite | why it earns the exception |
|---|---|---|
| `MatchRequest`, `CmdArgs` (`scenes/common/`) | `test_match_request.gd` and the flag-grammar suites | the flag grammar every `make smoke` scenario and Balance Lab row is launched with |
| `MatchConfig`'s staging | `test_match_config.gd` | reachable without a scene, and where `take()` clearing is held |
| `CommanderPicks` (`scenes/common/`) | `test_commander_picks.gd` | the one rule that a general commands a single army, stated Node-free and database-free so the picker, the menu adapter and `--co=` all inherit it rather than each restating it |
| `BattleSetup` | `test_seats_flag.gd`, `test_sides_flag.gd`, `test_resume_setup.gd`, `test_launch_failure.gd` | takes a request and the databases, hands back plain simulation objects with no `Node` and no scene path |
| `Settings` | `test_audio_settings.gd`, `test_settings_pin.gd`, `test_end_turn_confirm.gd`, `test_menu_animations.gd`, `test_fullscreen_setting.gd`, `test_board_view_setting.gd`, `test_render_tier.gd` | `--speed=`, `--mute`, `--no-battle-anim` and `--view=` are launch flags this autoload owns, and `pin` is what a captured frame depends on; the volume ladder (`VOLUME_STEPS`, `volume_index`) is static and pure, and every preference case runs on a fresh `autoload/settings.gd` instance rather than the singleton, so nothing here writes `user://settings.cfg` |

## The autoloads a headless run already stands up

`Node` subclasses, so not Node-free — the singleton itself is the exception. The engine has each
one up for the whole run and reachable without a scene, and what a scene asks of it is what these
suites pin.

| subject | suite | why it earns the exception |
|---|---|---|
| `CampaignSession` | `tests/unit/test_campaign_session.gd` | its lifecycle — armed by `begin`, silent for every skirmish, emptied whole by `clear` — is what the suite pins |
| `CampaignSession.record`'s run facts | `tests/unit/test_campaign_run_facts.gd` | one seam: the nine `run:` facts it writes onto the profile after a win or a loss, dropped by `begin` and `clear` and never stored by the codec |
| `CampaignSession.previous_record`, `CampaignDebriefPanel.worth_line` / `standing_line` | `tests/unit/test_campaign_debrief_report.gd` | the same autoload's copy of a mission's record before the run that beat it, and the two static, pure lines the debrief prints off it — pinned without building the page |
| `CampaignSession.record_event`, `recorded_notes`, `save_battle` | `tests/unit/test_campaign_ledger.gd` | the consequence ledger's seam on the autoload: which facts a run commits, what the debrief reads back off them, and the mid-mission save that carries the whole envelope — a retried mission writing the war twice is the failure it exists for |
| `CampaignSession.deploy_army` | `tests/unit/test_campaign_roster.gd` | the carried army, walked across three missions of one chain — that a carry slot always ends up occupied by exactly one unit of the type the board authored |
| `CampaignSession.mission`, `due_events` | `tests/unit/test_campaign_soak.gd` | every shipped mission played with its script live, driving this autoload rather than reimplementing the boundary order, so which beats come due is the shipping answer and not the soak's own |
| `CampaignSession.tally` | `tests/unit/test_mission_tallies.gd` | the `MissionProgress` the hold and loss objectives are read from, which this session is the only writer of — including the re-baseline a resume has to make against the board it is handed |
| `Music` | `test_music.gd` | one looping track at a time, faded rather than cut, is all a scene asks of it in `_ready` and at victory |

## Pure answers over an input or a state

| subject | suite | why it earns the exception |
|---|---|---|
| `TransitionInput` | `test_transition_input.gd` | a pure static answer over an `InputEvent`, so the boundary convention every banner and the victory lockup obey is checked without a scene |
| `TransitionInput`'s two `dismissed_by_*` readings | `test_page_dismissal.gd` | they also stamp the receipt on the page's viewport, so each case runs under a `SubViewport` rather than by booting a scene |
| `RenderTier` (`scenes/common/`) | `test_render_tier.gd` | the Graphics ladder and what a headless run answers, Node-free statics every cinematic branch asks |
| `BoardMood3D`, `BoardAmbience.levels_for` / `sea_share` (`scenes/board3d/cinematic/`) | `test_board_mood_3d.gd` | which weather a day is seen in and what it sounds like, pure functions of a board's name, a day and a mood |
| `EditorTable3D.framing` / `seen_at` / `hold` (`scenes/editor/`) | `test_editor_table_3d.gd` | statics over a board's size and a frame: a lens that cut a draft's corner off, or lost the cursor, would hide cells from the brush |
| `ShoreRelax3D` (`scenes/board3d/cinematic/`) | `test_shore_relax_3d.gd` | Node-free arithmetic over a map: a shore that slid too far would take the ground from under a unit |
| `DirectionalInput` | `test_directional_input.gd` | a pure answer over an `InputEvent` and the `InputMap`, so the one-step-per-gesture convention the board cursor and every menu obey is checked without a pad |
| `SeatStrip.normalised_sides`, `SeatStrip.reopened_seats`, `SeatStrip.preset_matching`, `SeatStrip.presets_for`, `SeatStrip.shows_sides`, `SeatStrip.next_player`, `SeatStrip.player_label` | `test_seat_strip.gd` | the grouping and seating arithmetic a shrinking roster runs through, which Mode a table is and where a seat's selector goes next are static and pure, so they are checked without building the strip |
| `SeatGenerals` (`RefCounted`) | `test_seat_generals.gd` | the seat strip's general column without its widgets: which picks survive a smaller board and which reach the match, over a plain `Dictionary` |
| `MenuSetupMemory` (`RefCounted`) | `test_menu_setup_memory.gd` | reading back the main menu's remembered setup is static and pure over a stored `Dictionary` and the shelf, and a stored setup is a file a player or an older version wrote, so its fallbacks are checked without a menu |
| `BattleZoom.floor_for` | `test_texel_stability.gd` | which rungs the zoom ladder offers is arithmetic over a viewport and a board, checked without a camera |
| `BoardBeat`, `TerrainAutotiles` (both `RefCounted`) | `test_board_beat.gd`, `test_ambient_frames.gd`, `test_move_frames.gd`, `test_anim_manifest.gd`, `test_terrain_autotiles.gd`, `test_terrain_autotiles_beat.gd`, `test_terrain_autotiles_mountain.gd`, `test_terrain_autotiles_water.gd` | a frame is a pure function of the clock and a sheet path a pure function of a family and that frame, both Node-free statics, so which variant a cell wears and which cadences may share a tick are checked with no board on screen — `test_board_beat.gd` is the one place every pair of cadences meets, `test_anim_manifest.gd` is the one place the generator's `assets/tiles/anim.json` is read at all, and the autotile files split only to stay under the public-method ceiling. The three frame suites pair a cadence with `UnitSprite`'s sheets, so they are listed on that row too |
| `BattleLegend` | `test_battle_legend.gd`, `test_end_turn_key.gd` | `context_for` and the four readings off it (`commands_board`, `dock_live`, `paused_in`, `steppable`) are static answers over the battle's own flags, so which contexts still command the board is checked without a HUD |
| `BattlePerspective.can_see_funds` / `can_see_holdings` | `test_battle_perspective_economy.gd` | the adapter is a `RefCounted` over a `GameState`, and neither reading takes a cell or a sprite: they are the only thing keeping the commander sheet's economy row off an enemy treasury and off a capture made inside the viewer's fog, and a captured frame cannot show a rule that was asked the wrong way round |
| `BattlePower.refusal_for` | `test_battle_power.gd` | a static read of a `GameState` and the computer's seats, so why the power row is refused says the same thing in a test as on the board |
| `PowerEffects` | `test_power_effects.gd` | `snapshot` and `marks` are a pure diff of two readings of one `GameState` into the marks the board floats, so what a power did is arithmetic rather than a captured frame |
| `BattlePerspective` | `test_battle_perspective.gd` | a `RefCounted` with no `Node` in it — the scene layer's single adapter from `Vision` and `AttackRange` to viewer policy, so the blackout, the replay's omniscience, the scouted-ground mask, the dive and the refused Fire row are pinned without a board on screen. The two a captured frame cannot show are why it earns a suite at all: that omniscience never writes `fog_enabled` back onto the state, and that `drop_options` deliberately KEEPS a cell whose only occupant is hidden rather than disclosing the ambush by the shape of the offer |
| `ReadyUnits` | `test_ready_units.gd` | `of` and `after` are static reads of a `GameState` — the reading order the `N` key walks, pinned without a cursor |
| `TurnOpening`, `BattlePerspective.reportable_losses` | `test_turn_opening.gd` | `lines` is a pure function of a `GameState`, a `SideIdentity`, a viewer and what the turn's opening took, and the viewer rule under it is a read of the same state — so which words a turn opens with, and which of its losses this seat may be told about, are checked without a board on screen. The claim that pays for the row is the one a fog match hides: a lone plane of the viewer's own side runs dry where nothing is left to watch it, and the seat is still told |
| `TouchGestures` | `test_touch_gestures.gd` | `gain_for`, `rung_step` and `cells_in` are static, and the recogniser itself is a `RefCounted` fed synthetic events, so the pinch ladder and the tap slop are checked without a touchscreen |
| `FastForward`, `CutscenePlayback` | `test_fast_forward.gd` | `held` / `rate` is a static read of the `InputMap` and the clock's `advance` is arithmetic over its own fields, so the whole held-key rate path is checked without a cut-in |
| `MobileProfile.touch` | `test_mobile_profile.gd` | pure over the arguments handed in and the engine's feature tag, like `CmdArgs`, so the gate the touch chrome is built behind is checked without an exported package |
| `PaintedModels3D.baked`, `PaintedModels3D.wear`, `PaintedArt` | `test_painted_models_3d.gd` | the Blender-built models are files, and their geometry contract is a read of each mesh's box and each file's named markers, the same footprint, height and tier checks the code models answer to; a new model that breaks the board's placement fails here rather than in a match. `wear` only sets a `Resource`'s parameters, so a capture's badge is checked with no scene. The suite loads each general's scene only to read its skeleton's bone names and frees it |
| `UnitModels3D.mesh_for`, `PropertyModels3D.mesh_for`, `FactionRamp3D`, `UnitPalette3D`, `UnitParts3D`, `TrackedModels3D`, `AirModels3D`, `SeaModels3D`, `AirShadow3D.atlas` | `test_unit_models_3d.gd` | a model's mesh is a Resource built from a type id and a faction theme with no `Node` made, so the geometry contract the 3D board places every model by — the footprint inside its cell, the height per domain, the owner's colour — is checked without a scene, and so are the rules every model is painted and built by: the parts' colours clear of every army's tones, white kept for ordnance and livery, the ramp's tones placed by facing and its lit tone keeping the army's saturation, no weapon or mast thinner than its floor, an air shadow darkening only under its body (an `Image`, built with no `Node`), the land tiers' separations (the artillery's barrel tallest, the APC under the tank, the medium tank's thicker gun), the air and sea ones (the bomber's span widest, the transport's tandem rotors, every rotor disc inside its cell, the ships' lengths, the sub's hull under the waterline, a turret's guns standing apart), and every cut-in muzzle sitting on its figure; `build`, which does make nodes, stays out of the suite |
| `BoardSpace3D` (`scenes/board3d/`) | `test_board_space_3d.gd` | Node-free statics over `MapData`: where a flat-board position lands in 3D, the height a unit stands at while it walks, the surface a pointer ray is tested against and the quarter-turn the arrow keys are turned through — the arithmetic both boards must agree on, checked without a scene |
| `CinemaShot3D`, `CinemaPose3D` (`scenes/board3d/`) | `test_cinema_shot_3d.gd` | Node-free values: where the 3D board's story scenes stand the lens on a speaking general, a narrator and a Command Power's orbit, the crane's arc between two shots and the drift that never stops dead under an untimed line — the framing rules (a speaker on the named third, the open third facing into the board) are arithmetic a captured frame shows only one instance of |
| `PortraitShot3D` (`scenes/board3d/`) | `test_portrait_shot_3d.gd` | Node-free values: how a general's 3D portrait still is laid over the pixel bust's grid — the head on its rows, the chip's square, the inked window at the still's scale and the cache key — arithmetic a rendered still shows only one instance of; `CommanderPortraits3D`, which renders, stays out of the suite |
| `UnitStillShot3D` (`scenes/board3d/`) | `test_unit_still_shot_3d.gd` | Node-free values: how a unit's 3D icon still is framed — the three-quarter lens with the nose to the right, the model centred and held whole in the square, the still's size off the window's scale and the cache key — arithmetic a rendered still shows only one instance of; `UnitIcons3D`, which renders, stays out of the suite |
| `DialogueStaging` (`scenes/board3d/`) | `test_dialogue_staging.gd` | a pure reading of a line's words into the gesture and the emote a general acts it out with, so the same line is always acted the same way — a replay gestures exactly as the match did — and every gesture it names is a clip the actor plays; and where a general stands to speak, the open cell beside their post, read off the board alone |
| `ActorPose3D` (`scenes/board3d/`) | `test_actor_pose_3d.gd` | a commander figure's pose is a pure function of a clip and a time, Node-free, so what a captured frame shows one instant of — every clip moving smoothly, the loops repeating, a gesture opening on idle's own pose so a director can cut into it without a pop — is checked across the whole clock |
| `CommanderLooks3D`, `CommanderFigure3D.rest_mesh` (`scenes/board3d/`) | `test_commander_looks_3d.gd` | the look is a const table and the figure a Resource built with no `Node` made, so every general having a look the figure can draw, the neutral fallback, and the model contract the story scenes stand a general by — feet on the ground, the height over an infantry squad, the big head — are checked without a scene; `CommanderActor3D`, which does make nodes, stays out of the suite, and `generators/portraits/tests/test_actor_look_mirror.py` holds the table to the portraits' FACES |
| `SquadFormation3D` (`scenes/board3d/cutin/`) | `test_squad_formation_3d.gd` | Node-free statics: where each figure of a 3D cut-in squad stands and how it moves — the centred formation, the entrance, the hover and the swell, the wind-up, the kick and a casualty's fall — as a pure function of the pose fields a director sets off its clock, so a posed still and a skip land on the same squad; a captured frame shows one instant of it |
| `StagePlot3D.layout` (`scenes/board3d/cutin/`) | `test_stage_plot_3d.gd` | a static, pure function on a Node type: the rows of terrain one side of the 3D cut-in stage is meshed from, so every terrain's plot parses and the squad stands on the cell's own ground with what stands behind it — checked for all fourteen terrains without building a scene; the node that meshes it stays out |
| `CombatShots3D` (`scenes/board3d/cutin/`) | `test_combat_shots_3d.gd` | Node-free: where the 3D combat cut-in's lens stands at every moment of one exchange, cut on `CombatBeats`' own windows — the shot order with and without a counter, the cuts landing inside the beats they belong to, over the shoulder standing behind the firer, the wides taking in both squads — framing rules a captured frame shows one instant of |
| `CutinBallistics3D` (`scenes/board3d/cutin/`) | `test_cutin_ballistics_3d.gd` | Node-free statics: when each round of a 3D volley leaves and lands (the first exactly when the flat cut-in's does), the path each projectile kind flies and the hashed scatter of a burst, so a volley posed mid-flight is the same volley every run |
| `CaptureShot3D` (`scenes/board3d/cutin/`) | `test_capture_shot_3d.gd` | Node-free statics over a `CaptureBeats` sheet and a time: when the 3D capture cut-in holds the lens, how its two flags run, when the building flips and flashes, where the lens stands in each shot and where the confetti flies — so a skip landing the stage off the air, a partial never lowering the owner's flag and the two flags never both up are checked across the whole clock, where a captured frame shows one instant |

## Content registries and resolved identity

| subject | suite | why it earns the exception |
|---|---|---|
| `BattleMenus` | `test_unit_pricing.gd`, `test_battle_menus_auto.gd`, `test_battle_menus_objectives.gd`, `test_battle_menus_fire.gd` | which rows a menu offers is content, gated by the same command authorities the rows would run, not scene plumbing — so the suite reads a build row's price and disabled state straight off it, `map_actions` is read the same way for the Auto and Objectives rows a recording drops, and `test_battle_menus_fire.gd` holds the refused Fire row to naming its reason instead of disappearing |
| `BattleCampaign.objective_cells` / `briefing_lines` | `test_objective_marks.gd`, `test_battle_menus_briefing.gd` | static, pure reads over `CampaignSession` and a `GameState` with no `Node` in them, so which objectives put a mark on the board and which lines the Briefing row re-says are pinned without staging a battle |
| `GameSpeed` | `test_game_speed.gd` | the speed table itself — `ordered`, `by_id`, `has_id`, `default_speed` and the base durations every pacing read scales — which is the exception the copy registries below are held to |
| `TutorialHints`, `ControlHints` | `test_tutorial_copy.gd`, `test_control_hints.gd`, `test_touch_copy.gd`, `test_battle_legend.gd`, `test_end_turn_key.gd` | Node-free copy registries for the same reason `GameSpeed` is: which mission step is next and which key legend a context prints are pure functions of state the suite can hand them. `test_tutorial_copy.gd` and `test_control_hints.gd` take one subject each and hold it to its character caps; `test_touch_copy.gd` holds the touch build's second legend table (`chip_for`, `TOUCH_LEGENDS`) to those same caps, `test_battle_legend.gd` the dock's own words (`dock_back_for`, `DOCK_CHIPS`) to a narrower one, and `test_end_turn_key.gd` the `END_TURN_CHIP` that leads with its key and is deliberately not in `CHIPS` |
| `UiTheme`, `UiMarks`, `DisabledPalette` | `test_ui_theme_box.gd`, `test_ui_theme_font.gd`, `test_ui_theme_sizes.gd`, `test_ui_marks.gd`, `test_disabled_palette.gd` | fonts, style boxes and the drained palette come back from static calls as `Resource`s and `Color`s, so the metrics a layout depends on and the contrast a greyed row keeps are read without building a `Control`. `test_ui_theme_sizes.gd` reads the size constants the same way: the ladder never steps down, body and tip are one size, and the only tokens under the pixel face's grid are the two named exceptions. `test_ui_marks.gd` is the same shape one layer down: the seven marks neither pixel face draws are pixel masks baked into a `FontFile`, so the sheet and the fallback wiring behind every served face are read off the resource — which is the check a captured frame cannot make, the desktop having a system font to fall through to and a browser none |
| `CommanderVisuals`, `SideIdentity` | `test_side_identity.gd`, `test_side_identity_roster.gd`, `test_side_identity_colorblind.gd`, `test_commander_face.gd`, `test_commander_portraits.gd`, `test_speaker_name_contrast.gd` | the single authority for a side's presentation: a portrait, a faction theme and an atlas row, resolved once from the match's commander picks with no `Node` and no scene path. `test_commander_face.gd` and `test_commander_portraits.gd` read `face_for` and `portrait_for` on the same terms, a baked bust and the face chip. The chip is that same drawing repainted on its own coarser grid, not a cut out of the bust, and the two share no bytes. `test_commander_portraits.gd` also pins the two pure functions the pixel art rests on: `art_scale`'s whole-number ladder, and `ART_FILTER` being the nearest one. The *measurements* live in `generators/portraits/tests/test_face_region.py` instead, per bust: that `FACE_REGION` clears every jaw, and that each chip texel carries the tone dominating the 3x3 block of its own bust it stands for, by a margin no other general's bust comes near. `test_side_identity_colorblind.gd` measures the same five `theme_for` hues once red and green have collapsed onto one axis, and `test_speaker_name_contrast.gd` holds `name_color`, the floor a speaker's name keeps against the panel it is printed on |
| `BattleStyle` (a `Resource`) and `BattleStyleDB` (`RefCounted`) | `test_battle_styles.gd` | weapon-signature data rather than drawing, so every unit naming a style that exists is checked without staging a cut-in |
| `CombatBeats` (`RefCounted`) | `test_combat_beats.gd`, `test_combat_beats_lost.gd` | the battle cut-in's beat sheet on the same terms: `plan` is a pure function of a `CombatResult`, two `BattleStyle`s and two floats, with no `Node` and no clock in it, so this is timing arithmetic rather than drawing. It was a private static inside a `CanvasLayer` and nothing had ever checked it; the budgets are pinned at `rate = 1.0` because the aim stretch grows the sheet clock at high rates on purpose. `test_combat_beats_lost.gd` is the same subject in a second file — the `def_lost` / `atk_lost` seam fields only — because the animation-frames plan pins that suite's existing budget and pose assertions as untouched — a slice may add to the file (S5's `fire_window` shape tests), never move a pin |
| `CaptureBeats` (`RefCounted`) | `test_capture_beats.gd` | the capture cut-in's beat sheet on the same terms as `CombatBeats`: `plan` is a pure function of a `CaptureResult` and one float, so where each mash lands, the chips it knocks off and what the meter reads at a moment are arithmetic rather than drawing. It was a private static inside a `CanvasLayer`; the flat cut-in and the 3D stage both read it, so it is checked once rather than trusted twice |

## The ones that are not Node-free — but whose suites never build one

`PathArrow` extends `Node2D` and `MapThumbnail` extends `Control`. Neither suite builds one:
`PathArrow.segments()` and `MapThumbnail.sheet_path()` / `sheet_region()` — the pure functions the
`_draw` of each only paints — are static, and are all `test_path_arrow.gd` and
`test_map_thumbnail.gd` call. Same shape as `SeatStrip.normalised_sides` and `TransitionInput`.

`CaptureBackdrop` joins them: `light_shaft_wedge` is the static quad the capture cut-in's field
light is drawn from, so `test_capture_backdrop.gd` triangulates it directly and stages no cut-in.
A polygon's defect is in its winding — a self-crossing quad is refused by the triangulator and
simply does not draw — which is exactly what a captured frame cannot show.

`CutsceneSide` joins them on the same terms. The combat cut-in's squad motion — where a figure
sits while it rolls into its firing slot (`arrive_offset` / `march_progress`), how far its weapon
lifts and tips over the wind-up (`aim_offset` / `aim_tilt`), the scuff polygon and how a casualty's
own run splits into a knock-back and a fall (`topple_fall` / `topple_jerk`) — is static arithmetic
on the pose scalars `CombatCutscene` writes, so `test_cutscene_side_motion.gd` calls them and stages
no cut-in. The load-bearing one is `arrive_offset` returning **exactly** `Vector2.ZERO` for a posted
squad: every posed frame sits after the arrive beat closes, so an eighth of a pixel there moves a
dozen baselines for nothing, and that is a check no captured frame makes. `terrain_note` is in the
same file on the same terms — whether the defence row qualifies the stars it printed is a pure
answer over two ints, and a plate promising a flier the ground's cover renders a frame that looks
perfectly correct.

`CommanderCard`, `VictoryLockup`, `MissionSpeech` and `CommanderSelectPanel` join them for one
assertion each. `test_commander_portraits.gd` reads `CommanderCard.WHOLE_BUST_BAND` / `CHIP_BAND`,
`VictoryLockup.PORTRAIT`, `MissionSpeech.BUST` and `CommanderSelectPanel.MINI_FACE` (the picker's
roster tile, a whole bust since COM-280) as plain constants — three `Control` subclasses and one
`RefCounted`, no scene instantiated and no page built — because the thing being pinned is that
**every named bust field derives from `CommanderVisuals`**: each one falls to a whole rung of
`art_scale` over the drawing `fits_whole_bust` picks, so a field hand-typed a texel off the ladder
fails here instead of shipping a bust drawn at a fraction. The one field no class names out loud
(the power banner) is read off the captured frames instead.

`CampaignHubPanel` and `CampaignPickerPanel` join them too. What a hub row's second line says
(`row_detail`), how wide the star cell every row shares has to be (`star_span`), what a picker row
reads (`row_text`) and how many lines a card's premise wraps to (`premise_lines`) are static,
pure answers over a campaign and its progress, so `test_campaign_hub_rows.gd`,
`test_campaign_card_copy.gd`, `test_campaign_db.gd` and `test_campaign_route.gd` call them and build
no page. `CampaignRouteMap` is the same shape over the hub's rows: which state every node on the
route is in (`plot`) and what the standing at its right says (`standing`) are static reads of a
campaign and its `CampaignState`, so `test_campaign_route_map.gd` calls them and draws nothing —
which is also where the map is held to `offered_count` rather than the authored list.

`EditorBoard`, `EditorPalette` and `EditorSidebar` join them on exactly those terms
(COM-263). Which cell a press lands on, where a board too big for its frame is scrolled to,
where a starting unit's art lands on its cell, which order the brushes come in and which board
sizes the steppers offer are all static, pure answers over a `MapDocument`, a rect and the
`TerrainDB` — so `test_map_editor.gd` calls
them directly and builds no editor. The page itself is verified by painting on it.

The HUD, the menus and the touch chrome join them wherever the answer is arithmetic — a `Node`
subclass whose suite calls only its statics:

| subject | suite | the statics it calls |
|---|---|---|
| `MuzzleFlash` (`Node2D`) | `test_muzzle_flash.gd` | `reach_for`, `arms`, `core_mark` — the rects the flash's `_draw` paints |
| `UnitSprite` (`Sprite2D`) | `test_figure_sheet.gd`, `test_ambient_frames.gd`, `test_move_frames.gd`, `test_anim_manifest.gd` | `texture_for`, `figure_texture_for`, `facing_for`, and the `UNITS_ATLAS_*` sheet paths against the cell metrics (`SPRITE_W`, `SPRITE_H`, `SPRITE_OVERFLOW`, `CELL_GROUND_PX`) — atlas regions and file names, so a sheet regenerated on one side of a clip is caught without a sprite |
| `MapPicker` (`VBoxContainer`) | `test_map_picker.gd` | `cell_name`, `caption_text`, `armies_label`, `fullest`, `is_custom`, `random_index` — the picker's words, all pure over a `MapData` |
| `ActionMenu` (`PanelContainer`) | `test_action_menu_icon.gd`, `test_action_menu_window.gd` | `icon_cap`, and `visible_window` / `rows_that_fit` — the scrolling window a build menu becomes in the band a touch build leaves it |
| `MissionObjectivesPanel` (`PanelContainer`) | `test_objective_card_dock.gd` | `dock_for` and `compact_for` — which corner the objectives card parks in and when it prints compact, geometry and nothing else |
| `MobileDock` (`PanelContainer`) | `test_mobile_dock.gd` | `chrome_h`, `height`, `board_lift_px` — the mobile plan's D5, that a desktop build's pixels do not move, stated as arithmetic |
| `TouchTarget` (`Control`) | `test_touch_target.gd` | `inflation` — how far a control drawn smaller than a finger may grow, and where two neighbours have to stop |

`test_touch_press.gd` is the one suite in this file that does build controls, and deliberately:
it pushes a real press through a `CanvasLayer` of its own onto `UiKit.touchable`, `UiKit.segment`
and `UiKit.toggle` widgets under a pinned `MobileProfile`, because the failure it exists for is a
*wiring* failure no pure call can see — a hit area that flips `button_pressed` and stops there is
silent to every control that reads `pressed`, and a segmented control reads `pressed`. Same terms
as `test_page_dismissal.gd`: its own viewport rather than a booted scene.

## Not a GUT suite at all

`tools/test_godot_gui.sh` (`make capture-test`, in `make verify`) tests a shell script, so GUT was
never an option. It earns its place because `tools/godot_gui.sh` is what **every** capture is
launched through — which renderer draws a frame, and what it says when the container one is
unavailable, are decisions no `.gd` test can reach and no captured frame can show. It runs on a
fake engine and a fake `docker`, both tiny scripts that record their argv, so the gate needs
neither a display nor a Docker install, and it asserts only external behaviour: the argv a fake
recorded, the text on stderr, the exit status.
