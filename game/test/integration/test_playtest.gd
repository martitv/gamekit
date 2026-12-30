extends GutTest
## The Playtest autoload. Nothing at all without --gk-playtest; with it, a comment is a line on disk at once, and
## what is typed never reaches the game.

const PLAYTEST: GDScript = preload("res://scripts/debug/playtest.gd")

var _dir: String
var _made: Array[Node] = []
var _game: Listener
var _view: SubViewport  ## Of a known size, and nothing of GUT lies over it.


## Stands in for a game: a player who hears every key and click that is not somebody else's.
class Listener extends Node3D:
	var heard: Array[String] = []

	func _ready() -> void:
		add_to_group(PlaytestNotes.PLAYER)

	func _unhandled_input(event: InputEvent) -> void:
		if event.is_pressed() and not event.is_echo():
			heard.append(event.as_text())

	func playtest_state() -> Dictionary:
		return {"holds": "a lamp", "health": 3}


func before_each() -> void:
	_dir = ScratchFolder.make("playtest_test")


func after_each() -> void:
	for playtest: Node in _made:  # first: Windows deletes no file that is still open
		if is_instance_valid(playtest):
			playtest.free()
	_made.clear()
	if DirAccess.dir_exists_absolute(_dir):
		ScratchFolder.drop(_dir)
		assert_false(DirAccess.dir_exists_absolute(_dir), "nothing is left in user://")


func _playtest() -> Node:
	var made: Node = PLAYTEST.new()
	add_child(made)
	_made.append(made)
	made.call(&"start", _dir, false)
	return made


func _lines(file: String) -> Array[Dictionary]:
	var rows: Array[Dictionary] = []
	for line: String in FileAccess.get_file_as_string(_dir.path_join(file)).split("\n", false):
		rows.append(JSON.parse_string(line) as Dictionary)
	return rows


func _press(code: Key, down: bool, unicode: int = 0) -> void:
	var key: InputEventKey = InputEventKey.new()
	key.physical_keycode = code
	key.keycode = code
	key.unicode = unicode
	key.pressed = down
	Input.parse_input_event(key)
	Input.flush_buffered_events()


func _type(words: String) -> void:
	for c: String in words:
		var code: Key = KEY_SPACE if c == " " else OS.find_keycode_from_string(c.to_upper())
		_press(code, true, c.unicode_at(0))
		_press(code, false, c.unicode_at(0))


func test_the_autoload_does_nothing_in_a_normal_run() -> void:
	var autoload: Node = get_tree().root.get_node(^"Playtest")
	assert_eq(autoload.process_mode, Node.PROCESS_MODE_DISABLED, "not a playtest: switched off")
	assert_eq(autoload.get_child_count(), 0, "no chat line, no labels")
	assert_false(autoload.get(&"is_on"), "off")
	for i: int in AudioServer.get_bus_effect_count(0):
		assert_false(AudioServer.get_bus_effect(0, i) is AudioEffectCapture, "no sound tap on Master")
	assert_eq(PlaytestNotes.dir_from(PackedStringArray(["--gk-capture"])), "", "no folder: no playtest")
	assert_eq(PlaytestNotes.dir_from(PackedStringArray(["--gk-playtest=C:/x/y"])), "C:/x/y", "the folder")


func test_typing_never_reaches_the_game() -> void:
	_game = Listener.new()
	add_child_autofree(_game)
	_game.position = Vector3(1.234, 0, 2)
	var playtest: Node = _playtest()
	_press(KEY_F11, true)
	_press(KEY_F11, false)
	assert_true(get_tree().paused, "the world stands still while the director types")
	_type("wasd qg 123456 eficxvr")
	_press(KEY_ENTER, true)
	_press(KEY_ENTER, false)
	assert_false(get_tree().paused, "Enter sends it and the game goes on")
	await wait_physics_frames(5)
	assert_eq(_game.heard, [] as Array[String], "no key of what was typed")
	var rows: Array[Dictionary] = _lines("comments.jsonl")
	assert_eq(rows.size(), 1, "one comment, on disk at once")
	assert_eq(rows[0].get("text"), "wasd qg 123456 eficxvr", "every letter went into the line")
	assert_eq(rows[0].get("kind"), "chat", "typed")
	assert_eq(rows[0].get("id"), "c1", "first one")
	var game: Dictionary = rows[0].get("game")
	assert_eq(game.get("position"), [1.23, 0.0, 2.0], "where the player was")
	assert_eq(game.get("holds"), "a lamp", "and what it says of itself")
	assert_false(playtest.get(&"is_typing"), "the line is closed")
	_press(KEY_W, true)
	_press(KEY_W, false)
	await wait_physics_frames(2)
	assert_eq(_game.heard.size(), 1, "the same key without the line is heard: this test would see one")


