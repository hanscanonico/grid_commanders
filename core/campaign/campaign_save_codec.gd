class_name CampaignSaveCodec
extends RefCounted
## Encodes and decodes campaign progress, plus the battle a player is midway
## through.
##
## Two rules carry this class. **It never serialises a board**: the mission in
## progress is `SaveCodec.encode`'s dictionary, embedded whole under `battle`,
## so units, RNG, commanders, carriers and property state have exactly one
## encoder and a campaign save inherits every validation the skirmish save
## already has. And **it never touches the skirmish file**: campaign progress
## lives beside it under its own name, so "Continue" means one unambiguous thing
## on each of the two cards and finishing a campaign mission cannot overwrite an
## unrelated match.

## 2 carries the mission tally beside the battle — its counters, and since the
## event system the beats that have already fired and the hidden objectives they
## revealed, all of which are counters like any other and so needed no second
## format.
##
## 3 carries the consequence ledger: the named facts one mission wrote and a
## later one reads (campaign-depth D5). A section of its own with its own shape
## rules rather than a key smuggled into 2, because `validate` refuses a file no
## writer could have produced and a version 2 profile carrying flags is one.
##
## 4 carries the army the war remembers: what survived the last mission that
## carried its survivors out (campaign-depth D6). A section of its own for the
## same reason the ledger got one — a version 3 profile carrying a roster is a
## file no writer could have produced, and `validate` refuses those.
##
## A profile below the current version loads with the parts it never had empty,
## which is what it was playing with.
const VERSION := 4
## The version the ledger arrived in, named rather than read off `VERSION` so the
## refusal below stays about the section it is checking when the next format lands.
const LEDGER_VERSION := 3
## The version the carried army arrived in, named for the same reason.
const ROSTER_VERSION := 4


## The whole of a campaign profile, as a plain dictionary.
static func encode(
	state: CampaignState, battle: Dictionary = {}, tally: MissionProgress = null
) -> Dictionary:
	var unlocked: Array[String] = []
	for mission_id: StringName in state.unlocked:
		if state.unlocked[mission_id]:
			unlocked.append(String(mission_id))
	unlocked.sort()
	var records: Dictionary = {}
	for mission_id: StringName in state.records:
		var record: CampaignState.MissionRecord = state.records[mission_id]
		records[String(mission_id)] = {"stars": record.stars, "best_day": record.best_day}
	var data := {
		"version": VERSION,
		"campaign_id": String(state.campaign_id),
		"unlocked": unlocked,
		"records": records,
		"active_mission": String(state.active_mission),
		"flags": _flags_of(state),
		"roster": _roster_of(state),
	}
	# The tally rides with the battle and is dropped with it: bookkeeping for a
	# mission nobody is in the middle of is bookkeeping nobody can use, and it is
	# what stops a restarted mission opening with the last attempt's losses.
	if not battle.is_empty():
		data["battle"] = battle
		if tally != null and not tally.is_empty():
			data["mission_progress"] = tally.to_dict()
	return data


## The progress in this dictionary, or null when it could not have been written
## by any profile. `validate` is what says why.
static func decode(data: Dictionary) -> CampaignState:
	var error := validate(data)
	if error != "":
		push_error("CampaignSaveCodec: %s" % error)
		return null
	var state := CampaignState.new()
	state.campaign_id = StringName(data["campaign_id"])
	for mission_id: String in data["unlocked"]:
		state.unlocked[StringName(mission_id)] = true
	var records: Dictionary = data["records"]
	for mission_id: String in records:
		var record: Dictionary = records[mission_id]
		state.records[StringName(mission_id)] = CampaignState.MissionRecord.new(
			int(record["stars"]), int(record["best_day"])
		)
	state.active_mission = StringName(data.get("active_mission", ""))
	var flags: Dictionary = data.get("flags", {})
	for name: String in flags:
		state.flags[StringName(name)] = int(flags[name])
	for record: Dictionary in data.get("roster", []):
		state.roster.append(CarriedUnit.from_dict(record))
	return state


## The ledger as the profile stores it: a plain dictionary in name order, so two
## profiles holding the same war are the same text.
static func _flags_of(state: CampaignState) -> Dictionary:
	var names: Array[String] = []
	for name: StringName in state.flags:
		names.append(String(name))
	names.sort()
	var flags: Dictionary = {}
	for name: String in names:
		flags[name] = state.flags[StringName(name)]
	return flags


## The carried army as the profile stores it: a list in the order it will fill the
## next board's carry slots, which is the order it was banked in.
static func _roster_of(state: CampaignState) -> Array:
	var roster: Array = []
	for carried: CarriedUnit in state.roster:
		roster.append(carried.to_dict())
	return roster


## The embedded battle, or an empty dictionary when the profile is between
## missions. Handed straight to `SaveCodec.decode`, never re-read here.
static func battle_of(data: Dictionary) -> Dictionary:
	var battle = data.get("battle", {})
	return battle if battle is Dictionary else {}


