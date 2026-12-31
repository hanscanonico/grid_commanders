# Grid Commanders

A turn-based tactics game in the style of Advance Wars, built with Godot 4.7 and
typed GDScript. Its designs of record ship with it under `.lavish/`; `CLAUDE.md` lists them and
which decisions each one owns.

## Running

The engine binary is vendored (gitignored) at `bin/Godot.app`. To set it up:

```sh
mkdir -p bin && curl -sL -o /tmp/godot.zip \
  https://github.com/godotengine/godot-builds/releases/download/4.7.1-stable/Godot_v4.7.1-stable_macos.universal.zip \
  && unzip -q /tmp/godot.zip -d bin/
```

`make lint` and `make format` additionally need [gdtoolkit](https://github.com/Scony/godot-gdscript-toolkit)
(`pipx install "gdtoolkit==4.*"`). `make check` and `make balance-pool` need `python3` (stdlib
only, no packages). Everything else runs off the vendored engine alone.

Working in a `git worktree`? `bin/` is gitignored, so a new worktree has no engine and every
target fails with "Godot binary not found". Symlink the one you already have:
`ln -s /path/to/main/checkout/bin bin`.

Then:

```sh
make run             # boot the game — the title (Continue / Skirmish / Campaign) and the skirmish's two setup steps
make hotseat         # skip the menu: straight into a two-player hot-seat match (no AI)
make verify          # the merge gate: check + capture-test + lint + format-check + test + determinism, in one command
make smoke           # drive the demo scenarios (the battle scene, plus the menu ones); prove each still renders
make test            # run the GUT unit test suite (headless, two engines; TEST_JOBS=1 for one)
make check           # audit every .gd file: parse/types + architecture seams, plus the balance pool's self-check (parallel; CHECK_JOBS=1 for one)
make campaigns       # the campaign content gate (what it refuses: docs/campaign_authoring.md)
make determinism     # replay one pinned balance match; byte-diff it against the committed golden
make lint            # gdlint — style and smells (config: gdlintrc)
make format          # gdformat — reformat in place; format-check only reports
make format-check    # gdformat --check — report what it would rewrite, change nothing
make tiles           # rebuild the art: generators/sprites sheets and UI chrome, then import
make atlases         # the generation alone: the sheets, the cells and the chrome
make generators-venv # one-off: the Python interpreters the three generators need
make audio           # reinstall the sound effects + music from generators/audio + import
make audio-test      # that generator's own gate: rosters, mix, loop seams, determinism
make sprites-test    # the sprite generator's own gate: geometry, ramps, palette mirror
make portraits-test  # the portrait generator's own gate: palette mirror, metrics, determinism
make audio-lint      # ruff over generators/audio
make sprites-lint    # ruff over generators/sprites
make portraits-lint  # ruff over generators/portraits
make generators-lint # all three lint gates
make generators-test # all three generator suites
make sprites-snapshot     # a fresh generation against the board art installed under assets/
make audio-snapshot       # a fresh render against the sound installed under assets/
make portraits-snapshot   # a fresh generation against the commander art installed under assets/
make portraits       # rebake the busts, face chips and emblems from generators/portraits + import
make import          # (re)import assets headless
make export-android  # package a debug APK -> build/android/ (setup below)
make export-ios      # package an Xcode project -> build/ios/ (setup below)
make screenshot      # boot the battle scene, save screenshot.png, quit
make menu-screenshot # the same, for the main menu
make gallery-screenshot   # render all twenty-three commander cards (the G1 gate)
make editor-screenshot    # boot the map editor on a default board, save screenshot.png
make commander-balance    # offline AI-vs-AI balance matrix -> reports/ (a release task)
make difficulty-check     # AI-vs-AI difficulty ladder gate -> reports/ (a release task)
make bulwark-measure      # Bulwark's win spread over N seeds -> reports/ (docs/bulwark_balance.md)
make board-measure BOARD="--map=causeway --grouping=ffa --seeds=20"      # the same instrument on
make board-measure BOARD="--map=compass --grouping=1+3v2+4 --tier=hard"  # any four-army board and
                          # any tier: the win spread, and how long a match takes to get there
                          # (docs/bulwark_balance.md)
make campaign-difficulty  # how hard every mission plays -> reports/ (docs/campaign_difficulty.md)
make balance-sim          # the Balance Lab: any board, any commanders, any tiers, full telemetry
make balance-pool         # the same engine, sharded across processes: resumable, several cores
make ai-arena             # play two arbitrary AIProfiles against each other -> one JSON record a match
make arena-report         # score an arena run -> a leaderboard (docs/ai_arena.md)
make arena-anchors ARENA_POOL=training   # play one fixed pool of the three shipped tiers, and score it
make arena-search SEARCH="--block=all --dry-run"   # search a block of planner dials (state the budget first)
tools/arena_status.sh [run] [--watch]     # read-only: where a running search is now, from the
                          # artifacts it has already written (docs/ai_arena.md)
make balance-watch        # watch a Balance Lab match play out live, both sides AI
make replay REPLAY=<file> # re-watch a recorded match
make replay-report REPLAY=<file>  # read one instead: what the computer left on the table
make replay-report REPLAY=<dir>   # survey a directory of them -> rates (docs/replay_survey.md)
make legibility-check     # every unit, tint, ground, overlay and animation frame composited,
                          # and how many ramp steps its contour keeps from the ground beside it
                          # -> reports/ (docs/sprite_legibility.md)
make legibility-ratchet   # the same sweep, diffed against tests/fixtures/legibility_baseline.csv:
                          # fails only where a cell that passed there fails now
make legibility-baseline  # rewrite that baseline from a fresh run, after an intended art change
make grain-census         # how much of each drawn terrain cell's grain every zoom rung draws
                          # (docs/terrain_grain.md)
make sheet-census         # what the shipped atlases cost: PNG, decoded RGBA, cells and the
                          # cells that repeat (docs/sheet_census.md)
make mobile-soak          # what a computer turn costs to plan and what the replay recorder's
                          # per-command flush costs (docs/mobile_soak.md)
make grind                # the grind box: every instrument above, rotated on a spare machine
                          # around the clock -> reports/grind/DIGEST.md (docs/grind_box.md);
                          # `make grind-status` says which job it is on right now
```

`make verify` is the one command to run before merging: it parse-checks, lints, checks formatting,
runs the suite, and replays the pinned determinism match, cheapest step first. Every headless run
ends with `ObjectDB instances were leaked at exit` and `resources still in use` — that is the engine
failing to tear down a *script* reference cycle (`AttackCommand.validate()` referring to its sibling
`MoveCommand` pins the core script graph), reproducible in twelve lines with no GUT involved. No
gameplay object leaks, so the gate reads exit status and ignores it.

`make test` runs the suite as **two engines at once** (`tools/run_tests.sh`): the alliance and
campaign soaks play whole matches and are most of the wall clock, so they get one process while
every other script gets another, and the two summaries are added into one. The split is a partition
of `tests/unit` — the slow half is named in the script, the fast half is the rest of what is on
disk, and the run refuses to start unless the two together are exactly what is there — so a new
suite is always run without being assigned anywhere. `TEST_JOBS=1 make test` runs the single
verbatim `.gutconfig.json` pass.

It is also run for you: `.github/workflows/verify.yml` fetches the pinned engine and plays the same
targets, in the same order, on every pull request and every push to `main`. `make smoke` is not
in it — it renders, so it needs a display and stays a local gate. Every target reads `GODOT`, so a
machine with the engine somewhere else runs the gate with `make verify GODOT=/path/to/godot`.

`make determinism` is the gate's last step, and asks about reproducibility rather than style:
it replays one pinned AI-vs-AI match — one board, one seed, about a second — and byte-diffs its
report against the golden committed under `tests/fixtures/determinism/`. That is the balance plan's
fixed-seed merge bar with a committed side to diff against at last. A rules, data or planner change
is *supposed* to move it: the diff it prints is what that change did to a whole match, and
`make determinism REFRESH=1` is how you accept it. `docs/balance_sim.md` has the rest.

`make smoke` covers what unit tests deliberately do not: GUT is limited to the Node-free layers
(see Architecture below), so the battle scene — and, for the `menu_` modes below, the main menu — is
verified by driving it. Each demo scenario runs the same handlers a player's input reaches and must
still produce a frame. It renders, so it needs
a display — it is a local gate, not a headless-CI one. Narrow it with
`make smoke MODES="attack capture"`, and keep the captures to look at with `SMOKE_KEEP=1 make smoke`.
A name no scenario implements fails the run rather than photographing a board nothing ever staged,
so a typo in `MODES` is a failure and not a quiet pass.

The whole sweep runs in one engine process and one window: it hands the driver every scenario as a
single queue, each entry carrying its own boot facts — scene, fog, map — and the driver reloads the
battle scene between scenarios and scene-changes for the `menu_` modes. The output lines are
unchanged, and a sweep that fails in any way is automatically re-run one process per scenario, so a
failure always names a scenario (the batch's own log is kept and reported when that happens).
`SMOKE_ISOLATE=1 make smoke` skips batching altogether and runs the one-process-per-scenario path,
which is the way to bisect a scenario suspected of leaning on a batched neighbour's leftover state.

What the sweep asserts of a capture is that it exists and clears a 2 KB floor — the real checks
are the ones each scenario carries above (a measured layout, the cut-in's atlas rows, a flow that
must reach its state). It never compared a byte. The frames *are* byte-stable, and
`SMOKE_HASHES=<file> make smoke` is how a change is held to that: with no such file it records one
hash per scenario, with one it compares and fails naming every frame that moved. Record before the
change, compare after — the shape `make determinism` uses, minus the committed side. A manifest is
deliberately not committed: unlike that golden's arithmetic, a frame is this machine's renderer and
glyph rasteriser, and the process-wide font atlas shifts glyph edges with the queue's composition,
so the same scenario writes different bytes under `MODES="cutin"` than in the full sweep. The
manifest names the queue it was recorded from and the comparison refuses to cross it, so a narrowed
run asks for a new manifest instead of crying wolf.

A capture launched by a script or an agent on macOS does not open that window at all: it renders
inside a Linux container — a virtual display and Mesa's software renderer (llvmpipe, which is what
draws for the `gl_compatibility` method the container asks for), with the official Linux arm64 build of the same
engine version — so nothing flashes across the desktop. On any other host a windowed launch takes
nobody's focus, so the automatic choice is macOS-only and every other host simply renders as it
always did. Build the image once with `make capture-image` (Docker with a linux/arm64 daemon; the
first capture after that spends one extra pass importing the project into the container's own cache,
and says so). Nothing else changes: `make smoke`, `make screenshot` and their siblings keep their
names, flags and outputs. `tools/godot_gui.sh` picks the renderer, and it never builds the image —
with no Docker CLI, no daemon answering, no image built, or a capture path given relative (there is
no directory to bind by name) it prints one line saying which, and falls back to the windowed path
below. `GODOT_CAPTURE_RENDERER=desktop` forces that path, `=container` forces the container one
and *fails* rather than falling back when it cannot have it, and the default `auto` is the rule
above. All three say only where a *frame* is drawn, so a launch that takes none runs on the desktop
whichever one is set. A `SMOKE_HASHES` manifest records which renderer drew its frames, and the
comparison refuses to cross renderers exactly as it refuses to cross queues: two rasterisers, two
sets of bytes.

The one window is still activated as it opens and again on each scene change, so a sweep briefly
takes the front app away from you. `tools/focus_timeline.sh make smoke` measures that instead of
guessing: it wraps any command, samples the frontmost app for its whole lifetime, and prints the
timeline with runs of the same app collapsed, plus the steal count, the total and longest stolen
interval, and every restore that landed on some other app. It is macOS-only and says so (elsewhere
it runs the command untouched), exits with the wrapped command's own status unless the wrapper is
signalled (then it prints the partial timeline and exits 128+signal), and is deliberately in no
`make verify` gate — like the sweep it measures, it needs a display and a human's desktop. The
script's header comment owns the details, including `FOCUS_THIEF`.

A mode may carry a `+fog` suffix (`make smoke MODES="victory+fog"`) to rerun that scenario with fog
of war on. Fog is the only setting under which the scene hides units rather than just drawing them,
so two scenarios run both ways by default.

A mode whose name begins `menu_` boots the **main menu** instead of the board — the only scenarios
that photograph a screen the battle scene never draws:

```sh
make smoke MODES="menu_with_save"     # the title with Continue live, on a long-named board at DAY 128
make smoke MODES="menu_no_save"       # the same layout with an empty slot, Continue greyed out
make smoke MODES="menu_setup_context" # the map step over an all-human table, with the tier rule walked
make smoke MODES="menu_four_seats"    # the Players step on a four-army board: the Mode row, a row per seat
make smoke MODES="menu_players"       # the Players step on a duel
make smoke MODES="menu_custom_sides"  # the four-seat table with the side letters up
make smoke MODES="menu_replays"       # the recordings page, over a posed list of three
make smoke MODES="menu_campaigns"     # the war picker, every campaign on a fresh profile
make smoke MODES="menu_campaign_hub"  # one war's mission list, first mission open and the rest locked
make smoke MODES="menu_campaign_brief"    # that hub with the open mission's briefing up
make smoke MODES="menu_campaign_debrief"  # the page a won mission comes back through
make smoke MODES="menu_campaign_defeat"   # that page after a loss: the reason, and Retry leading
make smoke MODES="menu_campaign_interlude" # the page between two blocks of a war
make smoke MODES="menu_campaign_deep"      # that hub deep into a war: the one frame its list is scrolled
make smoke MODES="menu_commander_select"   # the commander page for seat 1: faction tabs, the roster grid, the seat chip
```

All twelve pose what they photograph, so a capture neither reads nor writes the running machine's
`user://save.json`, its recordings or its campaign profiles, and all twelve are tests as well as
pictures: each measures the
named chrome against the 640×360 logical frame and fails the run if any of it leaves. The first four
measure the whole centered menu column, its map caption, every seat row *and*
its primary actions; `menu_replays`, the six campaign pages and `menu_commander_select` photograph
their own page over a
hidden menu, so each measures that page's own heading, first row and button instead — the menu's
geometry is not what those pictures claim. The column is the
load-bearing witness — a too-tall one is centered into an offset that runs off both ends at once, so
no single child is reliable — and the first two exist to hold the rule that a save's presence may
never change the layout budget, which is what broke when Continue first pushed the title and **Quit**
out of frame. Enclosure is not the whole gate: rows a container has not sorted yet keep their minimum
size and stack on one spot, inside every frame and drawn in none of it, so the seat strip is also
asked whether it is the table it was dealt.

`menu_setup_context` adds the half a picture cannot prove: that the tutorial board leads the picker
and its description is printed, that the reserved caption holds
for *every* shipped board and not just the one on screen, and that a seat's tier follows who is in it
— it seats a computer and unseats it again, because a dimmed control photographs the same whether it
can be undone or not.

The cut-ins — combat and its capture sibling — have their own family of modes, because they are
deliberately suppressed while capturing — a mid-animation frame is what would make two identical
captures differ. These pose the overlay at a fixed moment of its own clock instead, and the combat
modes carry the matchup in the name:

```sh
make smoke MODES="cutin"                      # the frontline tanks, defender survives
make smoke MODES="cutin_ko"                   # the same pair, defender routed
make smoke MODES="cutin_volley"               # the same pair, frozen with the round still in the air
make smoke MODES="cutin:bomber:tank"          # any matchup, staged wherever it fits the board
make smoke MODES="cutin_skip"                 # walks a skip across every beat; must never hang
make smoke MODES="capture_cutin"              # a completing capture, late in its banner
make smoke MODES="capture_cutin_partial"      # an occupying capture, the property not yet flipped
make smoke MODES="capture_cutin_skip"         # the same skip walk over the capture cut-in
make smoke MODES="cutin_iron_commander"       # Iron v Verdant: the cut-in must wear the board's factions
make smoke MODES="capture_cutin_iron_commander"   # the same, on the marching squad and the property
make smoke MODES="cutin_scenery:mech:mech"    # fought over woods and mountain: trees one half, peaks the other
```

`cutin_volley` is the only one posed *before* the round lands, and that is its reason to exist: a
unit picks its weapon by matchup, so each weapon's own firing signature — the machine gun's
stream, the cannon's shell, the missile, the lobbed bomb, the torpedo's wake, the flak burst — is
only on screen while the shot is in flight. The impact frames show what a hit looks like and
nothing of what threw it.

The two `_iron_commander` variants are the only cut-in modes that run *with* commanders, and that is
their whole reason to exist: a commander-less side draws in the row its slot number names, so a
surface reading a team int where an atlas row belongs looks correct in every other capture. They
stage Iron against Verdant — rows 3 and 4, neither equal to its slot — and fight over a property
apiece, so the armies, the ground and the flipping building all carry a faction row.

`cutin_scenery` covers the other half of the ground plane. A terrain either *paves* that plane with
its own art or *stands* a drawn shape on it, and three shapes stand: `cutin_iron_commander` already
fights over a base and an HQ and so sweeps the buildings, but every other mode fights on plains,
road or open water, all of which pave — leaving trees and peaks photographed by nothing, though
either turns up the moment a unit fires from woods or a mountain. This one stands the pair on the
default board's adjacent woods and mountain, one shape per half, and carries its matchup because a
mountain takes foot and boot only.

Every cut-in mode is a test as well as a picture: each reads the atlas rows back off the posed art
and fails the run unless every one is the row `SideIdentity` gives that side. A cut-in painted in
the wrong faction's colours writes a perfectly good frame, so "a capture exists" could never have
been the check.

The variant names above are the whole set — plus the two the capture family composes,
`capture_cutin_partial_skip` and `capture_cutin_partial_iron_commander` — and a mode is checked
against it before anything is staged: `capture_cutin_partail` fails the run rather than quietly
posing a completing capture, and `cutin_iron_commandr` fails rather than photographing the
commander-less frame under the acceptance mode's name. A typo that still poses *a* cut-in is the
one thing the row checks cannot see, because the frame they check is correct — just not the one
that was asked for.

`cutin_skip` and `capture_cutin_skip` are the ones that are tests rather than pictures: each plays
the same cut-in ten times, skipping one frame later each time, and fails unless every run finishes
exactly once. Both call sites hold the whole interaction flow on that, so a cut-in that ever failed
to finish would freeze input for the rest of the session.

`--no-battle-anim` forces the cut-ins off for one run without touching the saved preference, which
is how "with the animation off, the match plays out identically" is checked against the offline
harness.

Run a single scene directly: `bin/Godot.app/Contents/MacOS/Godot --path . scenes/battle/battle.tscn`.

Thirty-one maps ship. The main menu leads with the teaching board and lists the rest smallest
first — `boot_camp`, `scrimmage`, `forge`, `powder_keg`, `foursquare`, `trident`, `compass`, `pinwheel`,
`timberline`, `arsenal`, `blackwood`, `riverline`, `isthmus`, `exclave`, `jet_stream`, `windrose`, `crossfire`,
`first_steps`, `meridian`, `the_straits`, `tideflats`, `the_slough`, `marchlands`, `coal_and_crown`, `ironworks`,
`atoll`, `steelworks`, `heartland`,
`causeway`, `confluence`, `bulwark` — so it opens on `boot_camp`, badged **Tutorial**, and prints the selected
board's size, army count (a range, `2–4 armies`, on a board where seats can be closed), property
count and one-line pitch in a caption under the grid (the per-cell tooltip repeats them for a mouse).
`foursquare`, `compass`, `pinwheel`, `windrose`, `marchlands`, `heartland`, `atoll`, `causeway`,
`confluence`, `coal_and_crown` and `bulwark` seat **four armies**, and so offer the one-tap table
presets in the seat strip.
`foursquare` is the smallest, 12×12 and the quickest full free-for-all in the roster: a seat in each
corner in reading order — 1 NW, 2 NE, 3 SE, 4 SW — laid out under a quarter turn rather than the
half turn `# symmetric` checks, so the two opposite pairs make a fair duel and every seat's nearest
cities sit the same distance out. It is also
a production board (below): nobody opens holding an army. `compass` puts an HQ and a
base at each compass point, with eight cities in a ring that closes under a half turn, so every
army's nearest two sit the same distance out. `pinwheel` seats its four at the same corners on a
14×14 laid out under the same quarter turn, `(x, y) -> (13 - y, x)`: four road blades leave their
own base, run the long edge clockwise and hook into the *next* seat's flank, so the opening question
is whether to race the wheel or cut the wooded hub in the middle. The infantry screens of
neighbouring seats meet on day 2; opposite seats — the fair duel, 1&3 or 2&4 — take until day 3.
`windrose` is the four-army air board: 17×17, laid out under a **quarter
turn** about its centre cell, seats at the corners in reading order — 1 NW, 2 NE, 3 SE, 4 SW — so the
opposite pairs 1&3 and 2&4 duel across the long diagonal. Each army opens on an HQ, a base, its own
airfield and two cities; a fifth, neutral airfield stands on the centre cell, and mountain ridges
wall each quadrant off from its two neighbours with one pass apiece, so armour meets a neighbour at a
chokepoint or goes the long way round through the middle while a t-copter simply crosses.
`marchlands` at 22×16 is the board built for the **2v2**: a wooded
ridge splits it north from south with four road passes over, seats 1 and 2 north of the ridge and
3 and 4 south, so `--sides=1+2v3+4` gives each pair a shared front and its own purse instead of two
armies standing back to back. It is not laid out on a quarter turn — a 22×16 rectangle cannot be —
but on the whole rectangle's symmetry, the two flips and the half turn, which carries every corner
onto every other: the 2v2 across the ridge is fair by the flip, an opposite-seat duel (1&3, 2&4) by
the half turn.
`atoll` is the naval one, and the first four-army board with water on it: four home shores at the
corners in the same reading order on a closed ring of land around one lagoon, a port each, and
eight neutral cities on a central island no road reaches. The whole board turns onto itself under a
quarter turn, which is what makes every seat's shore, dock and first city the same distance out.
`coal_and_crown` at 24×16 is the second board written **for** a grouping rather than dealt one, and
the first 2v2 that is deliberately not level seat by seat: seats 1 and 2 are the northern industry,
three bases and two cities each; seats 3 and 4 the southern territory, one base and four cities
each. Six properties a seat either way, so the sides open on twelve apiece and the same income, and
what its `# grouping 1+2v3+4` tag claims — allied seats identical kind for kind, neither side
out-owning the other's total — is exactly what the parity lint checks. The missing factories are
paid for in board state and nothing else: broken ground in the south against the north's open
plains, forward cities against a rear third base, and one extra mech to each southern seat. The
middle two rows are the coalfield, four neutral bases and eight neutral cities laid out the same
either side of the line.
`heartland` at 28×20 opens the grand tier: a lattice of 48 neutral cities, **two bases** to each
seat's one HQ, roads down the diagonals to a central crossroads, and woods for cover rather than a
chokepoint anywhere — the economy scales with the area, so a board this size still escalates.
`causeway` at 30×22 and `confluence` at 32×24 continue it, and `bulwark` at 49×32 — 1568 cells to
`confluence`'s 768 — is the **largest board in the game**: the one board authored *for* a grouping
and deliberately not fair seat by seat, three allied seats on the north edge against a lone army dug
in behind a mountain rampart, its `# grouping 1+2+3v4` header tag the claim the parity lint checks.
`causeway` is four island homes joined to a neutral mid-sea chain by bridges: the land is
a tree with no loop in it, which is what lets every army march on every other *and* leaves the water
one body every port opens onto. `confluence` is the only four-army board where **every seat fields
all three domains** — two bases, an airport and a port apiece, four rivers running into one central
sea, and a harbour island of neutral docks nothing walks to. It is the board a 3v1 wants, and asks
which domain the three will neglect.

Both grand water boards are **slow, and worth knowing about before you start one**. A
computer-versus-computer free-for-all on either tends to run past forty days without an army falling
— `causeway` is more than half water and the bridges are its only crossings, and `confluence` is
simply a lot of ground to hold. `confluence` settles fastest as a 3v1, inside a fortnight. For both,
a shorter day cap or a human at the table suits them better than an unattended match.

`trident` seats **three**, each a prong of the fork around a central massif, where the only grouping
worth naming is a pair against the odd one out. Every other shipped board is a duel. `boot_camp` is
also the only board the first-match mission strip runs on — see **Controls** below. `jet_stream`
and `the_straits` are the boards air and naval units were added for: the first puts an airfield
behind each front, the second a port on each coast of one shared channel.

The newer duels are each built around a single idea, and each one's header states it. `exclave`
(20×14) puts every army's HQ in the *other* army's corner, walled into a mountain pocket whose only
armour door is a one-cell road gate — boots climb the wall anywhere, nothing drives it — and a
detachment of four holds it, with a city of its own to repair on: your bases and cities are
home, the crown you cannot lose is not, and the shortest march to a match-ending capture is the one your own
infantry make on turn one. Neither home base is within a two-turn march of the crown it faces, so a
pocket falls to an army that walked to it rather than to the base next door.
`powder_keg` (14×10) is the roster's smallest economy: an HQ and one base a side,
two neutral cities and nothing else, so three properties a seat pays 3000 a turn and the army you
open with is very nearly the army you finish with — what grows over those days is the Command Power
meter, which charges off damage rather than off income. `blackwood` (18×13) is the board fog was
drawn for: woods nearly wall to wall, exactly two roads — one running north-west to south-east, the
other north-east to south-west, crossing in the middle — and fourteen properties. Off the roads
nothing is visible past an adjacent tile, so the recon's five tiles of sight pay for themselves and
an ambush on the move is the ordinary way a march ends. It plays with fog off; it is simply a
quieter board then. `the_slough` (22×15) promotes `riverline`'s crossing rule to a whole front: the
middle three rows are fen wall to wall — five at the flanks — and the only ground a vehicle crosses
is a two-cell causeway. A mech wades the middle in two turns and infantry in three, so the armour
queues while the boots go round it, and artillery ranges the far bridgehead without crossing at all.
`tideflats` (20×16) is the second naval duel: two coasts with a tidal apron on each, joined by a
single two-cell causeway — road down the beach, bridge over the deep water, road up the far side.
Shoal costs every land class 1 and carries no defence at all, so the aprons are fast ground with
nothing to hide behind, and everything that walks between the coasts does so inside a hull's reach.
The sea runs right around the board, which is what keeps it one body all four docks open onto.
`meridian` (40×8) is the corridor: mountain walls the top and bottom rows for twenty-eight of the
forty columns, so the fight happens in a six-row channel with a home at each end and no way round
either. Reach and rotation decide it — artillery and rockets fire down the length of the channel
from behind a screen that has to be relieved before it breaks — and the only flank that exists is
overhead, which is what the airfield behind each home is for. At 320 cells it is long rather than
large: `bulwark` keeps the largest-board title, and the menu's backdrop with it.
Three of the older boards have since been retrofitted with the domains that suit them — `isthmus`
gained a port and a landing beach per side, `ironworks` and `crossfire` an airfield each — while
`boot_camp`, `first_steps`, `scrimmage`, `timberline` and `riverline` deliberately stay land-only,
because each is built on a barrier that wings or hulls would simply erase — or, for `boot_camp`,
because the five things it teaches are the land game's. `foursquare`, `compass`, `pinwheel`,
`trident`, `marchlands`, `windrose`, `heartland`, `coal_and_crown` and `bulwark` carry no water
either: the computer
cannot plan a ferry, so a board it may have to fight
across in any grouping has to let every army reach every other on foot — which on `windrose` leaves
the air as the one domain that ignores the board's walls. `atoll` is how a four-army
board carries a sea anyway — its land is one closed ring, so every army can still walk to every
other, and its water is one lagoon every dock opens onto, so a fleet built at any port can sail to
any other without a transport. The island in the middle is the one thing on it a ferry is needed
for, which is why it is a prize a player takes and the computer leaves alone.
`heartland` seats its armies at the corners in reading order — 1 NW, 2 NE, 3 SE, 4 SW — so its
fair duel is an opposite pair, 1&3 or 2&4, the same convention `foursquare`, `pinwheel` and
`windrose` follow on their squares (`compass` seats its four at the compass points, and `trident`'s
three are the prongs). The plan's rotational convention assumes a board that turns onto itself;
`heartland` is 28×20 and cannot, so it is laid out under the rectangle's own symmetry instead,
mirrored left-right and top-bottom. Every seat's corner is then a reflection of both its
neighbours' and an exact half-turn of its opposite's: no seat is favoured, and each has the same
near neighbour (15 cells of HQ separation across the short axis) and far one (23 across the long).

`forge`, `foursquare`, `arsenal` and `steelworks` are the production boards, and the only ones that
hand out **no starting units at all**: what you get instead is factories. On `forge`, `arsenal` and
`steelworks` that means two to four bases a side where the rest of the roster tops out at two, an
owned airport a side on the larger two, and neutral bases and airports to expand production itself.
`foursquare` is the lean one and the four-way answer to `forge`: one base an army, no airport, no
neutral base — just twelve neutral cities — so 2000 a day until somebody takes ground, and the
whole match is the escalation curve. The opening is a build order rather than a march, and
`steelworks` at 26×18 is the largest of the duel boards. An empty day 1 is legal without any rules
change: defeat is only ever checked when a unit dies, and the AI's planner already falls through to
production when it has nothing to move.

Command-line flags still override the menu so demos and tools can skip it: `--map=crossfire`,
`--hotseat`, `--fog`, `--difficulty=hard` (or `--difficulty=2:hard,4:easy`, one tier per computer
seat), `--speed=quick`, `--seats=1,3` (which of the board's seats
play — an unnamed seat stays empty: its units never enter and its properties open neutral),
`--co=alina_ward,viktor_draeg` (one id per playing seat in seat order; any of them may be left blank
for no commander) and `--sides=1+3v2+4` (armies joined by `+` stand together, groups separated by
`v` fight each other) — e.g.
`bin/Godot.app/Contents/MacOS/Godot --path . scenes/battle/battle.tscn -- --map=crossfire --fog`.
`--sides=1v2v3v4` and an absent flag are the same free-for-all; a grouping that cannot be read, or
that leaves the board's armies with nobody to fight, is reported and the free-for-all played instead
— as is one allying a seat the same launch closed. A `--seats=` naming a seat the board never deals,
naming one twice, or leaving fewer than two armies is refused and no match is built.

Adding a map is dropping a `.txt` in `maps/` — the menu auto-discovers it and `tests/unit/`
holds it to the playability invariants (one HQ and a base per side, reachable HQs, the same
properties dealt to every seat kind for kind, a claimed `# symmetric` tag that actually mirrors)
and plays an AI-vs-AI match on it. A board authored for one grouping declares it — `# grouping
1+2+3v4` — and that property check moves from the seat to the side: allied seats still match kind
for kind, and a side fielding no more armies than its opponents do between them may not out-own
them all combined. The tag is a claim the lint checks, never an instruction a match follows; a
launch still plays whatever `--sides=` says. Boards that use the
water get four more: every port opens onto sailable sea, all of a map's ports share one body of it
(the AI cannot ferry, so a fleet it cannot sail to is a fleet it can never fight), every beach is
reachable by a lander, and no beach chain quietly joins two landmasses — a shoal costs every land
class exactly what road does, so a careless one is a bridge. See the format at the top of
`core/map_data.gd`; the first comment line is the tooltip description.

Any Godot 4.7+ works too — open the project folder in the editor.

## Mobile builds (Android)

`make export-android` packages a debug APK into `build/android/`. It imports first, the way
`make run` does, and the preset is committed as `export_presets.cfg` — landscape, arm64-v8a, GL
Compatibility, the prebuilt template (no Gradle, no NDK). **No signing secret is in the
repository**: a debug build is signed with the machine's own `~/.android/debug.keystore`, named in
the editor settings, and `.gitignore` refuses `*.keystore`, `*.jks`, `*.apk` and `*.aab`.

Three one-off machine steps, none of them committed:

```sh
# 1. Export templates matching the vendored engine (4.7.1), ~1.3 GB.
curl -sL -o /tmp/templates.tpz \
  https://github.com/godotengine/godot/releases/download/4.7.1-stable/Godot_v4.7.1-stable_export_templates.tpz
unzip -q /tmp/templates.tpz -d /tmp/tpl
mkdir -p ~/Library/Application\ Support/Godot/export_templates/4.7.1.stable
cp -R /tmp/tpl/templates/* ~/Library/Application\ Support/Godot/export_templates/4.7.1.stable/
```

2. An Android SDK with platform-tools, build-tools and accepted licences, plus a JDK. Godot's
   toolchain targets 17; **OpenJDK 21 exports and signs fine** — the only noise is a
   "Could not find version of build tools that matches Target SDK" line, which picks an older
   build-tools and signs correctly.

3. Point the editor at all three, in
   `~/Library/Application Support/Godot/editor_settings-4.7.tres`:

```
export/android/android_sdk_path = "<home>/Library/Android/sdk"
export/android/java_sdk_path = "/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home"
export/android/debug_keystore = "<home>/.android/debug.keystore"
```

Then `make export-android`, and `adb install -r build/android/grid_commanders.apk`.

`display/window/handheld/orientation="landscape"` in `project.godot` is the one engine line the
mobile work added; it declares the default the engine already applies, so no pixel moves.
`window/stretch/scale_mode` stays **absent** on purpose: an Android short edge of 1080 or 720 over
the 360-line canvas is a window scale of exactly 3.000 or 2.000, so the board is already stable on
whole texels and integer mode would buy nothing while costing screen. iPhone's 3.250 / 3.275 is a
different arithmetic and a separate measurement.

## Mobile builds (iOS)

`make export-ios` writes an **Xcode project** into `build/ios/` — the preset sets
`application/export_project_only`, so the export needs no signing identity and the archive is
Xcode's to make. **No identity is in the repository**: `export_presets.cfg` carries a placeholder
team id (the engine refuses to export without one, even project-only), and

```sh
make export-ios IOS_TEAM_ID=<your 10-char team id>
```

writes the real one into the *generated* project, which is gitignored build output. Machine setup is
the 4.7.1 export templates from the Android recipe above, plus Xcode with the iOS platform support
installed.

Then open `build/ios/grid_commanders.xcodeproj`, or build it from the command line:

```sh
cd build/ios
xcodebuild -project grid_commanders.xcodeproj -scheme grid_commanders \
  -configuration Debug -sdk iphonesimulator -arch x86_64 CODE_SIGNING_ALLOWED=NO build
```

Two toolchain facts are why that command reads the way it does. The 4.7.1 template's simulator slice
of `grid_commanders.xcframework` is **x86_64 only** — `lipo -info` on it says so — which is why the
architecture is pinned rather than left to the Apple Silicon default. And Xcode needs its iOS
platform support component installed (`xcodebuild -downloadPlatform iOS`): without it the build stops
at `Found no destinations for the scheme` before compiling anything, and a toolchain holding the SDK
without that component has `actool` and `ibtool` refuse the asset catalog and the launch storyboard.

`window/stretch/scale_mode` stays absent on iOS too, and here that is a reading rather than
arithmetic. Measured on an iPhone 15 simulator (1179 short edge, window scale 3.275): the picture is
2096x1179 with a 230px letterbox bar a side, and the type carries **no blended pixel at all** — a
pixel face is rasterised at the final resolution under `canvas_items` stretch, so a fractional window
scale does not soften it. Integer mode snaps the picture to 1920x1080, which costs 8.4% of the short
edge and 16% of the picture's area, and it does not make the type's stems more even. What it does fix
is texture art, where the fractional lattice leaves 1px slivers. Neither reading is worth the screen,
so the desktop decision is repeated rather than reopened.

## Windows build

`make export-windows` writes `build/windows/GridCommanders.exe` and its `.pck`, unsigned, from any
host with the 4.7.1 export templates. This is the build with the full look: it draws with Godot's
Forward+ renderer, where the browser, phones and the stream keep the Compatibility one.

## Graphics

On a desktop the 3D board is lit as a tabletop: weather that changes every three days, wet ground
and lamps, waves, wind in the grass, a lens with real focus, and burning wrecks in the battle
scenes. None of it is a rule — a storm slows nobody. The **Graphics** row of the main
menu's Settings page steps **Low / Medium / High / Ultra**, remembered for this machine;
`--graphics=ultra` and `--mood=storm` (`dawn`, `clear`, `overcast`, `golden`, `dusk`) set one launch.
`--rendering-method gl_compatibility`, before the `--`, draws the plain look the browser has.

## Web build

`make export-web` writes the browser build into `build/web/` in the layout production serves: the
crawlable **landing page at the root** (copied from `deploy/web/site/`) and the **game under
`play/`** — `index.html`, `index.js`, `index.wasm`, `index.pck`, the audio worklet and the icons.
It imports first, the way the mobile
targets do, and the preset is committed as `export_presets.cfg` (`Web`). Machine setup is the 4.7.1
export templates from the Android recipe above, nothing more. **Threads are off in the preset**: a
single-threaded page needs no cross-origin-isolation headers, so any static server hosts it and iOS
Safari runs it. **The PWA is off**, by measurement: Godot's service worker serves the engine and
the pack cache-first once it holds them, so a returning player's first visit after a redeploy ran
the old build — the preset's comment has the reading. **A phone plays full screen** all the same:
the game page asks for fullscreen on the first tap and turns to landscape (Android, iPad), and an
iPhone, which has no such call, gets it from **Add to Home Screen** through
`deploy/web/site/manifest.json` — a manifest with no service worker, so every launch still loads
the current build. `make serve-web` serves the folder at `http://127.0.0.1:8060/` for a local
check, landing page and `/play/` both.

### The public site

`deploy/web/site/` is the whole of gridcommanders.com's front door: one hand-written `index.html`
with inline CSS and no build step, the sharing card `og-battle.png` (1200x630), a favicon,
`robots.txt`, `sitemap.xml`, and the home-screen `manifest.json` with its two icons. `art/` holds
the page's renders of the painted models, its fonts, and `roster.json`, the copy of `data/` its
matchup tray reads: after a balance change run `tools/check_web_site.py --write-roster`, because the
gate fails until the copy matches. The renders do not refresh themselves when a model changes. The
landing page carries the search and social
metadata — title, description, canonical, Open Graph and Twitter tags, a JSON-LD `VideoGame` block
— and the game page carries its own description and canonical through the Web preset's
`html/head_include`. `tools/check_web_site.py` is the gate, run by `make check` over the sources and
by `make export-web` over the built tree; it asserts what a crawler sees, including that "Advance
Wars" appears only in body copy, never in a title, a heading or `og:title`. Copy for itch.io and
community posts is `docs/off_site_copy.md`.

Four steps are the owner's, in a dashboard rather than in this repo:

1. **Google Search Console** and **Bing Webmaster Tools** — verify the site. The Google code is
   already in the `google-site-verification` meta tag of `deploy/web/site/index.html` (a URL-prefix
   property for `https://gridcommanders.com/` verifies with one click; a Domain property needs the
   same code as a DNS TXT record on the apex). Paste Bing's code into the empty `msvalidate.01` tag
   and redeploy.
2. **Submit `https://gridcommanders.com/sitemap.xml`** in both consoles.
3. **Cloudflare Web Analytics** — done on the Cloudflare side: the site is on *automatic* setup
   (the edge injects the beacon into every HTML page, EU visitors excluded), so the commented
   snippet at the bottom of that same file stays commented. Switch the site to "JS snippet
   installation" there before uncommenting it, or the page would carry the beacon twice.
4. Optionally, a Cloudflare **redirect rule** sending `www.gridcommanders.com` to the apex, so the
   host the canonical tags name is the only one indexed.

The mini PC runs it as a docker-compose stack under `deploy/web/`: an nginx container holding the
export (`deploy/web/Dockerfile` exports inside the image, so the host needs Docker and nothing
else) and a `cloudflared` tunnel in front of it. The recipe:

```sh
git clone <this repo> && cd grid_commanders
# In Cloudflare Zero Trust: Networks → Tunnels → create one, add a public hostname
# whose service is http://web:80, and copy the tunnel token.
cp deploy/web/.env.example deploy/web/.env   # paste the token in
deploy/web/deploy                             # git pull, build, up, wait for /healthz
```

After that first run the site deploys itself: every green push to `main` runs the `deploy` job in
`.github/workflows/verify.yml` on the host's own GitHub Actions runner, which fast-forwards that
checkout to the tested commit and runs the same script. It never runs for a pull request, and only
after `verify`, `audio`, `sprites` and `portraits` are all green. To redeploy without a commit, press
**Run workflow** on the verify workflow in the Actions tab. The runner is a one-time install on the
host:

```sh
deploy/web/setup_runner "$(gh api -X POST \
  repos/hanscanonico/grid_commanders/actions/runners/registration-token --jq .token)"
sudo ~/actions-runner-grid/svc.sh install "$USER" && sudo ~/actions-runner-grid/svc.sh start
```

Running the script by hand stays the fallback when Actions is not an option.

`deploy/web/deploy --no-pull` rebuilds the checkout as it stands; `DEPLOY_REF=<sha>` pins a commit.
A build that never answers `/healthz` rolls back to the previous image and then fails loudly.
`docker compose -f deploy/web/docker-compose.yml up -d web` brings up the server alone, without a
token, on `127.0.0.1:8090`. If the existing stock_market tunnel should serve it instead, add a public
hostname to that tunnel pointing at this stack's `web` service — the two only need to share a Docker
network.

### Analytics (PostHog)

Both pages load `deploy/web/site/analytics.js`, served as `/analytics.js`, which holds the one
PostHog key (EU cloud, `https://eu.i.posthog.com`) and the consent banner. Setting the key back
to `phc_REPLACE_ME` turns analytics off — no banner, no request to PostHog.

It tracks page views and page leaves on the landing page and `/play/`, never `/admin`, and four
in-game events the game sends through `Analytics.track` (`scenes/common/analytics.gd`, a no-op
off the web), posed by `BattleAnalytics` (`scenes/battle/battle_analytics.gd`): `match_started`
(mode, map, players, humans, difficulty, resumed), `match_ended` (mode, map, result, day),
`campaign_mission_started` and `campaign_mission_cleared` (campaign, mission). A playback or a
watched Balance Lab row reports nothing, and a board the player made is reported as `custom`.
Autocapture and feature flags (`/flags`) are off. Session replay starts only after Accept and copies
the game canvas at 4 frames a second (Godot keeps its WebGL frames readable, which the copy needs).
Replay must also be switched on in the PostHog project settings, which `analytics.js` reads at load.
It takes the screen, mouse and clicks only: `analytics.js` turns off the console logs and network
timings those settings would add. The settings load for every visitor, so heatmaps, dead clicks or
exception capture switched on there would run before a visitor chooses. Leave them off.

Consent: until a visitor chooses, PostHog keeps its state in memory — no cookie, no localStorage —
so a visit counts but a return visit is not recognised. A thin bar at the bottom offers Accept and
Decline; Accept switches PostHog to cookie persistence and starts the replay, Decline stops
capturing, and the choice is kept in localStorage (`gc-analytics-consent`), so a visitor who
declined never loads PostHog again. A stored `granted` is an Accept from before the bar named the
recording: that visitor keeps the cookie, is not recorded and is asked again.

### The admin page

`https://gridcommanders.com/admin/` is a read-only site monitor with two panels.

**Players** is the one to read for people, and the page opens on it. It reads PostHog: visits, how
many opened the game, played a match and finished one, the median time in game, and tables by page,
country, referrer, device, match mode, map and campaign mission. The collector asks
[PostHog's query API](https://posthog.com/docs/api/queries) from the server, so the key never
reaches the page, and it keeps each range's answer for five minutes. It counts only the site's own
hosts, because a local build posts to the same project. A visit is a PostHog session rather than a
person: a visitor who has not accepted the banner keeps nothing on their device, so each page they
load is a new visit. Someone who declined counts on that one page and never again, and an ad blocker
hides a visitor altogether. PostHog's MCP server is for AI agents and logs in through a browser, so
a deployed page cannot use it; this panel calls the API underneath it.

**Server traffic** is the first-party monitor, and it counts every page request nginx saw, so it
includes the scanners PostHog never hears from. It shows pageviews and unique
visitors per day, broken down by landing page, country, referrer host, device class and UTM
campaign, plus how long a visit lasts — average session, the engaged share, a session-length
breakdown and time on page for the landing page against the game. It is fed server side — nginx
mirrors each page request to a small Python collector (`deploy/web/admin/`) that keeps daily
aggregates in SQLite. Duration is the one thing a mirrored request cannot show, so both pages send a
tiny inline heartbeat to `POST /beat` every 30 s while they are visible: the beat carries the page
path and no identifier, the collector derives the same day-salted visitor hash from the request as
it does for a page view, and a session is the number of distinct 30-second slots it beat in. The
route is rate-limited and size-capped at nginx and answers 204 whatever happens, so a blocked
beacon or a stopped collector changes nothing a visitor sees. It is cookieless and stores no IP: a
visitor is a hash salted with the day, so the same person counts once a day and cannot be followed
across days. Bots are dropped by user agent. Raw events are deleted after 90 days; the aggregates
are kept. The collector runs in its own container with no published port, and the site serves
normally whether it is up, down or absent. `make admin-test` and `make admin-lint` are its gates
(`make web-test` / `make web-lint` aggregate the hosting stack's), and CI runs them before deploying.

Access is **Cloudflare Access**, not an app login. Three keys in `deploy/web/.env`:
`ADMIN_ACCESS_TEAM`, `ADMIN_ACCESS_AUD` and `ADMIN_HASH_SECRET`. **Until they exist `/admin`
answers 403 by design** — there is no other way in and no fallback. The owner's steps, in order:

1. Cloudflare **Zero Trust → Access → Applications → Add an application → Self-hosted**.
2. Domain `gridcommanders.com`, path `admin`.
3. A policy that allows the owner's email, and nothing else.
4. Copy the application's **Application Audience (AUD)** tag into `.env` as `ADMIN_ACCESS_AUD`, and
   the **team domain** (the name before `.cloudflareaccess.com`) as `ADMIN_ACCESS_TEAM`.
5. `openssl rand -hex 32` into `ADMIN_HASH_SECRET`. Changing it later restarts today's unique
   counts; leaving it blank restarts them on every container start.
6. Redeploy (`deploy/web/deploy --no-pull`, or push to `main`).

The Players panel needs one more key, `ADMIN_POSTHOG_KEY`. Without it the panel says so and asks
PostHog nothing; Server traffic works either way.

1. In PostHog, open your account settings, then **Personal API keys**, and create a key with the
   **Query Read** scope and, if the form offers it, access to this project alone. The key is shown
   once. It looks like `phx_…`.
2. With the key on the clipboard, install it on the host. It is piped rather than typed, so it never
   reaches a shell history or a screen. The checks leave `.env` alone unless the clipboard holds a
   key and the file's other secrets can be carried over:

   ```sh
   pbpaste | ssh <user>@<host> 'read -r key; umask 077
     case "$key" in phx_*) ;; *) echo "The clipboard holds no phx_ key."; exit 1 ;; esac
     cd <checkout>/deploy/web && test -r .env &&
     { grep -v "^ADMIN_POSTHOG_KEY=" .env; printf "ADMIN_POSTHOG_KEY=%s\n" "$key"; } > .env.new &&
     mv .env.new .env && docker compose up -d admin'
   ```

3. To stop your own visits counting, make each browser of yours one that declined: press **Decline**
   on the banner, or, where you already accepted, run
   `localStorage.setItem("gc-analytics-consent", "denied")` in the console on the site. PostHog never
   loads there again. It covers later visits only, and only that browser's store for that host: `www.`
   keeps its own, and a private window starts empty. Removing the item brings the banner back, though
   after **Decline** PostHog's own opt-out stays, so that browser sends nothing until you press
   **Accept**.
   PostHog's internal and test user filter cannot do this job. The project discards client IPs, so
   there is no address to filter on, and the filter's person and cohort entries read person profiles,
   which anonymous visitors do not have. The panel still applies the filter, but the site identifies
   nobody, so those entries remove no one.

`/admin` is excluded from `robots.txt` and absent from the sitemap, and every response it sends
carries `no-store` and `noindex`.

What differs in a browser: audio starts on the first click, because the page cannot play sound before
a gesture; saves, settings, campaign progress and editor maps live in the browser's own storage, not
in a file on disk; the command-line flags do not exist there; the menu shows no Quit, since a tab
cannot close itself; and a hidden tab pauses the game outright, because the browser stops drawing
it — a computer turn that seemed to hang while you were away resumes when the tab is back.

## Twitch stream

The mini PC can play the game against itself around the clock and stream it to Twitch, from a
docker-compose stack under `deploy/stream/` that is separate from the site's. Each match is a Hard
duel on a random board from `deploy/stream/boards.txt`, between two random commanders, on the 3D
board with sound. A card names the next match between games. Under the top bar a caption names the
current one, and a gold line under it says where to play: `gridcommanders.com/play`.

```sh
# A private preview: with no key it records its last five minutes inside the container.
deploy/stream/deploy
docker compose -f deploy/stream/docker-compose.yml logs -f stream
docker compose -f deploy/stream/docker-compose.yml exec -T stream \
  cat /run/stream/preview/part0.mp4 > part0.mp4

# Going live: paste the key from Twitch's Creator Dashboard into a mode 600 file.
cp deploy/stream/.env.example deploy/stream/.env && chmod 600 deploy/stream/.env
deploy/stream/deploy

# Off, and it stays off.
docker compose -f deploy/stream/docker-compose.yml down
```

When it is on, a green push to `main` that changes the game rebuilds and restarts it after the site
deploys, which cuts the match in progress. A push that changes only what
`deploy/stream/Dockerfile.dockerignore` lists, such as the docs or the site, leaves it on air. When
it is off, a push leaves it off. A private preview counts as on, so if `deploy/stream/.env` holds a
key by then, the next push that changes the game goes live. A failed stream build does not fail the
site's deploy and leaves the running stream alone.

The numbers, measured on the mini PC (i5-12600H, Alder Lake iGPU) on 2026-11-01 at 720p and 30 fps:

| Board and renderer | Frames per second | Load |
|---|---|---|
| 3D on the software renderer | 1-4 | 11 cores |
| Flat board on the software renderer | 30 | 4-5 cores |
| 3D on the Intel GPU, while encoding | 30, dipping to about 27 | about 2 cores, box about 13% busy |

So the GPU is required. Xvfb has none of its own, so VirtualGL hands the game's OpenGL calls to
`/dev/dri/renderD128` and copies each finished frame onto the virtual screen. If no GPU answers at
startup the container stops and says so rather than burn every core at 1 fps. The first match after
a start compiles shaders and stutters for about ten seconds; later ones reuse the cache.

Nothing the show writes reaches the disk: a size-limited tmpfs holds the game's data, the build
turns the game's log files off, and the container's log is capped at 30 MB. One game process per
match means a crash costs that match. The encoder is a separate loop, so it reconnects by itself
when Twitch ends a broadcast at its 48-hour limit or the network drops. It checks Twitch's certificate
before sending the key and scrubs the key from anything it prints, though anyone with a shell on the
host can read it in `ps` or `docker inspect`.

## Main menu

The game boots to the title: **Continue**, **Skirmish**, **Campaign**, **Replays**, **Map Editor**,
**Settings** and **Quit**. **Battle animations** (the full-screen combat and capture cut-ins) and **Menu
motion** (the board drifting behind the menus and the campaign pages revealing a line at a time) are
saved device preferences, on by default, and live on the **Settings** page. **Continue** resumes
the save with its own map, fog setting, difficulty, commanders, grouping and AI sides. A line
under it names what it would resume — `DAY 13 · ARSENAL` — so the menu alone answers whether the save
is the match you meant. With nothing to resume the line reads `NO SAVED MATCH`; with a save this
build cannot open — a truncated file, a damaged one, or a board that has moved since — it reads
`SAVED MATCH UNREADABLE` and says why underneath, because being told you never had a save is the
wrong thing to hear about one you did. Either way the button is greyed out (disabled, not hidden).
**Campaign** opens the campaign select (see Campaigns below), **Replays** opens the recordings
page (see Replays below), and **Quit** exits.

**Skirmish** walks two steps; **Back** and Escape step back and lose nothing, and the setup is
remembered for next time.

**Choose a map** is the whole roster beside a preview of the board in hand: its size, army count,
property count and pitch. The first cell is **Random**: pressing it picks a board for you — any in
the roster but the teaching board and the one already in hand — and selects it, so the preview shows
the board the match will actually be played on.

**Players** deals one row per army the board seats. Each row is one selector, pressed to step through
**Human**, **CPU Easy**, **CPU Normal**, **CPU Difficult**, **CPU Brutal** and **Empty**, and its
**general**: a face and a name, or **No commander** (the default), CPU seats included. Pressing the
general opens the commander page for that seat alone, and the menu remembers each seat's pick. A
closed seat brings no army at all — its units never enter and its properties open neutral for the
others to take — and the selector steps over **Empty** whenever closing one more seat would leave
fewer than two armies. The defaults — every seat open, seat 1 human, every other seat the computer's,
every army its own side — mean **Start Match** works without touching any of it. Putting a person in
every seat is the old hot-seat game.

A board seating three or four adds a **Mode** row of one-tap tables — **Free-for-all**, **2v1** or
**2v2**, **3v1**, **Duel** and **Three-way**, as the seats allow — each setting the seating and the
grouping together (**Duel** seats the opposite pair, 1 and 3). **Custom** shows a side letter per
seat, **A** to **D**: armies sharing a letter fight as allies. **Start Match** greys out, and says
why, if fewer than two armies are seated or the letters leave nobody with anyone to fight.

Nothing decision-critical is behind the mouse: **Speed** and **Fog of war** each print a one-line
explanation, and how well the computer plays is in the seat's own selector, not a match-wide setting
(see Difficulty below). Each setting's dotted-underlined label — **Speed**, **Fog of war** — still
elaborates in a tip anchored to it, on hover or on keyboard focus, and so do the line under
**Continue** and the Random cell; leaving, tabbing away or pressing Escape dismisses one.

The commander page picks one seat's general. The chip along the top names the seat and says
**CPU** for one the computer plays; a general another seat already commands is greyed and says which
seat holds them. Four faction tabs and a peer portrait per member let you browse; one focused card
shows the highlighted general's doctrine and Command Power in full (no hover tooltips), and a
deliberate **No Commander** plays the plain rules. Mouse, keyboard, and controller all navigate it:
**Enter** confirms the pick, **Esc** or **Back** returns to the menu with the seat unchanged, and
either way focus lands back on that seat's chip.

In battle the side in hand gets a portrait and charge meter in the docked bottom HUD bar — the
portrait field in the side's resolved faction colour, the power named beside the meter it charges,
and a readout that reads the live charge, `READY · F`, or `ACTIVE` — plus a faction-tinted
activation card when a power fires, a reference sheet from the map menu carrying one card per army
in the match, allies side by side (which also says what makes the meter rise), and a portrait on
the victory screen.

## Map editor

**Map Editor** on the main menu opens a board you paint yourself (`make editor-screenshot` boots it
straight). It opens on a blank 20x15 board you can resize as you paint, and **Open** picks up one of
your own instead — or a shipped one, which opens as an untitled copy, since a name the game already
ships is refused. The terrain palette is down the left, the owner seat, the starting army and the two size steppers down the right, and
whichever you last picked from is the brush the next press on the board lays: arrows walk the
cursor, Enter paints, `+`/`-` zoom, and the mouse paints a stroke while it is held. On a desktop
the board is the 3D table a match is played on, and `V` swaps it for the flat one. The toolbar
across the top carries **Undo**, **Redo** and **Erase**: undo steps back one whole stroke — a press,
a drag, a resize — and Ctrl/Cmd+Z does the same, with Ctrl/Cmd+Shift+Z or Ctrl/Cmd+Y for redo;
Erase is the brush that empties a cell entirely, its terrain, its owner and whatever stood on it
(the **No unit** row in the army column still only takes the unit off). The seat picked
under **Owner** is who every brush works for, so a building laid while a seat is picked is that
seat's the moment it goes down; pick the **—** chip, the one nobody owns, to lay the neutral
properties both sides fight over.
Under the board is every reason the map is not yet playable — an HQ nobody owns, two HQs for one
seat, a unit standing on a property — read from the same validator the picker keeps unplayable
boards out with, and each complaint rings the cell it names. Save is closed until the list is empty.

Your boards live in `user://maps` as the same plain `maps/*.txt` text every shipped board is, one
file per board named after the board — so a saved map loads, thumbnails, resolves through `--map=`
and plays through exactly the code a shipped one does, and it can be copied between machines or
hand-edited outside the game. They appear at the end of the menu's map grid badged **Custom**, with a
**Manage map** link beside the caption — rename it, take a copy to draw on, or delete it. The link
is up only while one of your own boards is in hand: none of the three may be done to a shipped
board, and a board of yours never joins the shipped roster (`MapCatalog.paths()` is the game's own
boards alone).

On a touch build — a phone, or `--mobile` on a desktop — the two brush columns move into a
**Brushes** sheet the header opens, giving the board the whole screen: a tap paints, a dragged
finger walks the board under it, and two fingers zoom the same whole rungs a key does. Picking a
brush closes the sheet, because the press after it is meant for the board.

## Controls

By default you play the first side and the computer plays the rest; the seat strip in the menu is
what changes that. A computer turn plays itself — play is blocked while the AI moves, attacks,
captures, and builds (a confirm during it answers *CPU turn.* rather than going quiet), and the
cursor follows each of its actions so you can watch. Cancel is the one key that still acts: it
pauses the turn and opens the map menu (see the controls list below). `make hotseat` drops the AI
and lets two players share the keyboard instead.

Either way, only the team whose day it is can act; a banner announces each turn and the cursor
jumps to that team's first property. Every banner — the day card, the save and speed confirmations,
"Ambush!", an army's elimination, a power's activation card — holds play for its beat, and any key,
mouse button or pad button skips it. The press does that and nothing else: it never lands on the
board underneath, and no menu opens beneath a banner.

A first match on `boot_camp`, the **Tutorial** board, opens with a **mission strip** over the grid:
the objective line and five hints — select, move, capture, build, end turn — each retiring for good
the first time you perform it, on your own actions only (the computer taking a city retires
nothing). Every other board is an ordinary match: no strip, and nothing retired behind your back.
Retirement is a device preference in `user://settings.cfg`, so hints never come back across a
relaunch; `--reset-hints` forgets them all for one machine, which is how a fresh install is staged
for testing.

On a controller, the D-pad or left stick moves focus and the grid cursor. The bottom face button
(A / Cross) confirms, the right face button (B / Circle) cancels or opens the map menu, the right
shoulder (RB / R1) zooms in and the left (LB / L1) zooms out, the left face button (X / Square)
shows a unit's range, the left stick's click (button 7) raises and lowers the threat lens, the
Start button (Options / Menu, button 6) lowers and raises a campaign mission's card, the Back
button (Select / View / Share, button 4) jumps to the next unit that can still act, and the top
face button (Y / Triangle) fires a ready Command Power. The same
face buttons confirm and back out of menus. One push of the stick is one step: the cursor and a
menu highlight move a single cell or row per gesture, and the stick has to return to centre before
it asks again.
The docked on-screen legend keeps the compact keyboard labels; the actions themselves accept
mouse, keyboard, or controller throughout.

- Arrow keys / mouse hover: move the grid cursor
- Mouse wheel or `+` / `-`: zoom
- `F11` fills the screen; a second press puts the window back. It answers from anywhere — board,
  menu or banner — and the pause menu's **Window** row is the same setting, remembered for this
  machine either way
- `V` flips the battle between the 3D board (the default) and the flat one, from anywhere in a
  match or on the main menu; `C` and `B` turn the 3D board a quarter each way, and the arrow keys
  turn with it, so up always walks away from the camera. The **V · 3D** chip over End Turn
  and on the main menu is the same switch, remembered for this machine; `--view=2d` / `--view=3d`
  asks for a board on one launch without writing it down
- `F9`, or the pause menu's **Photo Mode**, stops the match and hands you the lens (desktop, 3D
  board): drag to turn, right-drag or the arrows to move, wheel to zoom, `F` for the focus, `M` for
  the weather, `Space` to save a PNG to `Pictures/Grid Commanders`, `Esc` to go back
- Confirm (`Enter` / `Space` / `Z`) or left-click on one of *your* units: select it and highlight
  its movement range; move the cursor within range to preview the path — a red arrow laid squarely
  along the cells the unit would walk, its head on the one it would stop on — then confirm a
  destination to move there. Remaining fuel caps that range, so a dry unit is stranded where it
  stands
- Cancel (`Esc` / `X` / `Backspace`): deselect, or undo an uncommitted move — and, with nothing
  selected, open the map menu, which is the control the top bar's resting key legend names
- Confirm or left-click on a unit you *cannot* command — an enemy, or one of yours that has
  already acted — previews where it could move, in the same blue overlay. Clicking another
  visible unit moves the preview there (a ready unit of your own still just selects), and cancel
  or a click on an empty tile dismisses it. It is a look, not an order, and fog applies: a unit
  you cannot see cannot be inspected. Whose unit it is decides what the blue can promise. Your own
  — the one you are about to move, and equally one of yours that has already spent its day — shows
  its whole reach. A unit belonging to another side shows your best reading of its reach rather
  than the truth of it: it is drawn from what *you* have scouted, so it stops at the edge of ground
  you have never seen and treats a unit you have not found as though it were not there. Expect an
  enemy to sometimes go further than the blue showed — that is the fog doing its job, not the
  overlay lying to you
- A confirm the board refuses says why, in a chip beside the cursor that fades on its own and never
  blocks play: *Already acted.* on one of yours that has spent its day, *Ready next day.* on one you
  built this turn, *Occupied.* on a destination in range held by a friendly unit the mover can
  neither load into nor join, *Out of reach.* on a cell the mover cannot get to, *No target there.*
  on a square holding nothing to shoot, *Cannot unload there.* on ground the cargo cannot step onto,
  and *CPU turn.* while the computer is playing. The Fire key answers the same way rather than dying
  quietly — *Power charging: 3800/12000.*, in the meter's own numbers, and its five siblings, all of
  them `scenes/battle/battle_power.gd`'s
- Cancel *while the computer is playing* pauses it, and the top bar says so before you press it
  (`CPU PLAYING   ESC · PAUSE`). The turn stops at its next command rather than mid-animation, so
  the press is answered by a *Pausing…* chip and the board settles a beat later under the same map
  menu you get on your own turn — minus the two rows that would act for the side in hand, End Turn
  and the Command Power. Closing that menu leaves the match held (`PAUSED   ENTER · RESUME   ESC ·
  MENU`), with the cursor free to walk the board and read tiles; confirm hands the turn back and
  the computer picks up where it stopped. In a match where every seat is a computer's this is the
  only way to a menu at all — and so the only way out short of quitting the application
- `R` toggles a red overlay of the cells the unit under the cursor could bring under fire this
  turn: a direct unit firing from anywhere it could stop, an indirect only from where it stands,
  since it cannot move and shoot. It answers from rest, on whatever unit you are hovering — an
  enemy's, or one of yours that has already spent its day — so reading what something threatens
  costs one key rather than a click and then `R`, and its blue movement reach comes up with it,
  exactly as clicking the unit would give you. It follows the cursor: walk onto a second unit and
  press `R` again and you get *that* unit's ring, while a second press with the cursor still on
  the same unit puts the ring down. A unit you have picked up is the exception — there `R` is that
  unit's ring and a plain toggle, since the cursor is planning its move. The top bar's `R · RANGE`
  chip says which it is, dim while no ring is up and red while one is. It can no more see through
  fog than a click can, and the same split as the blue applies: on one of your own units the ring
  is every such cell, whatever the fog; on another side's it is the same reading as the blue
  beneath it, drawn from what you have scouted. It shows what the weapon *reaches* — a unit with
  no shot left still shows its ring, one resupply from meaning it — and it paints over the blue
- `T` raises and lowers the **threat lens**: red stripes over every cell a side hostile to you
  could bring under fire, all of them at once. It is `R`'s sibling and its opposite in scope —
  `R` asks what *this* unit reaches, the lens asks where it is unsafe to stand. It issues nothing
  and belongs to no unit, so unlike the fire ring it survives selection, movement and the turn:
  nothing puts it down but pressing `T` again. The top bar's `T · THREAT` chip says which it is,
  dim while the lens is down and red while it is up. It is the red half of the same bargain the
  blue makes: only enemies you have actually spotted are in it, and their reach is drawn on ground
  you have scouted, so under fog an unshaded cell is not a promise of safety — only that nothing
  you have found covers it. A unit you have never scouted, one sitting in woods, or one a
  commander's doctrine is hiding all shoot into cells the lens leaves clear. Turn fog off and
  those go with it — every one but a submerged submarine, which is under the water rather than
  merely out of sight and so stays unshaded on a clear day too, until one of your units is
  standing beside it
- `N` walks the cursor to the next unit of the army in hand that has not acted yet — yours on your
  turn, and an ally's units are their own to walk — in reading order and
  wrapping round, so the last ready unit on a board the size of `bulwark` is a press away rather
  than a pan. It moves the cursor and nothing else — selecting is still your confirm — and it is
  live only at rest: never with a unit in hand, where the cursor is planning a move, and never
  during a computer turn or a replay. A board with nothing left to act says *No unit ready.* in the
  same chip a refused confirm uses. The End Turn guard's **Review units** walks the same list in the
  same order, so the two can never disagree about who is still owed a turn
- After a move, the action menu opens: **Fire** (offered only when an enemy the unit has a ready
  weapon for is in range from the destination), **Capture** (offered when a capture-capable
  unit ends on a property you don't own), **Drop** and **Supply** (see transports below),
  **Wait** (commit the move), or **Cancel** (revert it)
- Choosing Fire enters targeting: attackable enemies get a red overlay and a panel previews the
  attack and counter damage; confirm on a target to resolve combat, or cancel back to the menu.
  The preview speaks HP out of 10 like every other HP display — "Deal 5–6 HP / Take 2–3 HP",
  with "Target 10 » 4–5 HP · damage 55% before luck" underneath, where the dimmed percentage is
  the luck-free damage kept as secondary detail so a chip attack worth less than a displayed HP
  still shows what it took off. Every bound is the luck range the attack will roll inside — the
  attacker's answers for the opening roll too, since a lucky shot weakens or removes the counter —
  so a span of one is the roll and a single number is a certainty; the numbers come off
  `CombatSnapshot.Forecast`, which the panel formats and never recomputes
- Confirming onto a reachable cell held by one of *your* units offers **Load** (board a transport
  with room) or **Join** (merge into a damaged unit of the same type, adding up HP, fuel, and
  ammo). Cancel snaps the mover back, as with any uncommitted move
- A loaded transport offers **Drop** — one row per passenger with somewhere legal to step off, so
  a Lander carrying two shows a row naming each. Choosing one enters a cell picker: that
  passenger's legal unload cells get the blue overlay, and confirming on one puts it out there,
  exhausted for the turn. What a
  transport carries is its own: an APC or a T-Copter takes infantry, a Lander takes two of anything
  that drives — and unloads only onto a shoal or a port, since a landing craft cannot tip a tank
  over the side mid-channel. **Supply** refills every friendly unit within the APC's supply reach —
  normally the adjacent tiles, further under a commander who says so
- Moving spends fuel equal to the terrain cost of each step, discounted by any doctrine that makes
  that step cheaper, so you are never billed more than the range overlay showed; firing the main
  gun spends one ammo, and so does a counter-attack fired with it, so a dry unit with nothing else
  to shoot can neither fire nor counter. A Tank, a Md Tank and a Mech carry a machine gun with
  unlimited ammunition alongside that main gun, and the rules pick between the two for you: the
  machine gun is always what they answer infantry, Mechs and copters with, and it takes over
  against everything else they can hit — every land and air target; ships stay the main gun's
  alone — once the main gun runs dry, so those three are never silenced. Which one it was is on
  screen: the battle cut-in gives every weapon its own muzzle, round and recoil, and names it on a
  chip beside the unit — the same tank strafes a foot squad and slams its cannon into another one.
  At the start of your turn every unit standing on a property that services it, or in reach of one
  of your APCs, is refilled — and a transport tops up every unit riding aboard it. Which property
  services what is the point: a city refits vehicles, an airport
  aircraft, a port hulls, and none of them does another's job
- A submarine adds one row of its own: **Dive** takes it under, **Surface** brings
  it back. Submerged, only a Cruiser or another Sub can engage it, and it is
  invisible to the other side unless one of their units is standing right next to
  it — with or without fog, since being under the water is not a question of how
  far anyone can see. It does not shoot back while hiding, and staying under costs
  it five times the fuel, so a dive is a decision rather than a default
- Aircraft and ships burn fuel simply by existing — a few points every turn, before anything
  refills them — and are **destroyed** when the tank runs dry. A warning badge appears on any unit
  inside its last turn's worth of fuel. Ground units have no upkeep: an empty tank strands them and
  nothing worse. That is what makes airfields and ports worth taking rather than decoration
- Confirm on one of your empty production properties — a base, an airport or a port: the build menu
  lists what *that* facility makes, cheapest first, each row drawing the unit's artwork in your
  team's colours beside its name and the price *your* side pays for it — a commander whose doctrine
  moves prices moves this menu with it; rows you can't afford are greyed out. A bought unit
  spawns exhausted and acts next turn
- Confirm on an empty tile, or cancel with nothing selected: the map menu opens with **End Turn**,
  which hands play to the other team (the day counter advances when the rotation wraps back to the
  first side), and **Save**, which writes the whole match — map, day, funds, ownership, every unit,
  both commanders, and the RNG stream — over the single save slot. The banner names what it stored,
  `Saved Day 4 · Scrimmage`, in the same words the menu's Continue line reads back, and says instead
  that the save failed when the disk refused it — a write that cannot land leaves the save you
  already had exactly as it was, so a full disk costs you the save you just asked for and never the
  one you could still resume. Resume it later with **Continue** on the main menu. When your Command
  Power is charged the menu lists it first, so it is reachable from the keyboard as well as from the
  HUD button
- The same menu's **Auto** row hands *your own* seat to the computer for as long as you like: it
  opens a submenu of **Off** and the four difficulty tiers, a banner confirms the change, and the
  computer picks the turn up from where you left it. Taking it back is the same row's Off, reachable
  while its Auto turn is paused. The row is offered only for a seat you may hand over — never a
  genuine opponent's turn, and never over a replay, which seats no computer to hand anything to —
  and which seats are on Auto, at which tier, survives **Save & Main Menu** and **Continue**
- **End Turn** asks first when any of your units still standing on the board can act — a passenger
  riding a transport is not one of them: a panel names how many are ready and lists each with its
  tile — *Tank at (4,1)*, in the board's own zero-based cells — and offers **Review units**, the
  already-highlighted answer, which closes it on the same turn with the cursor on the first of
  them, or **End anyway**, which hands play over as before. Left/right pick, up/down
  scroll a list too long to fit, Enter takes the highlighted action and Esc reviews; clicking a
  button works the same, as do the controller's D-pad or left stick and confirm/cancel face
  buttons. A turn with nothing left to act skips the panel entirely, and the computer's turns
  never see it
- The same menu is how you leave a match without closing the game. **Save & Main Menu** writes the
  slot exactly as **Save** does and only then goes back — a failed write keeps you on the board and
  says so — while **Main Menu Without Saving** asks a second time first, on a two-row confirmation
  whose safe answer is the one already highlighted. Neither adds a slot: the save model stays the
  single one Continue reads. A campaign mission is the one exception — both save rows write it
  into its campaign's profile instead of the skirmish slot (see Campaigns below)
- The HUD is two opaque bars docked above and below the board, never panels floating on it: the
  board sits in the band they leave over, and only transient things — damage numbers, the capture
  counter and the badge on the tile being taken, the movement arrow, the attack forecast, the
  action menu, the first-match mission strip — are ever drawn
  over terrain. The **top bar** carries the day, the side in hand as a faction colour chip and
  name, that commander's doctrine, the funds, a `T · THREAT` chip, an `R · RANGE` chip and, only
  while a campaign mission is being fought, an `O · MISSION` chip — each dim while its lens is
  down, red while it is up — then an `N · NEXT` chip, which has no lit state because a jump is not
  a way of looking at the board — and a one-line **key legend** that swaps with
  the interaction — `ENTER · SELECT   ESC · MENU   +/- · ZOOM` at rest,
  `ENTER · FIRE   ESC · BACK` while targeting, and so on. The **bottom bar** carries, left to
  right: the commander's
  portrait, name, power name, and — for a side playing a power — the charge meter with its
  `charge / cost` readout, which reads `READY · F` when it is full and `ACTIVE` while it runs,
  plus a **FIRE** button (see Commanders below); then the unit on the hovered tile, if any — its
  sprite, name, HP as ten pips, fuel and ammo out of their maximums — `MAIN 6/9 · MG ∞` for one
  that also carries a machine gun, and no ammo readout at all for one that needs none — and an
  order line opening with `ENEMY` — or `ALLY`, once a match seats armies standing together — for a
  unit that is not yours and nothing at all for one that is, then naming its movement class, its
  range when it is an indirect, `DIVED`, `LOW FUEL`, `CARRYING …` when it is a loaded transport,
  and `WAITED` or `READY`, with
  the sprite greyed once it has acted this turn; then, pinned right, the tile's artwork, name,
  defense stars, owner, and `CAP N` while a capture is in progress — a count the tile itself also
  wears, as a green flag and the points still owed, so contested properties read at a glance
  instead of one cursor walk at a time. Under fog only the tiles you can currently see carry it: a
  capture you have not scouted stays as unannounced as the flip that will follow it. With nothing
  under the cursor the unit and tile thirds go blank and the bar keeps its height — the board
  never shifts
- An army that loses its home HQ — the one it started the match on — or its last unit is out of
  the match, announced by a banner — *Iron
  Dominion eliminated* — over the board that felled it, before play hands over. In a duel that is
  the win, so the banner runs straight into the victory screen
- Taking the enemy HQ or destroying every enemy unit ends the match on a victory screen naming
  the winner and the day, with **Rematch** (same map, fog, commanders, and sides), **Watch Replay**
  and **Main Menu**. Watch Replay plays back the match that just ended, and is offered only when
  there is a recording to name: a playback, a capture run and a match nobody moved in wrote none,
  and a finished campaign mission is watched from the Replays page instead.
  It opens with no action highlighted and ignores presses and clicks for half a second, so a
  key still held from the last battle cannot restart the match; the first press after that only
  highlights an action, and a second one takes it. Armies that won together are named together —
  *Meridian Coalition & Aurora Compact win!* — and from two eliminations up the day line lists who
  fell, in the order they fell

## Commanders

Each side may field a general whose *doctrine* bends the rules for their whole army — attack and
defence, movement, vision, supply, capture, what a unit costs to build and what a kill is worth in
funds — and who charges toward one **Command Power** that bends them further for a turn.

Twenty-two ship, spread across five factions (six to the Iron Dominion, five to the Meridian
Coalition, four each to the Aurora Compact and the Verdant League, three to the Gilded Concord).
`data/commanders/` is the roster: one `.tres` per general, carrying their doctrine line, power
name and description, and every balance number. Read it — or the selection page's card, which
binds the same fields — rather than a list here, so the numbers have one home.

**Colours and names.** A side wears its commander's faction: pick Verdant League and your army is
green and called *Verdant League* everywhere — the board, the day banner, the HUD bars, the
victory screen. When both sides pick the same faction, the first keeps the faction colour and the
second borrows a distinct one (Aurora blue, else Meridian red) while both keep the faction name;
the side number and commander tell them apart. A side with **No Commander** is *First*/*Second
Army* in the classic red and blue, so a commander-less match looks exactly as it always did.
("Red"/"Blue" survive only as developer slot names — the Balance Lab's `--red`/`--blue` flags and
its reports — never on a screen a player sees.)

Picking **No Commander** on either side gives that side no doctrine, no meter and no power: a
match with neither plays exactly as the game did before commanders existed.

**Charging.** Both sides bank charge from HP destroyed, valued at the victim's cost prorated by
the damage — halving a 7 000 Tank is worth 3 500 points. The side that *loses* the HP banks all
of it; the side that dealt it banks half, so winning the field does not run away with the meter
as well. The meter is capped at what that general's power costs, so it never holds a second
power's worth. And a side whose power is *running* banks nothing, dealt or lost, until it comes
down — every power is re-earned from empty, not refilled by the fighting it enables. Charge comes
from fighting and from nothing else: a unit taken off the board outside a fight — one standing in
Hammerfall's square, or an aircraft that starves its own tank — pays neither meter.

**Firing.** When the meter fills, a **FIRE** button appears beside it in the HUD bar — for the
mouse, and only the mouse: it deliberately never takes keyboard focus, so a press is never swallowed
by a button the battle would have refused anyway. The keyboard has the `F` shortcut and the
controller has its top face button; both can also use the map menu (confirm on an empty tile, or
cancel with nothing selected), which lists the power as its first entry. Every route goes through
the same command.
Firing spends the whole cost and raises the power immediately. Most powers last until you end that
turn; a few — Hold the Line, Vanish, Signal Jam — exist to bother the opponent and so survive their
turn, ending as yours begins.

A power that names a cell — Hammerfall is the one — asks *where* before it spends anything. Every
route into it enters an **aim** instead: whatever move was in hand is put back, the square the
strike would clear is painted under the cursor as you walk it, and the legend reads
`ENTER · STRIKE   ESC · BACK`. Cancel costs nothing, and confirming is what spends the meter —
whether or not anything was standing in the square. Any cell of the board is a legal aim, fog or no
fog, and the square is drawn over the ground rather than over units: what fog costs you is knowing
what was standing there.

The AI charges and fires powers too, on its own commander's judgement of the right moment. Its
meter is shown while it plays, reading `READY · AI` where yours offers the shortcut: no Fire button
appears and the key is refused out loud (*The computer has this seat.*) — it is not yours to press.

**Quotes.** A power's activation card opens with the general speaking — a short in-character
line above the power's name, beside their portrait. The lines are data like everything else
about a general: `power_quotes` on their `.tres`, rotated in order across the match (never
randomly, so a replay speaks the same words), at least three lines to a general with a power so the
rotation is a rotation rather than a refrain, each capped at 60 characters so it stays a spoken
beat — `tests/unit/test_commander_quotes.gd` enforces all three. The selection card shows the first
line as the general's signature. The AI's generals speak through the same banner.

## Fog of war

Off by default; turn it on in the menu or with `--fog`. Fogged cells are darkened and the units
in them are hidden — you can neither target nor inspect an enemy you cannot see. You see through
your own units (each unit type has its own vision range) and out to two tiles around every
property you own. Concealing terrain — woods, and reefs at sea — only gives itself up from an
adjacent tile, and units riding a transport see nothing. A commander can bend all of that:
lengthen their own units' sight, see into cover at range, jam the enemy's sight shorter, or hide
their units outright on a tile you can otherwise see. Vision is recomputed after each committed
action and turn change, not as the cursor moves.

A hidden enemy can also **ambush** a move: paths are planned with the mover's own vision, so a
committed move that runs onto or through an enemy you could not see stops your unit at the last
free cell short of it under an "Ambush!" banner — fuel is spent only for the steps actually
walked, and whatever the move was bound to (an attack, a capture, a drop) is called off.

A submerged submarine is the one thing hidden with fog switched off entirely —
see Dive above (it springs the same ambush). Everything else here needs fog to be on.

The view is always *your* team's, including while the AI plays — a computer move made entirely
inside your fog is applied silently, with no cursor, camera pan or footsteps to give it away. The
AI itself sees the whole board — an openly cheating opponent, not a guessing one — with two
deliberate exceptions: a unit a doctrine has hidden is hidden from it too, so an invisibility
power is not inert against it; and it plans and walks its moves with only its own vision, so a
unit it cannot see can ambush it exactly as one can ambush you.
In a fogged hot-seat match a handoff
screen blanks the board between turns so the incoming player never sees the outgoing one's
vision.

## Game speed

Pick **Normal**, **Quick** or **Instant** in the menu, or from the `Speed:` row on the
in-battle map menu (the one that opens on empty ground), which cycles through the three and takes
effect on the very next animation. It scales how fast moves and battles *play out on screen* and
nothing else: **no outcome, save, replay or seeded roll can change with it**, because no file under
`core/` or `ai/` is ever handed the setting. The full-screen cut-ins follow it too: their beat
sheets are written at Normal's pace and Quick runs the same clock half again as fast, with a press
still cutting one short at any tier.

- **Normal** — 0.18 s a tile; every step of a path is individually readable. The default.
- **Quick** — 0.12 s a tile, and cut-ins a third shorter.
- **Instant** — no tweens and no cut-ins. Units appear at their destinations, casualties vanish,
  sounds still fire, banners tighten to half a second, and the AI runs one command per frame so the
  board still repaints. For grinding out the late game.

It is a **device preference**, not match state: it lives in `user://settings.cfg` (beside the save's
`user://save.json`), never enters the match request or a save file, and both sides of a hot-seat
share it. `--speed=<tier>` overrides it for one launch without writing anything, and outranks even
the tier captures pin themselves to — which is how you photograph a tier you are tuning. Every number
lives in one table at the top of `scenes/common/game_speed.gd`.

Battle captures and the board scenarios in `make smoke` pin **Instant**: a frame must not depend on
which machine took it, and scenarios wait on the scene's state machine rather than a frame count, so
skipping the theatre
cannot change what is photographed. It is also four times faster on the scenario that plays a whole
AI turn, for a byte-identical frame. The one scenario that lifts the pin is `capture_power`, which
has to let a capture cut-in genuinely play to press the HUD's Fire button into the middle of it; it
restores the pin before its frame, so what is photographed is still an Instant board.
`make menu-screenshot` and the `menu_` scenarios, which boot that same screen, pin **Normal**
instead — the menu's
drifting backdrop pins still under a capture (the animator's `capturing`
precedent), so the pin's only effect on the frame is the **Speed** segment's highlight, and that
should read as the tier a fresh install ships with.

## Sound

The pause menu's **Sound** row cycles **Full → Half → Quiet → Off**, banner-confirmed like the
**Speed** row beside it. It is a device preference on the same terms: it lives in
`user://settings.cfg`, never enters a match request or a save, and both sides of a hot-seat share
it. The step is applied to the master bus, so music and effects come down together — the complaint
it answers is "turn it down", not "mix it" — and **Off** mutes the bus outright rather than trusting
a very low decibel to be inaudible. Every step lives in one table at the top of
`autoload/settings.gd`. `--mute` silences one launch without writing anything, the same family as
`--no-battle-anim`.

The desktop 3D board also has weather to hear — wind, rain, thunder, birds, crickets and the sea —
on the same volume.

## Campaigns

**Campaign** on the main menu opens *Five Flags*: one war in six acts, 39 missions on boards of
their own under `maps/campaign/`, of which a single run plays 36. For twenty years the Ninth — a
peacekeeping brigade whose officers come from all five powers — kept the peace in the Seam. Then
somebody burned the Lantern Hall on the night the Accord was to be renewed, and every flag went
home to war. The acts are *The Seam*, *Home Fires*, *The Ninth*, *Iron*, *Gold* and *Five Flags*;
`docs/five_flags.md` is the story's record — the premise, the secret, the cast and how each of them
talks, and the thread every mission closes. You play commanders of **all five factions** — the
Ninth's own Iris Colt most of all, but also an Iron colonel, the Concord's traitor and, once, the
Chancellor who started the war — and you fight every faction too. The casting, seating, sides,
fog and difficulty are each mission's own (`data/campaigns/five_flags/missions/`): eleven missions
seat three or four armies, a four-way free-for-all among them, six put an allied army beside you
and three put two enemy armies on one side. Difficulty is always one of the shipped tiers — no
mission carries tuned AI numbers of its own. No two missions share ground:
`core/campaign/campaign_boards.gd` holds the list of boards allowed to share, `make campaigns` and
`make test` fail on any share that is not on it, and the list is empty.

Picking a war opens its **hub**: the mission list in play order under its block headers, stars
beside every cleared mission and a `cleared · stars` line up top — counted out of the missions this
war can still offer you rather than out of the whole list, so a route that leaves one behind still
finishes. A row you cannot start yet is greyed out and reads `locked`; one the war walked past
without opening reads `not taken`, because a road you declined is not ground you have yet to reach.
Under the title, once there is anything to say, a strip carries the war itself: what your run has put
on the record, in the words of the beats that wrote it, and the condition of the veterans it is
carrying.

Picking a mission swaps the list for its **briefing** — the board in miniature beside the enemy
general it is fought against, the story, spoken by the generals themselves, each line beside its
speaker's bust, under their name in their faction's colour, then the objectives, what
fails it, the par day — and **Deploy** stages it through the same launch path a skirmish uses; the
button reads **Resume** instead when that mission is the one you saved midway. A mission is won by satisfying
every objective at once (or by ordinary tactical victory) and lost by any failure condition — or by
tactical defeat, and **losing outranks winning**: a deadline that expires on the very board that
completed the objective is a failure. The shipped missions are lost three ways where a deadline
used to be the only one in the game: some run out of days, some spend a loss limit, and some lose
somebody the board named and you were told to keep alive. The deadline stays only where a
time-shaped primary makes the clock the mission's own subject — on an ordinary capture the par day
carries the pressure without taking the match away — so *Five Flags* sets one, against two loss
limits and six units you are told to keep alive.
A mission asks for more than the enemy's headquarters: take a cell or so many properties, hold out
to a day, **hold** named ground for a run of whole days, get a number of units — or one named
unit, the car you are escorting — onto an **exit zone**, **destroy** or **keep alive** a unit the
board names, break one named **army**, or finish
having lost no more than so many units. Everything is counted across your **side** — an ally
reaching the zone reaches it for both of you, and an ally's casualty is on your bill — except
"break that army", which is about one army on purpose. Two units merged into one spend a unit, and
a loss limit counts it as such.

A mission can also **script what happens while you fight it**. A beat waits for conditions of its
own — a day reached, a day not yet reached, ground held by a side, a named unit destroyed or
arrived somewhere, a side worn down to (or built up to) so many units, an objective already
satisfied, or how an earlier mission of the war went — and every one of them has to hold at once,
so "took the depot, and took it by day four" is one beat. When it comes due it says its piece and changes the board: reinforcements land,
a garrison changes sides, a named column is withdrawn, a property changes hands, a purse or a
Command Power meter is topped up, an objective held back until now comes into play, or the mission
ends there and then. The words are spoken over the board by the generals themselves, exactly as a
briefing's lines are, and any press moves them on.

A beat is applied as **an ordinary command at a command boundary** — the same broker your own
clicks go through — so it lands in the log, in a mid-mission save and in the recording like
anything else, and a replay speaks the same words in the same place. Beats fire *before* the
mission is judged, so a relief column arriving on the day the deadline expires is on the board the
deadline is judged against; losing still outranks winning, so that mission is still lost. A beat
marked once fires once, and a mission picked back up from a save does not play it again. **Every
one of the 39 missions carries at least one**, 141 beats in all.

**A war remembers.** A beat can write a fact to its campaign's ledger — Greenwater held, the
courier lost, three marshals still standing — and a later mission reads it: a briefing line only
said on that kind of run, or a beat that fires only then, which is how a board opens two defenders
short because of what happened in mission five. Facts are numbers rather than yes-or-no, so a
ledger can count, and a condition on one can ask for a floor, a ceiling or both — "was quick or
careful" as readily as "went wrong". Which missions you have cleared and the stars they earned are
asked after in the same words, straight off your record. What a mission writes is taken **when it
is won**: it reads the war as it stood when it began, a lost or abandoned attempt banks nothing,
and replaying a mission you have already cleared does not rewrite what later missions were briefed
off — it can still improve your stars and your best day. When a win does move the war, the debrief
says so on a `RECORDED` line in the beat's own words, and the hub's strip keeps saying it for the
rest of the war. **Fourteen facts carry the war across its acts** — whether you caught Ferrow's
paymaster, whether you spared Nia's rangers and Draeg's command tank, whether Ferrow was bought,
whether Rhea turned, how many convoys and refugees got through — and at Hammer Hill every ally
you earned arrives with a line of their own.

**A war has a route through it.** A mission can state how the war has to read for it to open at all,
and the campaign walks its list forward to the first mission that does — so a fact you wrote four
missions ago can hand you a mission another player never sees, or take one away. A mission the route
went past is gone for that run rather than owed: it is not counted against you, and a war with
nothing left to offer reads as finished even though a mission of it was never played. What has
already opened stays open, so nothing you do later can shut a mission you are standing on. **Five
missions are authored this way**: *The Mint at Aurum Ford* opens only for a commander who caught
Ferrow's paymaster, and two slots of the war fork — spare Nia's rangers and she guides your column
down the Thornwood, shoot one and she hunts it; reach the lower town before Rhea's guns are ordered
onto it and she fights beside you at the Hammer, or take the Hammer alone.

**An army carries.** A war can hand one mission's survivors to the next. The second board marks some
of its own starting units as slots those veterans stand in, at the HP and the name they came off the
last board with, refit to whatever minimum that mission's author set. A slot the war has no unit of that type for keeps the fresh one
the board authored, so every board still fields exactly the army it was balanced for — a wounded
tank is a decision you have to make about it, never a tank you are missing. Nothing else crosses:
what was riding inside a transport is banked as itself and arrives on its own feet. A lost mission
banks nothing, so a **Retry** deploys the army the attempt began with, and replaying a mission you
have already cleared does not re-deal what the ones after it opened on. Two chains are authored —
the infiltration team that crosses Orlov's hunting grounds and walks into Kharn prison, and the
Ninth's veteran column, which marches through the whole last act to Hammer Hill — and every other
board opens at full strength as it always did.

While you are fighting it, the mission's terms stay on the board: a card in the top-left corner
names the mission and where it is fought, lists what wins, what loses and the bonuses — the par
day counted among them — ticks each condition as it is satisfied and counts the
ones that count down — `DAY 4/8`, `2/3 DAYS`, `1/2 LOST`. It lists exactly the conditions you are
being judged on, so an objective a mission is holding back stays off the card until a beat brings it
into play, and then appears there. `O` lowers the card and raises it again, so the ground under it
is never covered for longer than you want it to be, and the `O · MISSION` chip is on the top bar
only while a mission is being fought. Lowering it lasts as long as the board you are on: every
mission opens with the card up, its terms being the first thing a new board has to say. The card is
up only inside a campaign mission; a skirmish looks exactly as it always did.

The victory screen reads
**Mission complete** or **Mission failed** with the reason, counts stars — one for finishing, one
for beating the par day, one per bonus objective — and its action button reads **Retry**, which
re-arms the mission itself rather than rematching its finished board. Leaving the battle plays
the **debrief** before the hub — what the generals say about what just happened on a win, the
narrator's one line on a loss — with the stars earned and the mission the win opened. Winning the
last mission of a block plays an **interlude** between the debrief and the hub: a page of the war
between the acts, spoken by the generals exactly as a briefing is, and reading differently depending
on how the block went. Replaying a mission keeps the best stars and best day it ever earned.

Progress is one file per campaign under `user://campaigns/`, written through a temp and a backup
like the skirmish save, so each campaign advances independently and finishing one cannot corrupt
another's record. Inside a mission, both save rows on the map menu write the match *into its
campaign's profile* rather than the skirmish slot — **Continue** on the main menu still means the
one skirmish save, and the hub is where a saved mission picks its board back up. What the mission
has counted rides with the board: resuming one carries on with the days it had held and the units
it had lost, and a **Retry** starts both clean.

Launching the menu with `--unlock-missions` is the developer route through all of it: every authored
mission of the war you open reads as unlocked, so one behind a route gate can be played without a
profile that earned it. Nothing a flagged run does is written — the profiles under
`user://campaigns/` are exactly what they were when it opened, wins included — so it is an
inspection rather than a shortcut, and the route itself is untouched. The two save rows go the same
way: a mission saved mid-run is refused out loud and the match stays up, there being nowhere for it
to go that would not be a write.

`make campaigns` is the authoring gate. It walks every mission of every campaign and refuses, at the
door, anything that would only show up as a mission quietly not doing what it promised — a board
that does not build, a beat that never fires, a briefing line nobody could ever hear, a mission the
board it opens on has already won. `docs/campaign_authoring.md` is the author's side of it: what the
gate refuses in full, what a mission may say and what it may not, what each war records, and the two
traps it deliberately leaves to a hand test.

That gate says a mission is playable, never that it is winnable. `make campaign-difficulty` is the
other question: every shipped mission played to a verdict with both armies driven by the planner at
its own tier, plus the odds and the income the player's side opens on. A measurement rather than a
gate — `docs/campaign_difficulty.md` is the committed record, the caveats to read before acting on a
row, and the escorts and ledger routes the planner cannot measure.

## Replays

**Every match records itself** as it is played, to a rotating slot under `user://replays/` — ten of
them, oldest pruned. There is nothing to arm and nothing to remember: the match worth re-watching is
the one you did not know was interesting until it ended. The slot is claimed by the first command
rather than by the boot, so a match opened and left takes nobody else's place in the ten.

**Replays** on the main menu is the way in: it lists what has been recorded, newest first, each row
naming the board, the commanders that played it and when — pick one and it plays, **Back** lands on
the setup exactly as it was left. From a terminal, name the file instead:

```sh
make replay REPLAY=~/Library/Application\ Support/Godot/app_userdata/Grid\ Commanders/replays/<file>.jsonl
```

A recording plays back **in the battle scene**, through the same executor a player's click goes
through — the same animations, cut-ins, banners, ambush cues and elimination cards. `Esc` pauses it
at the next command boundary and opens the map menu, exactly as it does during a computer turn —
without the two save rows, because a recording is a match already played and writing it to the one
save slot would come back as a hot-seat game nobody was sitting at — and without the Auto row, since
a playback seats no computer for it to hand a turn to. While it is paused, `S` takes
one more command and stops again, and Enter lets it run. An `Esc` that skips a banner or a cut-in
asks for that pause too. When it ends, the victory screen's first action reads **Watch Again** and
plays the recording again rather than starting a match on its board; a recording that stops before
anybody won ends on **End of recording**, with no verdict.
The board is drawn **omniscient** whatever fog the match was played under: the match is over, so
there is nobody left to hide it from, and a fogged AI-versus-AI match watched through one army's
eyes is mostly a black rectangle.

A replay is **an opening board and the commands that were applied to it** — never a video and never
a series of states. The opening line is a save envelope verbatim (so it carries the roster, the
grouping, each commander's charge and the RNG state, and a match resumed from a save records
correctly from wherever it was picked up); every line after it is one applied command, appended as
it happens, so a crash costs the last line rather than the file. A finished match ends on one more
line, the verdict its end card read, which is how the Replays page tells a whole match from the
slice a save-and-quit left (each row names the days it holds and how it ended). A twenty-day match
is about 100 KB.
A recording of a **campaign mission** names its war and its mission up top, because a scripted beat
is recorded as the beat's own name and the mission is what that name means; one whose mission this
build no longer ships is refused by name before it starts rather than stopping at the moment the
story was about to happen. A recording of a skirmish names neither and is the file it always was.

Each line also carries a **digest of the board that command left behind**, and playback stops at the
first mismatch and names the command. That is the one thing a command log cannot do for itself:
survive the *game* moving underneath it. Retune a `.tres`, fix a rule, add a doctrine hook, and
yesterday's recording describes a match this build would not play — without the digest it would
quietly play a different one and look fine. Replays are disposable: nothing resumes from one, so a
stale one is deleted rather than migrated.

### Reading one

A recording can also be read instead of watched:

```sh
make replay-report REPLAY=<file>        # add ARGS="--team=2" for one side
```

It re-issues every command offline and reports what the sides left on the table, ranked, into
`reports/replay/<name>/findings.md` and `.json`. Eleven detectors: `walk_into_fire` (a move out of
safety into ground the enemy can kill it on), `worse_shot` (a better target was in range from the
same cell), `hoarding` (funds left on an idle factory), `spent_power` (a Command Power fired on a
turn that then hit nothing, took no ground, repaired nothing and reached nowhere new),
`abandoned_capture` (a property left half-taken by the unit that started it, throwing the points
back), `missed_capture`, `idle_unit`, `banked_power`, `stranded_transport`, `oscillation` and
`undefended_hq`.

Every counterfactual comes from the **rules** — `AttackRange`, `MovementResolver`,
`CombatResolver.forecast_at`, the same authorities the planner scores through — and never from the
planner itself. Nothing under `ai/` has a why-hook, and no finding claims to know what the computer
was thinking: it says what happened, what was available instead, and roughly what the difference was
worth. That is what makes a finding a fact about the *game* rather than about one revision of the
AI, and it is why the report survives the planner being rewritten.

It is **evidence, not a gate**, and deliberately out of `make verify`: several detectors fire on a
doctrine playing exactly as intended — Sable Wren sitting in woods is an `idle_unit`, a
commander whose power wants a particular board is a `banked_power`, and a `spent_power` is a report
on what the board did after the meter went, never a claim that firing was the wrong call.

Point `REPLAY=` at a **directory** instead and the same command surveys it: every `.jsonl` in it is
read, and the reports are folded into per-kind rates — count, share, findings per 100 commands, per
match, and the unit types each kind is usually about — plus one row per recording and a loud count of
anything that stopped early. It writes `survey.md` and `survey.json`. One report is an anecdote; a
survey is a number, and `docs/replay_survey.md` is the committed one.

The Balance Lab writes them too. `make balance-sim SIM="… --replays"` puts one file per match in a
`replays_s<seeds>/` directory beside its report — `replays_seed<N>/` for a `--seed=` run — named by
the same match id the CSV rows carry, so a suspicious row becomes a match you can watch. The seed
range is in the name so a narrowed re-run cannot survey the wider run's leftovers. That is a
different instrument from `make balance-watch`, which re-plans a row from its seed and is *supposed*
to diverge when the AI changes; a replay cannot diverge, because the decisions are in the file.

## Difficulty

Pick **Easy**, **Normal**, **Difficult** or **Brutal** **per seat** — a seat's selector on the
Players step walks the tiers — or pass
`--difficulty=easy|normal|hard|brutal`.
It steers exactly one thing: which `AIProfile` the computer plans with. **No tier is handed an
advantage** — income, dice, the damage formula, and what the AI is allowed to see (the standing
board-wide sight described under Fog of war) are identical at Easy and at Difficult, so a harder
opponent is only ever a better-judging one. Each computer seat plans at its own tier, so a four-army
board can be one Easy opponent and two Difficult ones; a chip is dead on a row the computer is not
playing, and a save records the tiers it was played at. `--difficulty=hard` still means every CPU
seat, and `--difficulty=2:hard,4:easy` names seats — the two may be written together
(`--difficulty=easy,2:brutal`: everyone Easy, seat 2 Brutal).

- **Easy** — timid by design. It over-weights danger, retreats early, refuses good trades, passes
  up marginal plays, under-staffs property races, finishes poorly, and never fields an md tank.
  It also lets its army spread out and has no instinct to defend ground you are taking from it,
  so marching on its headquarters is a plan that works.
- **Normal** — the shipped AI. It notices an enemy capturing its property and answers, and it
  advances as a column rather than one unit at a time. A test pins its profile to the planner's
  own defaults, so an install whose profile file is missing plays exactly the same game.
- **Difficult** — the same economy and the same dice, with more on its mind. It builds a **threat
  map** each turn (what could shoot each cell next turn, forecast through the same combat resolver
  you see in the damage preview) and weighs it two ways: a shot is discounted by what the firing
  cell invites in return, scaled against the unit's own cost, and a unit that is only advancing
  will give up tiles of progress rather than end its move in a kill zone. It also **counter-builds**
  against your actual roster instead of a fixed shopping list, defends its ground harder than
  Normal, and keeps a tighter column.
- **Brutal** — nobody wrote this one. It is the vector the self-play arena found over 93,744
  headless matches, shipped exactly as measured: sixteen weights off Normal, taking 93.8% of its
  matches against the other three tiers on boards and seeds the search never saw. It values a kill
  *less* and notices incoming fire *more* than Difficult does, and it banks nothing — it spends
  every day's income on whatever counters what you field, which is why it drowns you in units
  rather than out-fencing you. Two caveats it earns honestly: the search played it commander-free
  on land duels only, and it optimises winning a headless match rather than being a good afternoon.
  `docs/ai_arena_results.md` is the measurement.

Every tier now runs a **supply economy**: it buys an APC and drives it up to top its units back up,
which is how its artillery and its aircraft stop running dry with no recourse. How patiently is the
tier's own weight — highest on Difficult, well below Normal's on Easy, which lets a rack go nearly
bare first. Rockets are on every tier's build list too. Transports are still only ever suppliers:
the computer cannot plan a ferry, so it never buys one to carry anything.

Each tier is a `.tres` under `data/difficulty/` pointing at a profile in `data/ai/`, so retuning
one is a data edit. What separates the tiers is judgement and never a handicap — but how far apart
they actually measure is its own question, and today the answer is "not far enough": the AI-vs-AI
ladder `make difficulty-check` plays comes out narrower than the 70% margin this project holds
itself to, because the capabilities that made Normal competent closed the gap the ladder measures.
`docs/difficulty_check.md` carries the standing numbers, why that shortfall was accepted rather
than tuned away by making Normal worse, and the superseded probes the weights were first set from
— including one capability that measured *negative* and ships switched off. That ladder steps
Easy → Normal → Difficult and stops there: Brutal is deliberately outside it, because its evidence
is the arena's held-out pool rather than the ladder's two maps, and adding a rung to a gate that is
already failing would muddy both readings.

## Architecture

- `core/` — pure simulation code. **Nothing here may reference a Node or a scene.**
  All rules are unit-testable and the AI simulates through the same code.
- `ai/` — the computer opponent. `AIController` is the public façade; one
  `AIPlanningContext` supplies scan-stable facts to the coarse unit-action and production
  planners. It remains pure simulation and returns the exact same `Command` objects player input
  produces for the battle scene to apply and animate.
- `data/` — game data as `Resource` files (terrain, units, the damage chart, the match-wide
  balance levers in `data/rules.tres` — capture speed, income, repair, the charge split, the
  pricing floor and step, the neutral luck bounds — the commander
  roster in `data/commanders/`, the AI profiles in `data/ai/` — every weight the opponent scores
  with, so tuning its behaviour is a data edit rather than a code change — and the difficulty
  tiers in `data/difficulty/`, each of which is just a label plus one of those profiles, and the
  campaigns in `data/campaigns/` — one directory per war, `campaign.tres` plus its
  `missions/*.tres` and any `interludes/*.tres`, discovered by `CampaignDB` rather than listed by
  hand).
- `maps/` — plain-text maps: an ASCII terrain grid, a *starting* property-ownership section, and
  an optional starting-units section; campaign boards live under `maps/campaign/<campaign>/`. `MapData` (core) is authoritative for terrain and is never
  mutated by play; runtime ownership, funds, and turn state live in `GameState`. The TileMapLayer is just paint.
- `scenes/` — presentation: main menu, battle scene, cursor, UI panels.
- `autoload/` — singletons: the event bus, the one match request the menu (or a rematch) stages
  for the battle scene, the device preferences this machine keeps between launches (`Settings` —
  the game speed above, whether battles play the full-screen cut-ins, and which first-match hints
  this player has retired), the sound-effect player, the background-music player (`Music` — one
  looping track at a time, stated by the scene that wants it), and the campaign session
  (`CampaignSession` — which war and mission is being played, plus the few things that mission has
  tallied over the
  boards it has been played on — days a square has been held, units lost, the facts its beats have
  written and the war has not taken yet — carried across the
  scene change; navigation intent only, it decides no rule and holds no board).
- `tools/` — the art build scripts: the headless UI-chrome generator (overlay, cursor, icon);
  the board atlases, the sound and music, and the commander portraits all come from
  `generators/` — see Assets below; and the offline balance
  toolchain under `tools/balance/`, whose shared match engine serves the commander-balance matrix
  (`docs/commander_balance.md`), the difficulty ladder gate (`docs/difficulty_check.md`), the
  Balance Lab (`docs/balance_sim.md`) and the AI Arena under `tools/arena/`
  (`docs/ai_arena.md` — seating an arbitrary candidate, what "better" means, and the block search
  laid over both; `docs/ai_arena_results.md` for what the first campaign found) alike; the
  recording reader under `tools/replay/` (Replays
  above); `tools/run_bulwark_measure.gd`, the Bulwark board's own fairness measurement
  (`docs/bulwark_balance.md`) — a four-army board `BalanceMatchEngine` cannot play, so it runs the
  match loop itself; `tools/run_campaign_difficulty.gd`, which plays every shipped mission to a
  verdict and reads how hard it was (`docs/campaign_difficulty.md`); the composite legibility sweep
  under `tools/legibility/`, which stacks every unit, tint, ground, board overlay and animation
  frame out of the eight standing unit sheets and measures how far each figure's contour separates
  from the ground just outside it (`docs/sprite_legibility.md`), and diffs those verdicts against
  the committed digest in `tests/fixtures/legibility_baseline.csv` when asked
  (`make legibility-ratchet`); plus `tools/focus_timeline.sh`,
  the focus-theft instrument the smoke sweep above is measured with.
- `tests/` — GUT tests, targeting the Node-free layers: the simulation (`core/` and `ai/`), the
  offline balance harness under `tools/balance/`, the arena's scorer and pools under
  `tools/arena/`, the recording reader under `tools/replay/`, the legibility metric and its
  baseline diff under `tools/legibility/`, and
  the launch layer that states which match to play (`MatchRequest`, `CmdArgs`) — each written that
  way for exactly this reason.
- `addons/gut/` — vendored [GUT](https://github.com/bitwes/Gut) 9.6.1 (MIT), with one local
  patch: `summary.gd` no longer prints the end-of-run version banner, which claimed on every
  `make test` that this GUT "may not be compatible with Godot 4.7.1" over 2221 passing tests
  (9.6.1's own `versions.json` stops at 4.6.999, and no config or CLI switch turns the banner
  off). It reads no network — the detector only fetches for the editor plugin and for
  `-gcheck_update`. The patch site names the ticket; re-apply or drop it on the next upgrade,
  and record any further local edit here.

## Assets

Every board sprite — the full unit roster, the terrain tiles and the property buildings, all
six faction rows — is generated by `generators/sprites`, a
deterministic Python voxel pipeline living in this repository, where each sprite is a
hand-authored model rendered with one projection, light, palette and outline rule, and the faction ramps are read from this game's own `CommanderVisuals`
themes so the sprites and the UI chrome can never disagree about a faction's colour — a mirror
`make sprites-test` pins rather than a comment. The committed
atlases are its exact output; the generator also exports the same art cell by cell into its own
`out/`, as review copies the game never loads and the repository never ships. The UI chrome — the range overlay, the cursor, the icon — is drawn by the same pipeline
(`spritegen/chrome.py`) and gated the same way. The commander portraits and faction emblems are
generated too, by `generators/portraits` (`make portraits`) — a second Python pipeline in this
repository, painting project-original art to the "Heroic Commander Portraits" design handoff's
spec with no third-party pixels, gated by `make portraits-test` and `make portraits-snapshot`. All sound — the fourteen effects and three
project-original loops, `parade` for the menu, `advance` for the battle and `council` under the story cinematics — is composed
and rendered deterministically by `generators/audio`, a Python pipeline living in this
repository and gated by `make audio-test` (determinism, loop-seam, loudness and distinctness
measurements) and `make audio-snapshot` (the installed sound against a fresh render), and installed
by `make audio` — the effects as committed WAVs, the three loops as Ogg Vorbis. `generators/.gdignore` keeps the engine out of the directory, so nothing there is
imported or exported. Third-party asset licenses must be
tracked in `assets/LICENSES.md`. No Nintendo assets or names may ever be used.

`make tiles` rebuilds the art in two ordered steps: `atlases` regenerates the sheets, the cells and
the UI chrome with `generators/sprites` and installs them here, and `import` reimports the result — Godot caches image imports by size, so skipping the last step
after a rebuild that changes atlas dimensions renders a blank map. `make sprites-test` is that
pipeline's own gate (cell geometry, ramps, phase sheets, the animation manifest, the palette
mirror), and like `make audio-test` it stays out of `make verify` and runs as its own CI job.

The three pipelines need a Python interpreter the engine does not — Pillow for the sprites and the
portraits, numpy and soundfile for the audio — and `make generators-venv` builds all three, at
`~/.cache/grid_commanders/venv-sprites`, `~/.cache/grid_commanders/venv-portraits` and
`~/.cache/grid_commanders/venv-audio`. They sit
**outside** the checkout on purpose: a git worktree shares no ignored files with the main checkout,
so a venv under the tree would be one install per worktree. Point `SPRITEGEN_PY=<python>` /
`PORTRAITGEN_PY=<python>` / `AUDIOGEN_PY=<python>` at another interpreter, or
`SPRITEGEN_VENV=<dir>` / `PORTRAITGEN_VENV=<dir>` / `AUDIOGEN_VENV=<dir>` at
another place to build it. The committed art and audio are the pipelines' exact output, so a clone
that never builds a venv still plays and still passes `make verify`.

### The menu design system

The main menu and the commander-select page are dressed by the **Grid Commander Design System**, an
external design deliverable handed off as a zip — its `handoff/main-menu/` folder holds a spec, a
mockup, five token sheets, three reference components, and a set of terrain sprites. That bundle is
**not vendored in this repo**; its numbers were transcribed into code (below), and its palette was
lifted pixel-for-pixel from this game's own tile and unit atlases, so adopting it was alignment, not
invention. The design of record that adapts it to the shipped game is
`.lavish/menu-revamp-plan.html`. The numbers it defines live
in one place, **`scenes/common/ui_theme.gd` (`UiTheme`)**: the shell palette (the slates, neutrals
and capture green the game had no authority for), the stylebox recipes (cream/dark panels, the hard
offset shadow, the faction/cream/ghost button and its states, the segmented control, the checkbox,
the focus ring), and the font loaders. Colours that already had an authority are re-exported, never
re-declared — faction hues stay `CommanderVisuals`', cream and ink stay
`CommanderVisuals.PAPER / PAPER_INK / HARD_BORDER` — so there is still exactly one value per colour.
It is built in code, not a `.tres` Theme, because that is the one form the repo can review in a diff.

A later handoff added the system's **Tooltip**, adopted the same way: the zip ships it as a React
component and this game has no React tree, so `scenes/ui/tooltip.gd` (`Tooltip`) is that spec
transcribed — an opaque slate slab with an ink border, a hard shadow and a notched tail pointing at
its trigger, with every colour, font and metric read from `UiTheme` and its pixel metrics halved for
the canvas the way the rest of the handoff's numbers are. It replaces Godot's native `tooltip_text`
throughout the menu, which drew a translucent OS-font tip floating at the cursor with no visible
referent. `Tooltip.attach` is the whole entry point, and the
component's doc comment owns the rules worth knowing before reaching for it — a group's tip hangs
off its micro-label rather than off the segments a pointer is only crossing, hover and keyboard
focus come from different controls, and a requested side flips when the 640×360 canvas leaves no
room on it.

A clickable card here — a map cell, a commander mini, a checkbox row — is dress laid *over* a
`Button`, and `Control`'s default is to hit-test, which a parent's `MOUSE_FILTER_IGNORE` does not
change for its children. So a panel or a plain `Control` in the dress eats the press and leaves only
keyboard focus able to select the card. `UiTheme.make_decoration()` is the one fix: call it once the
dress is built and it walks the whole subtree, so the `Button` stays the single input target even
when one more piece lands in the card later. Its doc comment carries the reasoning — including the
one piece of dress it must not silence, a toggle's tip label, which `Tooltip.attach` re-opens to
hover afterwards.

The map picker draws live board miniatures (`scenes/menu/map_thumbnail.gd`) by blitting the terrain
atlas per cell — column from `TerrainType.atlas_col`, row from `SideIdentity.atlas_row`, the same
authorities the battle board paints with — and the same renderer bakes the slow-panning terrain
field behind the menu, so a thumbnail can never drift from the board it launches.

Two fonts are vendored under `assets/fonts/`, both SIL OFL 1.1 from Google Fonts and recorded in
`assets/LICENSES.md`: **Pixelify Sans** (display and UI chrome) and **Silkscreen** (micro-labels,
numerals, badges). The design-system handoff named them "chosen substitutes" because the repo shipped
no UI font; the substitution ends there — they are the game's faces now, rasterised with antialiasing
off so they sit on the same pixel grid as the art.

The battle HUD followed, under a design handoff of its own (`.lavish/hud/`): the floating commander
chip and corner terrain panel were replaced by two docked, opaque, full-width bars
(`scenes/ui/hud_top_bar.gd`, `hud_bottom_bar.gd`, with `hp_pips.gd`), built in code like the menu
for the same reviewability reason. `UiTheme` stays the single authority — the bar scripts hardcode
no colour and no size: both fixed bar heights, the HUD colour tokens, and the shared
`hud_divider` / `hud_spacer` / `hud_label` builders live there. One deliberate departure from that
handoff: it assumes the app letterboxes the map with empty black bands, so docking costs the board
nothing. This build has no such bands — the map sits inside a darkened backdrop ring — so the bars
take 69 canvas pixels that used to show backdrop, and on a map larger than the viewport, board. The
win is that nothing persistent covers the board any more.
