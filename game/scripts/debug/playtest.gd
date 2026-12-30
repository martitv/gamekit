extends CanvasLayer
## Autoload `Playtest`: the director plays and comments; sessions read it when they have stopped (`gk playtest`, tools/playtest.py).
## Does nothing at all unless the game was started with --gk-playtest=<folder>: no node, no sound tap, no file.
## F11 writes a comment (the world stands still while the director types), F12 talks: held, or a tap starts it
## and the next one ends it, as a click on the button in the top right corner does.
## A talk in which nobody spoke is no comment. Each comment keeps its moment, a still,
## where the player is, what it says of itself and the last events. Every sound that plays is a line in sounds.jsonl. Game sound goes
## to sound.f32 as it plays; the tools record the picture of this window only and open the microphone only during a talk.

const CHAT_KEY: Key = KEY_F11
const TALK_KEY: Key = KEY_F12
const KEYS_HELP: String = "F11  playtest: write a comment\nF12  playtest: talk (hold, or tap to start and to stop)\nor the buttons in the top right corner"
const WRITE_WORDS: String = "Write  F11"
const TALK_WORDS: String = "Talk  F12"
const POLL: float = 0.25
const SHOWN: float = 14.0  ## Seconds the words heard stay on screen.
const TAP: float = 0.3  ## Seconds. F12 let go sooner: the talk goes on until the next tap.
const LONG_FRAME: float = 0.05  ## A frame counts for no more in that: one that hangs must not make a tap a hold, and close the microphone.
const MIC_ALIVE: float = 0.5  ## The talk goes on: said this often, else the tools close the microphone.
const SOUND_BUFFER: float = 1.0
const DRIVE: String = "res://test/support/playtest_drive.gd"

var notes: PlaytestNotes
var is_on: bool = false
var is_typing: bool = false
var talking: String = ""  ## The comment being spoken now; empty: nobody talks.
var mic_open: bool = false

var _stays_on: bool = false  ## This talk was started with a click or a tap: the next one ends it.
var _held: float = 0.0  ## How long F12 has been down.

var _capture: AudioEffectCapture
var _sound: FileAccess
var _discarded: int = 0
var _sounds: PlaytestSounds
var _frames: FileAccess
var _last_usec: int = 0
var _poll_left: float = 0.0
var _alive_left: float = 0.0
var _shown_left: float = 0.0
var _udp: PacketPeerUDP
var _mic_port: int = 0
var _chat_at: float = 0.0
var _chat_still: String = ""
var _chat_game: Dictionary = {}
var _window: Window
var _line: LineEdit
var _sign: Label
var _status: Label
var _talk_button: Button
var _said: Label


func _ready() -> void:
	var dir: String = PlaytestNotes.dir_from(OS.get_cmdline_user_args())
	if dir.is_empty():
		process_mode = Node.PROCESS_MODE_DISABLED
		return
	await get_tree().process_frame  # the first scene loads first: a sound tap opened before it overflows while it loads
	await get_tree().process_frame
	start(dir)
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--gk-playtest-seconds="):
			get_tree().create_timer(float(arg.get_slice("=", 1)), true, false, true).timeout.connect(get_tree().quit)
	if OS.get_cmdline_user_args().has("--gk-playtest-drive"):
		var drive: Node = (load(DRIVE) as GDScript).new()
		add_child(drive)


func start(dir: String, with_sound: bool = true) -> void:
	is_on = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 120
	var started: float = Time.get_unix_time_from_system()
	if with_sound:
		_capture = AudioEffectCapture.new()
		_capture.buffer_length = SOUND_BUFFER
		AudioServer.add_bus_effect(0, _capture)
		started = Time.get_unix_time_from_system()
	notes = PlaytestNotes.new(dir, started)
	if with_sound:
		_sound = FileAccess.open(dir.path_join("sound.f32"), FileAccess.WRITE)
	_frames = FileAccess.open(dir.path_join("frames.csv"), FileAccess.WRITE)
	_sounds = PlaytestSounds.new(get_tree(), dir.path_join("sounds.jsonl"))
	_last_usec = Time.get_ticks_usec()
	_write_game_json(dir, started)
	var bus: Node = get_node_or_null(^"/root/Bus")  # a game with an event bus of that name: `signal event_emitted(event: StringName, payload: Dictionary)`
	if bus != null and bus.has_signal(&"event_emitted"):
		bus.connect(&"event_emitted", _on_event)
	_build_ui()
	_udp = PacketPeerUDP.new()
	_udp.bind(0, "127.0.0.1")