func test_esc_drops_the_comment() -> void:
	_game = Listener.new()
	add_child_autofree(_game)
	var playtest: Node = _playtest()
	playtest.call(&"open_chat")
	_type("never mind")
	_press(KEY_ESCAPE, true)
	_press(KEY_ESCAPE, false)
	assert_false(playtest.get(&"is_typing"), "Esc closes the line")
	assert_false(get_tree().paused, "and lets the world go on")
	assert_eq(_game.heard, [] as Array[String], "the game does not hear that Esc: no menu closes")
	assert_eq(_lines("comments.jsonl").size(), 0, "nothing written")


func test_a_game_that_was_paused_stays_paused() -> void:
	var menu: Node = Node.new()
	add_child_autofree(menu)
	Pause.hold(menu)
	var playtest: Node = _playtest()
	playtest.call(&"open_chat")
	playtest.call(&"_send_chat", "ab")
	assert_true(get_tree().paused, "the menu still holds it")
	Pause.release(menu)
	assert_false(get_tree().paused, "until it lets go")


func test_a_held_talk_key_is_a_comment_at_once() -> void:
	var playtest: Node = _playtest()
	_press(KEY_F12, true)
	var rows: Array[Dictionary] = _lines("comments.jsonl")
	assert_eq(rows.size(), 1, "the moment is kept when the key goes down")
	assert_eq(rows[0].get("kind"), "talk", "spoken")
	assert_eq(rows[0].get("text"), "", "the words come later, in heard.jsonl")
	assert_eq(playtest.get(&"talking"), "c1", "held")
	assert_true((playtest.get(&"_sign") as Label).visible, "a sign on screen")
	_press(KEY_F12, false)
	assert_eq(playtest.get(&"talking"), "", "let go")
	assert_false((playtest.get(&"_sign") as Label).visible, "no microphone was opened: the sign goes")


## Stands in for tools/playtest_hear.py.
func _worker(playtest: Node) -> PacketPeerUDP:
	var worker: PacketPeerUDP = PacketPeerUDP.new()
	worker.bind(0, "127.0.0.1")
	(playtest.get(&"notes") as PlaytestNotes).append("hear.json", {"port": worker.get_local_port()})
	worker.set_dest_address("127.0.0.1", (playtest.get(&"_udp") as PacketPeerUDP).get_local_port())
	await wait_process_frames(2)  # a key pressed in the frame that made the node is now and then lost
	return worker


func _told(worker: PacketPeerUDP) -> Array[String]:
	var words: Array[String] = []
	while worker.get_available_packet_count() > 0:
		words.append(worker.get_packet().get_string_from_utf8())
	return words


func _tap() -> void:
	_press(KEY_F12, true)
	await wait_seconds(0.1)
	_press(KEY_F12, false)


func test_a_tap_on_the_talk_key_talks_until_the_next_tap() -> void:
	var playtest: Node = _playtest()
	var worker: PacketPeerUDP = await _worker(playtest)
	var mic_sign: Label = playtest.get(&"_sign")
	await _tap()
	worker.put_packet("open c1".to_utf8_buffer())
	await wait_seconds(0.2)
	_told(worker)
	await wait_seconds(1.2)
	assert_eq(playtest.get(&"talking"), "c1", "it goes on without the key")
	assert_has(_told(worker), "on c1", "the tools are still told, else they close the microphone")
	assert_true(mic_sign.visible, "the sign stays")
	assert_string_contains(mic_sign.text, "MIC OPEN", "and says that it is open")
	assert_string_contains(mic_sign.text, "tap F12", "and how it ends")
	await _tap()
	assert_eq(playtest.get(&"talking"), "", "the next tap ends it")
	assert_has(_told(worker), "off c1", "the tools close it")
	assert_eq(_lines("comments.jsonl").size(), 1, "one talk, one comment")


