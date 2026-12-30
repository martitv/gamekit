class_name PlaytestNotes
extends RefCounted
## What a playtest keeps on disk (`gk playtest`, tools/playtest.py): one folder per playtest, one jsonl per writer.
## comments.jsonl is written here, one line the moment a comment is sent; heard.jsonl (the words spoken) is written by
## the tools and read back here a line at a time.

const ARG: String = "--gk-playtest="
const EVENTS_KEPT: int = 12
const NOISY: Array[StringName] = [&"stepped"]  ## Events that come many times a second: they would push out the ones that say something.
const CORNER: StringName = &"playtest_corner"  ## The group of the buttons in the top right corner: demos write below them.
const PLAYER: StringName = &"player"  ## The group of what the person plays.

var dir: String = ""
var started: float = 0.0  ## Unix seconds the sound file starts at; every moment is counted from it.
var _count: int = 0
var _events: Array[Dictionary] = []
var _read_at: Dictionary[String, int] = {}  ## file name -> how far it is read


## The playtest folder from the command line; empty: no playtest, and nothing may happen.
static func dir_from(args: PackedStringArray) -> String:
	for arg: String in args:
		if arg.begins_with(ARG):
			return arg.trim_prefix(ARG)
	return ""


func _init(folder: String, start: float) -> void:
	dir = folder
	started = start
	DirAccess.make_dir_recursive_absolute(dir.path_join("stills"))
	for line: Dictionary in read_new("comments.jsonl"):  # a game that was restarted into the same folder goes on counting
		_count = maxi(_count, int(String(line.get("id", "c0")).trim_prefix("c")))


func moment(unix: float) -> float:
	return snappedf(unix - started, 0.01)


## Keeps the last few events, as plain values: a payload can hold a node that is freed by the time it is written.
func add_event(unix: float, event: StringName, payload: Dictionary) -> void:
	if NOISY.has(event):
		return
	var plain: Dictionary = {}
	for key: Variant in payload:
		plain[str(key)] = plain_value(payload[key])
	_events.append({"t": moment(unix), "event": String(event), "payload": plain})
	if _events.size() > EVENTS_KEPT:
		_events.pop_front()


func events() -> Array[Dictionary]:
	return _events.duplicate(true)


static func plain_value(value: Variant) -> Variant:
	if typeof(value) == TYPE_OBJECT:
		if not is_instance_valid(value):
			return "<freed>"
		return String((value as Node).name) if value is Node else str(value).left(80)
	match typeof(value):
		TYPE_NIL, TYPE_BOOL, TYPE_INT, TYPE_STRING:
			return value
		TYPE_FLOAT:
			return snappedf(value, 0.01)
		TYPE_STRING_NAME:
			return String(value)
		TYPE_VECTOR3:
			var v: Vector3 = value
			return [snappedf(v.x, 0.01), snappedf(v.y, 0.01), snappedf(v.z, 0.01)]
		TYPE_VECTOR2:
			var w: Vector2 = value
			return [snappedf(w.x, 0.01), snappedf(w.y, 0.01)]
	if value is Array:
		var list: Array = []
		for one: Variant in value:
			list.append(plain_value(one))
		return list
	return str(value).left(80)


## A new comment: written to comments.jsonl at once. kind: chat (text typed) or talk (text comes later in heard.jsonl).
func comment(kind: String, text: String, unix: float, still: String, game: Dictionary) -> Dictionary:
	_count += 1
	var row: Dictionary = {
		"id": "c%d" % _count, "kind": kind, "text": text, "t": moment(unix), "unix": snappedf(unix, 0.001),
		"still": still, "game": game, "events": events(),
	}
	append("comments.jsonl", row)
	return row


func next_id() -> String:
	return "c%d" % (_count + 1)


func append(file: String, row: Dictionary) -> void:
	var path: String = dir.path_join(file)
	var f: FileAccess = FileAccess.open(path, FileAccess.READ_WRITE if FileAccess.file_exists(path) else FileAccess.WRITE)
	if f == null:
		push_warning("playtest: cannot write %s" % path)
		return
	f.seek_end()
	f.store_line(JSON.stringify(row))
	f.close()


## Lines added to that file since the last call. A line still being written (no newline yet) waits for the next call.
func read_new(file: String) -> Array[Dictionary]:
	var rows: Array[Dictionary] = []
	var path: String = dir.path_join(file)
	if not FileAccess.file_exists(path):
		return rows
	var f: FileAccess = FileAccess.open(path, FileAccess.READ)
	if f == null:
		return rows
	var at: int = _read_at.get(file, 0)
	if f.get_length() <= at:
		return rows
	f.seek(at)
	var text: String = f.get_buffer(f.get_length() - at).get_string_from_utf8()
	var whole: int = text.rfind("\n") + 1
	_read_at[file] = at + text.left(whole).to_utf8_buffer().size()
	for line: String in text.left(whole).split("\n", false):
		var row: Variant = JSON.parse_string(line)
		if row is Dictionary:
			rows.append(row)
	return rows


## What the game knows about the player right now. A node in the group `player` may say more of itself:
## `func playtest_state() -> Dictionary` (what it holds, its health), a few plain values.
static func player_state(tree: SceneTree) -> Dictionary:
	var state: Dictionary = {"scene": tree.current_scene.scene_file_path if tree.current_scene != null else ""}
	var player: Node = tree.get_first_node_in_group(PLAYER)
	if player == null:
		return state
	if player is Node3D or player is Node2D:
		state["position"] = plain_value(player.get(&"global_position"))
	if player.has_method(&"playtest_state"):
		var more: Dictionary = player.call(&"playtest_state")
		for key: Variant in more:
			state[str(key)] = plain_value(more[key])
	return state