func _write_game_json(dir: String, started: float) -> void:
	var f: FileAccess = FileAccess.open(dir.path_join("game.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify({
		"pid": OS.get_process_id(), "started": started,
		"hwnd": DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE) if DisplayServer.get_name() != "headless" else 0,
		"mix_rate": AudioServer.get_mix_rate(), "channels": 2, "sound": "f32le" if _capture != null else "",
		"output_latency": AudioServer.get_output_latency(),
	}, "  "))
	f.close()


func _build_ui() -> void:
	_build_corner()
	_sign = _label(Control.PRESET_CENTER_TOP, PlainUi.BAD, 22)
	_sign.visible = false
	_said = _label(Control.PRESET_BOTTOM_LEFT, PlainUi.TEXT, 16)
	_said.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_said.custom_minimum_size = Vector2(400, 0)
	_said.visible = false
	_window = Window.new()
	_window.borderless = true
	_window.transient = true
	_window.exclusive = true
	_window.unresizable = true
	_window.visible = false
	_window.size = Vector2i(640, 44)
	_window.close_requested.connect(_close_chat)
	_line = LineEdit.new()
	_line.placeholder_text = "Comment on what you see, Enter sends, Esc drops it"
	_line.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_line.text_submitted.connect(_send_chat)
	_line.gui_input.connect(_on_line_input)
	_window.add_child(_line)
	add_child(_window)


## Buttons stop the mouse. A game that reads the mouse itself (Input.is_action_pressed) must leave clicks on a Control alone:
## get_viewport().gui_get_hovered_control() != null.
func _build_corner() -> void:
	var corner: HBoxContainer = HBoxContainer.new()
	corner.add_to_group(PlaytestNotes.CORNER)
	_status = PlainUi.text("PLAYTEST", PlainUi.FAINT, 13)
	_status.add_theme_stylebox_override(&"normal", PlainUi.plate())
	_status.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	corner.add_child(_status)
	corner.add_child(_corner_button(WRITE_WORDS, 96.0, _on_write_clicked))
	_talk_button = _corner_button(TALK_WORDS, 150.0, _on_talk_clicked)
	corner.add_child(_talk_button)
	add_child(corner)
	corner.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 12)
	corner.grow_horizontal = Control.GROW_DIRECTION_BEGIN


## `wide`: room for all it will say, so that it stays under the mouse.
func _corner_button(words: String, wide: float, clicked: Callable) -> Button:
	var button: Button = PlainUi.button(words)
	button.custom_minimum_size = Vector2(wide, 0)
	button.pressed.connect(clicked)
	return button


func _on_write_clicked() -> void:
	if _may_write():
		open_chat()


func _on_talk_clicked() -> void:
	if not talking.is_empty():
		stop_talk()
	elif not is_typing and _find_mic():
		start_talk(true)
	elif not is_typing:
		show_said("no microphone in this playtest: write it (F11)", PlainUi.BAD)


## The talk button says whether the microphone is open.
func _show_mic() -> void:
	var words: String = TALK_WORDS
	if mic_open:
		words = "MIC OPEN  stop" if _stays_on else "MIC OPEN"
		_sign.text = "MIC OPEN  speak, " + ("tap F12 or click the button to send" if _stays_on else "let go of F12 to send")
	elif not talking.is_empty():
		words = "opening..."
	_talk_button.text = words
	for state: StringName in [&"font_color", &"font_hover_color", &"font_pressed_color"]:
		if mic_open:
			_talk_button.add_theme_color_override(state, PlainUi.BAD)
		else:
			_talk_button.remove_theme_color_override(state)


func _label(where: Control.LayoutPreset, color: Color, size: int) -> Label:
	var label: Label = PlainUi.text("", color, size)
	label.add_theme_stylebox_override(&"normal", PlainUi.plate())
	add_child(label)
	label.set_anchors_and_offsets_preset(where, Control.PRESET_MODE_MINSIZE, 12)
	label.grow_horizontal = Control.GROW_DIRECTION_BOTH
	if where == Control.PRESET_BOTTOM_LEFT:
		label.grow_horizontal = Control.GROW_DIRECTION_END
		label.grow_vertical = Control.GROW_DIRECTION_BEGIN
	return label