func test_a_held_talk_key_ends_the_talk_when_let_go() -> void:
	var playtest: Node = _playtest()
	var worker: PacketPeerUDP = await _worker(playtest)
	_press(KEY_F12, true)
	await wait_seconds(0.8)
	assert_eq(playtest.get(&"talking"), "c1", "held")
	_press(KEY_F12, false)
	assert_eq(playtest.get(&"talking"), "", "let go")
	assert_has(_told(worker), "off c1", "the tools close it")


func test_who_holds_the_key_in_a_talk_that_stays_on_is_heard_to_the_end() -> void:
	var playtest: Node = _playtest()
	await _worker(playtest)
	await _tap()
	_press(KEY_F12, true)
	await wait_seconds(0.5)
	assert_eq(playtest.get(&"talking"), "c1", "they speak with the key down: still open")
	_press(KEY_F12, false)
	assert_eq(playtest.get(&"talking"), "", "let go")


func test_writing_ends_a_talk_that_was_left_on() -> void:
	var playtest: Node = _playtest()
	var worker: PacketPeerUDP = await _worker(playtest)
	await _tap()
	_press(KEY_F11, true)
	_press(KEY_F11, false)
	assert_has(_told(worker), "off c1", "the microphone closes")
	assert_true(playtest.get(&"is_typing"), "and the line opens: nothing typed goes to the game")
	playtest.call(&"_send_chat", "ab")
	assert_eq(_lines("comments.jsonl").map(func(row: Dictionary) -> String: return row["id"]), ["c1", "c2"], "both are kept")


func test_the_game_says_when_nothing_was_heard() -> void:
	var playtest: Node = _playtest()
	var notes: PlaytestNotes = playtest.get(&"notes")
	var said: Label = playtest.get(&"_said")
	notes.append("heard.jsonl", {"id": "c1", "text": "", "nothing": true})
	await wait_seconds(0.4)
	assert_string_contains(said.text, "nothing heard", "nobody spoke")
	notes.append("heard.jsonl", {"id": "c2", "text": ""})
	await wait_seconds(0.4)
	assert_string_contains(said.text, "recording is kept", "in doubt it stays")


func _mouse(at: Vector2, is_click: bool, down: bool = false) -> void:
	var event: InputEventMouse
	if is_click:
		var click: InputEventMouseButton = InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = down
		event = click
	else:
		event = InputEventMouseMotion.new()
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0 as MouseButtonMask
	event.position = at
	event.global_position = at
	_view.push_input(event, true)


## As a person does: the button is down for a few frames.
func _click(at: Vector2) -> void:
	_mouse(at, true, true)
	await wait_physics_frames(4)
	_mouse(at, true, false)
	await wait_physics_frames(4)


func _corner_button(playtest: Node, words: String) -> Button:
	for button: Node in playtest.find_children("*", "Button", true, false):
		if (button as Button).text.begins_with(words):
			return button as Button
	return null