## The tally that battle was being kept with, empty when the profile holds none —
## which is every version 1 profile, and every profile between missions.
static func tally_of(data: Dictionary) -> MissionProgress:
	var counters = data.get("mission_progress", {})
	return MissionProgress.from_dict(counters if counters is Dictionary else {})


## Why this dictionary is not a campaign profile, or "".
##
## Refuses the shape rather than the content: a mission id this campaign no
## longer has is *not* an error, because a save outliving a renamed mission
## should lose that mission's record rather than the whole profile. What cannot
## be tolerated is a file no writer could have produced.
static func validate(data: Dictionary) -> String:
	if not data.has("version"):
		return "save has no version"
	var version := int(data["version"])
	if version <= 0 or version > VERSION:
		return "save claims version %d; this build writes %d" % [version, VERSION]
	if not data.has("campaign_id") or not (data["campaign_id"] is String):
		return "save names no campaign"
	if String(data["campaign_id"]) == "":
		return "save names an empty campaign"
	for section_error: Callable in [_progress_error, _battle_error, _flags_error, _roster_error]:
		var error: String = section_error.call(data)
		if error != "":
			return error
	return ""


## Why this profile's missions, unlocked and cleared, are not a campaign's, or "".
static func _progress_error(data: Dictionary) -> String:
	if not data.has("unlocked") or not (data["unlocked"] is Array):
		return "save has no unlocked list"
	for entry in data["unlocked"]:
		if not (entry is String) or String(entry) == "":
			return "unlocked list holds %s, which is not a mission id" % [entry]
	if not data.has("records") or not (data["records"] is Dictionary):
		return "save has no records"
	var records: Dictionary = data["records"]
	for key in records:
		if not (key is String):
			return "records are keyed by %s, which is not a mission id" % [key]
		var record = records[key]
		if not (record is Dictionary) or not record.has("stars") or not record.has("best_day"):
			return "record for '%s' is not a result" % key
		if int(record["stars"]) < 0:
			return "record for '%s' holds %d stars" % [key, int(record["stars"])]
	if data["unlocked"].is_empty() and records.is_empty():
		return "save has neither an unlocked mission nor a cleared one"
	return ""


## Why this profile's battle in progress is not one, or "".
static func _battle_error(data: Dictionary) -> String:
	if data.has("battle") and not (data["battle"] is Dictionary):
		return "save holds a battle that is not a snapshot"
	if data.has("battle") and String(data.get("active_mission", "")) == "":
		return "save holds a battle but names no mission it belongs to"
	if data.has("mission_progress"):
		if not (data["mission_progress"] is Dictionary):
			return "save holds a tally that is not a set of counters"
		if not data.has("battle"):
			return "save holds a tally but no battle it was kept for"
		var error := MissionProgress.tally_error(data["mission_progress"])
		if error != "":
			return error
	return ""


## Why this profile's ledger is not one, or "". Tolerant of a fact no mission
## writes any more, for the reason a record of a renamed mission is tolerated —
## but not of a derived name, which nothing has ever stored, and not of a fact in a
## profile older than the ledger, which no writer could have put there. An older
## profile whose section is *empty* carries no ledger at all and loads with an empty
## one, which is what it was playing with.
static func _flags_error(data: Dictionary) -> String:
	if not data.has("flags"):
		return ""
	if not (data["flags"] is Dictionary):
		return "save holds a ledger that is not a set of facts"
	var flags: Dictionary = data["flags"]
	var version := int(data["version"])
	if not flags.is_empty() and version < LEDGER_VERSION:
		return "save claims version %d; the ledger arrived in %d" % [version, LEDGER_VERSION]
	for key in flags:
		if not (key is String):
			return "the ledger holds '%s', which is not a flag" % [key]
		var name_error := CampaignState.flag_name_error(StringName(key))
		if name_error != "":
			return "the ledger: %s" % name_error
		if CampaignState.is_derived(StringName(key)):
			return "the ledger holds '%s', which is the campaign's own record" % key
		var value = flags[key]
		if not (value is float or value is int) or int(value) < 0:
			return "flag '%s' holds %s" % [key, value]
	return ""


## Why this profile's carried army is not one, or "". The ledger's rules at the
## width a roster has: a profile older than the section may not carry an army, an
## empty section is what a profile from before it was playing with, and each record
## is held to `CarriedUnit`'s own shape rather than to a second opinion here.
static func _roster_error(data: Dictionary) -> String:
	if not data.has("roster"):
		return ""
	if not (data["roster"] is Array):
		return "save holds a carried army that is not a list"
	var roster: Array = data["roster"]
	var version := int(data["version"])
	if not roster.is_empty() and version < ROSTER_VERSION:
		return "save claims version %d; the carried army arrived in %d" % [version, ROSTER_VERSION]
	for record in roster:
		var error := CarriedUnit.record_error(record)
		if error != "":
			return "the carried army: %s" % error
	return ""