func _process(delta: float) -> void:
	if not is_on:
		return
	var usec: int = Time.get_ticks_usec()
	if _frames != null:
		_frames.store_line("%d,%d" % [int((Time.get_unix_time_from_system() - notes.started) * 1000.0), usec - _last_usec])
	_held += minf(delta, LONG_FRAME)
	_last_usec = usec
	_sounds.update(notes.moment(Time.get_unix_time_from_system()))
	_drain_sound()
	_read_mic_replies()
	if not talking.is_empty():
		_alive_left -= delta
		if _alive_left <= 0.0:
			_alive_left = MIC_ALIVE
			_tell_mic("on " + talking)
	if _shown_left > 0.0:
		_shown_left -= delta
		_said.visible = _shown_left > 0.0
	_poll_left -= delta
	if _poll_left <= 0.0:
		_poll_left = POLL
		_poll_files()


func _drain_sound() -> void:
	if _capture == null or _sound == null:
		return
	var available: int = _capture.get_frames_available()
	if available > 0:
		_sound.store_buffer(_capture.get_buffer(available).to_byte_array())
	var lost: int = _capture.get_discarded_frames() - _discarded
	if lost > 0:  # a long frame (a scene loading) overflowed the tap: silence in its place keeps the sound in time
		_discarded += lost
		var silence: PackedByteArray = PackedByteArray()
		silence.resize(lost * 8)
		_sound.store_buffer(silence)


func _poll_files() -> void:
	for row: Dictionary in notes.read_new("heard.jsonl"):
		_show_heard(row)
	var is_filmed: bool = FileAccess.file_exists(notes.dir.path_join("film.json"))
	_status.text = "PLAYTEST  REC" if is_filmed else "PLAYTEST"
	_status.add_theme_color_override(&"font_color", PlainUi.BAD if is_filmed else PlainUi.FAINT)
	if _sound != null:
		_sound.flush()
	if _frames != null:
		_frames.flush()
	_sounds.flush()
	for list: Node in get_tree().get_nodes_in_group(KeyList.GROUP):
		if not list.has_meta(&"playtest") and list is KeyList:
			list.set_meta(&"playtest", true)
			(list as KeyList).add_keys(KEYS_HELP)


func _show_heard(row: Dictionary) -> void:
	var id: String = row.get("id", "")
	var words: String = row.get("text", "")
	if not words.is_empty():
		show_said("%s  you said: %s" % [id, words], PlainUi.FAINT)
	elif row.get("nothing", false):
		show_said("%s  nothing heard, so no comment" % id, PlainUi.BAD)
	elif row.has("error"):
		show_said("%s  %s" % [id, row["error"]], PlainUi.BAD)
	else:
		show_said("%s  no words made out: the recording is kept" % id, PlainUi.FAINT)


func show_said(words: String, color: Color) -> void:
	_said.text = words
	_said.add_theme_color_override(&"font_color", color)
	_said.visible = true
	_said.reset_size()
	_said.position = Vector2(12, _said.get_parent_area_size().y - _said.size.y - 12)
	_shown_left = SHOWN


func _input(event: InputEvent) -> void:
	var key: InputEventKey = event as InputEventKey
	if not is_on or key == null or key.echo:
		return
	if key.physical_keycode == CHAT_KEY and key.pressed and _may_write():
		open_chat()
	elif key.physical_keycode == TALK_KEY and key.pressed and not is_typing:
		_held = 0.0
		if talking.is_empty():
			start_talk()
	elif key.physical_keycode == TALK_KEY and not key.pressed and not talking.is_empty():
		_let_go()
	else:
		return
	get_viewport().set_input_as_handled()


## The end of a tap ends a talk that stays on, not its beginning: who holds the key and speaks once more is still heard.
func _let_go() -> void:
	if _stays_on or _held >= TAP or not _find_mic():
		stop_talk()
	else:
		_stays_on = true
		_show_mic()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and is_on and not talking.is_empty():
		stop_talk()  # a key let go in another window never comes here


## What the director sees now, kept before anything of ours covers it.
func _still(id: String) -> String:
	var name: String = "stills/%s.png" % id
	if DisplayServer.get_name() == "headless":
		return ""
	var image: Image = get_viewport().get_texture().get_image()
	var path: String = notes.dir.path_join(name)
	WorkerThreadPool.add_task(func() -> void: image.save_png(path))
	return name