func test_the_buttons_write_and_talk_and_the_game_hears_nothing() -> void:
	_view = SubViewport.new()
	_view.size = Vector2i(1280, 720)
	_view.gui_embed_subwindows = true
	add_child_autofree(_view)
	_game = Listener.new()
	_view.add_child(_game)
	var playtest: Node = PLAYTEST.new()
	_view.add_child(playtest)
	_made.append(playtest)
	playtest.call(&"start", _dir, false)
	var worker: PacketPeerUDP = PacketPeerUDP.new()  # stands in for tools/playtest_hear.py
	worker.bind(0, "127.0.0.1")
	(playtest.get(&"notes") as PlaytestNotes).append("hear.json", {"port": worker.get_local_port()})
	await wait_physics_frames(5)

	var write: Vector2 = _corner_button(playtest, "Write").get_global_rect().get_center()
	_mouse(write, false)
	await wait_physics_frames(2)
	for i: int in 2:  # the second time the mouse has not moved since the line closed
		await _click(write)
		assert_true(playtest.get(&"is_typing"), "the write button opens the line")
		playtest.call(&"_send_chat", "ab")
		await wait_physics_frames(4)
	assert_eq(_lines("comments.jsonl").size(), 2, "two comments written")

	var talk: Button = _corner_button(playtest, "Talk")
	var over: Vector2 = talk.get_global_rect().get_center()
	_mouse(over, false)
	await wait_physics_frames(2)
	await _click(over)
	assert_eq(playtest.get(&"talking"), "c3", "a click starts the talk, and it goes on without a hold")
	assert_eq(worker.get_packet().get_string_from_utf8(), "on c3", "the tools are told")
	worker.set_dest_address("127.0.0.1", worker.get_packet_port())
	worker.put_packet("open c3".to_utf8_buffer())
	await wait_seconds(0.2)
	assert_string_contains(talk.text, "MIC OPEN", "the button shows that the microphone is open")
	assert_eq(talk.get_global_rect().get_center(), over, "and stays under the mouse")
	await _click(over)
	assert_eq(playtest.get(&"talking"), "", "the next click ends it")
	worker.put_packet("closed c3".to_utf8_buffer())
	await wait_seconds(0.2)
	assert_string_contains(talk.text, "Talk", "closed again")
	assert_eq(_game.heard, [] as Array[String], "no click on a button reaches the game")

	_mouse(Vector2(640, 300), false)
	await _click(Vector2(640, 300))
	assert_eq(_game.heard.size(), 1, "the same click beside the buttons does: this test would see one")


func test_a_talk_the_tools_ended_is_over_here_too() -> void:
	var playtest: Node = _playtest()
	_press(KEY_F12, true)
	var worker: PacketPeerUDP = PacketPeerUDP.new()
	worker.set_dest_address("127.0.0.1", (playtest.get(&"_udp") as PacketPeerUDP).get_local_port())
	worker.put_packet("open c1".to_utf8_buffer())
	await wait_seconds(0.2)
	assert_true(playtest.get(&"mic_open"), "open")
	worker.put_packet("closed c1".to_utf8_buffer())
	await wait_seconds(0.2)
	assert_eq(playtest.get(&"talking"), "", "it was open too long")
	assert_false((playtest.get(&"_sign") as Label).visible, "the sign does not say it is still open")
	_press(KEY_F12, false)


func test_the_talk_button_says_so_when_there_is_no_microphone() -> void:
	var playtest: Node = _playtest()
	_corner_button(playtest, "Talk").pressed.emit()
	assert_eq(playtest.get(&"talking"), "", "nothing starts")
	assert_string_contains((playtest.get(&"_said") as Label).text, "no microphone", "and it says why")


func test_heard_words_show_in_the_game() -> void:
	var playtest: Node = _playtest()
	var notes: PlaytestNotes = playtest.get(&"notes")
	var said: Label = playtest.get(&"_said")
	notes.append("heard.jsonl", {"id": "c2", "text": "the jump is too short"})
	await wait_seconds(0.4)
	assert_string_contains(said.text, "the jump is too short", "what the tools heard the director say")


func test_the_keys_join_the_key_list() -> void:
	var list: KeyList = KeyList.new()
	list.keys = "H  hide this"
	add_child_autofree(list)
	_playtest()
	await wait_seconds(0.4)
	assert_string_contains(list.keys, "F11", "the comment key")
	assert_string_contains(list.keys, "F12", "the talk key")


