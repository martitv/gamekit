class_name PlaytestSounds
extends RefCounted
## Every sound and piece of music a playtest plays, so "that sound" in a comment can be found afterwards.
## Watches the players themselves, not the cue tables: a voice or music that no table knows is in it too.
## sounds.jsonl: {n, on, file, bus, db, node} when one starts, {n, off} when it ends. Times count from the start of the sound file.

var _tree: SceneTree
var _file: FileAccess
var _players: Dictionary[int, Node] = {}  ## instance id -> player
var _playing: Dictionary[int, Dictionary] = {}  ## instance id -> {n, stream}
var _count: int = 0


func _init(tree: SceneTree, path: String) -> void:
	_tree = tree
	_file = FileAccess.open(path, FileAccess.WRITE)
	for kind: String in ["AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D"]:
		for node: Node in tree.root.find_children("*", kind, true, false):
			_watch(node)
	tree.node_added.connect(_watch)


func _watch(node: Node) -> void:
	if node is AudioStreamPlayer or node is AudioStreamPlayer2D or node is AudioStreamPlayer3D:
		_players[node.get_instance_id()] = node


## Called every frame: a one-shot can be over within a few.
func update(now: float) -> void:
	for id: int in _players.keys():
		if not is_instance_id_valid(id):
			_players.erase(id)
			_end(id, now)
			continue
		var player: Node = _players[id]
		var stream: AudioStream = player.get(&"stream") as AudioStream
		var is_playing: bool = player.get(&"playing") and stream != null
		if _playing.has(id) and (not is_playing or _playing[id]["stream"] != stream):
			_end(id, now)
		if is_playing and not _playing.has(id):
			_begin(id, player, stream, now)


func flush() -> void:
	_file.flush()


func close() -> void:
	if _tree.node_added.is_connected(_watch):
		_tree.node_added.disconnect(_watch)
	_file.close()


func _begin(id: int, player: Node, stream: AudioStream, now: float) -> void:
	_count += 1
	_playing[id] = {"n": _count, "stream": stream}
	_file.store_line(JSON.stringify({
		"n": _count, "on": snappedf(now, 0.01),
		"file": stream.resource_path if not stream.resource_path.is_empty() else stream.get_class(),
		"bus": String(player.get(&"bus")), "db": snappedf(player.get(&"volume_db"), 0.1),
		"node": String(player.get_parent().name) if player.get_parent() != null else "",
	}))


func _end(id: int, now: float) -> void:
	if _playing.has(id):
		_file.store_line(JSON.stringify({"n": _playing[id]["n"], "off": snappedf(now, 0.01)}))
		_playing.erase(id)