## A talk that stays on does not stand in the way: it is easily forgotten, and then one would type into the game.
func _may_write() -> bool:
	return not is_typing and (talking.is_empty() or _stays_on)


func open_chat() -> void:
	if not talking.is_empty():
		stop_talk()
	is_typing = true
	_chat_at = Time.get_unix_time_from_system()
	_chat_game = PlaytestNotes.player_state(get_tree())
	_chat_still = _still(notes.next_id())
	Pause.hold(self)  # the world must not see what is typed
	var screen: Vector2 = get_viewport().get_visible_rect().size
	_window.position = Vector2i(int((screen.x - _window.size.x) * 0.5), int(screen.y * 0.7))
	_window.popup()
	_line.clear()
	_line.grab_focus()


func _send_chat(text: String) -> void:
	if not text.strip_edges().is_empty():
		var row: Dictionary = notes.comment("chat", text.strip_edges(), _chat_at, _chat_still, _chat_game)
		show_said("%s  saved for after the session" % row["id"], PlainUi.FAINT)
	_close_chat()


func _on_line_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		_close_chat()
		_window.set_input_as_handled()


func _close_chat() -> void:
	if not is_typing:
		return
	is_typing = false
	_window.hide()
	Pause.release(self)


func start_talk(stays_on: bool = false) -> void:
	_stays_on = stays_on
	talking = notes.next_id()
	var unix: float = Time.get_unix_time_from_system()
	notes.comment("talk", "", unix, _still(talking), PlaytestNotes.player_state(get_tree()))
	_alive_left = MIC_ALIVE
	_sign.visible = true
	if _find_mic():
		_sign.text = "mic opening..."
		_tell_mic("on " + talking)
	else:
		_sign.text = "no microphone in this playtest: use F11"
	_show_mic()


func stop_talk() -> void:
	_tell_mic("off " + talking)
	talking = ""
	if not mic_open:
		_sign.visible = false
	_show_mic()


func _find_mic() -> bool:
	if _mic_port == 0 and FileAccess.file_exists(notes.dir.path_join("hear.json")):
		var hear: Variant = JSON.parse_string(FileAccess.get_file_as_string(notes.dir.path_join("hear.json")))
		if hear is Dictionary:
			_mic_port = int((hear as Dictionary).get("port", 0))
	return _mic_port > 0


func _tell_mic(words: String) -> void:
	if _mic_port > 0:
		_udp.set_dest_address("127.0.0.1", _mic_port)
		_udp.put_packet(words.to_utf8_buffer())


## The tools say when the microphone is really open: the sign shows exactly then.
func _read_mic_replies() -> void:
	while _udp != null and _udp.get_available_packet_count() > 0:
		var words: PackedStringArray = _udp.get_packet().get_string_from_utf8().split(" ")
		match words[0]:
			"open":
				mic_open = true
				_sign.visible = true
			"failed":
				_sign.text = "the microphone did not open: see tools.log, or use F11"
				_sign.visible = true
				if _stays_on and not talking.is_empty():  # nothing to let go of
					show_said(_sign.text, PlainUi.BAD)
					stop_talk()
			"closed":
				mic_open = false
				var id: String = words[1] if words.size() > 1 else ""
				var by_itself: bool = id == talking and not id.is_empty()
				if by_itself:  # it was open too long: the tools end a talk themselves, and must not hear of this one again
					talking = ""
				_sign.visible = not talking.is_empty()
				if by_itself:
					show_said("%s  the microphone closed by itself: talk again for the rest" % id, PlainUi.BAD)
				else:
					show_said("%s  hearing..." % id, PlainUi.FAINT)
		_show_mic()


func _on_event(event: StringName, payload: Dictionary) -> void:
	notes.add_event(Time.get_unix_time_from_system(), event, payload)


func _exit_tree() -> void:
	if not is_on:
		return
	_close_chat()
	if not talking.is_empty():
		_tell_mic("off " + talking)
	_drain_sound()
	if _sound != null:
		_sound.close()
	if _frames != null:
		_frames.close()
	_sounds.close()
	if _capture != null:
		for i: int in AudioServer.get_bus_effect_count(0):
			if AudioServer.get_bus_effect(0, i) == _capture:
				AudioServer.remove_bus_effect(0, i)
				break