func test_notes_keep_the_last_events_as_plain_values() -> void:
	var notes: PlaytestNotes = PlaytestNotes.new(_dir, 100.0)
	var node: Node3D = Node3D.new()
	node.name = "Door"
	add_child(node)
	notes.add_event(101.0, &"opened", {"target": node, "at": Vector3(1.234, 0, 2), "tags": [&"loud"]})
	node.free()
	notes.add_event(101.5, &"stepped", {"actor": &"door_1"})
	for i: int in 20:
		notes.add_event(102.0 + i, &"seen", {"n": i})
	var events: Array[Dictionary] = notes.events()
	assert_eq(events.size(), PlaytestNotes.EVENTS_KEPT, "only the last few")
	assert_eq((events.back() as Dictionary).get("payload"), {"n": 19}, "newest last")
	var fresh: PlaytestNotes = PlaytestNotes.new(_dir, 100.0)
	var gone: Node = Node.new()
	fresh.add_event(101.0, &"opened", {"target": gone, "at": Vector3(1.234, 0, 2), "tags": [&"loud"]})
	gone.free()
	fresh.add_event(101.2, &"stepped", {"actor": &"door_1"})
	var row: Dictionary = fresh.events()[0]
	assert_eq(fresh.events().size(), 1, "steps are left out")
	assert_eq(row.get("t"), 1.0, "seconds since the sound began")
	assert_eq((row.get("payload") as Dictionary).get("at"), [1.23, 0.0, 2.0], "a vector as numbers")
	assert_eq((row.get("payload") as Dictionary).get("tags"), ["loud"], "a list as plain words")
	assert_eq(PlaytestNotes.plain_value(gone), "<freed>", "a freed node does not crash the line")


func test_read_new_waits_for_a_whole_line() -> void:
	var notes: PlaytestNotes = PlaytestNotes.new(_dir, 0.0)
	var f: FileAccess = FileAccess.open(_dir.path_join("heard.jsonl"), FileAccess.WRITE)
	f.store_string("{\"id\":\"c1\",\"text\":\"a\"}\n{\"id\":\"c2\",")
	f.close()
	assert_eq(notes.read_new("heard.jsonl").size(), 1, "the whole line")
	f = FileAccess.open(_dir.path_join("heard.jsonl"), FileAccess.READ_WRITE)
	f.seek_end()
	f.store_string("\"text\":\"b\"}\n")
	f.close()
	var rows: Array[Dictionary] = notes.read_new("heard.jsonl")
	assert_eq(rows.size(), 1, "then the rest of it")
	assert_eq(rows[0].get("id"), "c2", "once")
	assert_eq(notes.read_new("heard.jsonl").size(), 0, "nothing new")


func test_a_restart_into_the_same_folder_goes_on_counting() -> void:
	var notes: PlaytestNotes = PlaytestNotes.new(_dir, 0.0)
	notes.comment("chat", "one", 1.0, "", {})
	notes.comment("chat", "two", 2.0, "", {})
	var again: PlaytestNotes = PlaytestNotes.new(_dir, 0.0)
	assert_eq(again.comment("chat", "three", 3.0, "", {}).get("id"), "c3", "no id twice")


func test_every_sound_that_plays_is_kept() -> void:
	var before: AudioStreamPlayer = AudioStreamPlayer.new()  # music that plays already when the playtest starts
	before.stream = AudioStreamGenerator.new()
	add_child_autofree(before)
	before.play()
	var playtest: Node = _playtest()
	await wait_process_frames(3)
	var shot: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
	var knock: AudioStreamGenerator = AudioStreamGenerator.new()
	knock.resource_path = "res://assets/audio/knock_1.wav"  # no such file: only the name is written down
	shot.stream = knock
	shot.volume_db = -6.0
	add_child(shot)
	shot.play()
	await wait_process_frames(3)
	shot.free()  # a one-shot frees itself; its end is still kept
	await wait_process_frames(3)
	(playtest.get(&"_sounds") as PlaytestSounds).flush()
	var rows: Array[Dictionary] = _lines("sounds.jsonl")
	var named: Array[Dictionary] = rows.filter(func(row: Dictionary) -> bool: return String(row.get("file", "")).ends_with("audio/knock_1.wav"))
	assert_eq(named.size(), 1, "the shot, once")
	assert_eq(named[0].get("db"), -6.0, "how loud")
	assert_eq(rows.filter(func(row: Dictionary) -> bool: return row.has("off") and row["n"] == named[0]["n"]).size(), 1, "and when it ended")
	assert_eq(rows.filter(func(row: Dictionary) -> bool: return row.get("file", "") == "AudioStreamGenerator").size(), 1, "the music from before")
