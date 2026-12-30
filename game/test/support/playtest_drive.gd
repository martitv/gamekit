extends Node
## For checking `gk playtest` without a person: `gk playtest <scene> --fake-mic <wav> -- --gk-playtest-drive`.
## Plays a director who writes a comment, holds the talk key, resizes the window, writes another one and quits, all by made-up events.
## Prints where the player is around the typing: it must not change, the world stands still while one types.

const STEPS: Array[Array] = [
	[3.0, "chat", "wasd the box is stuck in the wall"],
	[6.0, "talk_down", ""],
	[8.0, "resize", ""],
	[10.0, "talk_up", ""],
	[13.0, "chat", "after talking, QG 123"],
	[16.0, "talk_tap", ""],
	[17.0, "talk_tap", ""],
	[18.0, "talk_tap", ""],
	[21.0, "talk_tap", ""],
	[30.0, "quit", ""],
]

var _time: float = 0.0
var _next: int = 0


func _process(delta: float) -> void:
	_time += delta
	while _next < STEPS.size() and _time >= float(STEPS[_next][0]):
		_do(String(STEPS[_next][1]), String(STEPS[_next][2]))
		_next += 1


func _do(what: String, words: String) -> void:
	match what:
		"chat":
			print("drive: player before typing ", _player())
			_key(KEY_F11, true)
			_key(KEY_F11, false)
			for c: String in words:
				_type(c)
			await get_tree().create_timer(1.5, true).timeout
			print("drive: player while typing ", _player())
			_key(KEY_ENTER, true)
			_key(KEY_ENTER, false)
		"talk_down":
			_key(KEY_F12, true)
		"talk_up":
			_key(KEY_F12, false)
		"talk_tap":
			_key(KEY_F12, true)
			await get_tree().create_timer(0.1, true).timeout
			_key(KEY_F12, false)
			await get_tree().create_timer(0.5, true).timeout
			print("drive: after a tap ", get_parent().get(&"talking"), " mic open ", get_parent().get(&"mic_open"))
		"resize":  # the film must go on when the window changes size
			get_window().size = Vector2i(1440, 810)
		"quit":
			get_tree().quit()


func _player() -> Variant:
	var player: Node3D = get_tree().get_first_node_in_group(PlaytestNotes.PLAYER) as Node3D
	return player.global_position if player != null else null


func _type(c: String) -> void:
	var code: Key = OS.find_keycode_from_string(c.to_upper()) if c != " " else KEY_SPACE
	var down: InputEventKey = InputEventKey.new()
	down.keycode = code
	down.physical_keycode = code
	down.unicode = c.unicode_at(0)
	down.pressed = true
	Input.parse_input_event(down)
	var up: InputEventKey = down.duplicate() as InputEventKey
	up.pressed = false
	Input.parse_input_event(up)


func _key(code: Key, down: bool) -> void:
	var key: InputEventKey = InputEventKey.new()
	key.keycode = code
	key.physical_keycode = code
	key.pressed = down
	Input.parse_input_event(key)
