class_name KeyList
extends Label
## The keys of the game and its version (`gk release` puts it in), in the top left corner. Folded to one line until H is pressed, so that it does not
## cover the game. Put one in the level and write the game's keys in it, a line each: `Space  jump`.

const TOGGLE_KEY: Key = KEY_H
const GROUP: StringName = &"key_list"
const FOLDED: String = "H  keys"

@export_multiline var keys: String = ""

static var unfolded: bool = false  ## Stays as it was after a restart.

var _said: Dictionary[Object, String] = {}  ## Who -> the short line it shows by itself.
var _line: Label


func _ready() -> void:
	add_to_group(GROUP)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override(&"normal", PlainUi.plate())
	add_theme_font_size_override(&"font_size", 14)
	add_theme_color_override(&"font_color", PlainUi.TEXT)
	_show()


func _unhandled_input(event: InputEvent) -> void:
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.echo or key.physical_keycode != TOGGLE_KEY:
		return
	_toggle()


## More keys at the end of the list (Playtest's, only in a playtest).
func add_keys(lines: String) -> void:
	keys += "\n\n" + lines
	_show()


## More keys at the top of the list, under how to fold it: what a demo adds to the game's own.
func add_keys_first(lines: String) -> void:
	keys = "%s\n\n%s\n\n%s" % [keys.get_slice("\n", 0), lines, keys.substr(keys.get_slice("\n", 0).length()).strip_edges()]
	keys = keys.strip_edges()
	_show()


## One more key of the game, under the line that begins with `after`, or at the end.
func add_key(line: String, after: String) -> void:
	var lines: PackedStringArray = keys.split("\n")
	var at: int = Array(lines).find_custom(func(one: String) -> bool: return one.begins_with(after))
	lines.insert(at + 1 if at >= 0 else lines.size(), line)
	keys = "\n".join(lines)
	_show()


## The one short line that is on the screen without H, under the folded list. Each `who` has one, "" takes it away.
func say(who: Object, words: String) -> void:
	var flat: String = " ".join(words.split("\n", false))
	if _said.get(who, "") == flat:
		return
	if flat == "":
		_said.erase(who)
	else:
		_said[who] = flat
	_show()


func said() -> String:
	return "   ".join(_said.values())


func _toggle() -> void:
	unfolded = not unfolded
	_show()


func _show() -> void:
	text = keys if unfolded else "%s   %s" % [FOLDED, ProjectSettings.get_setting("application/config/version", "")]
	if unfolded and said() != "":
		text = "%s\n\n%s" % [said(), keys]
	reset_size()
	_show_line()


func _show_line() -> void:
	if _line == null:
		if _said.is_empty():
			return
		_line = PlainUi.text("")
		_line.add_theme_stylebox_override(&"normal", PlainUi.plate())
		add_child(_line)
	_line.text = said()
	_line.visible = not unfolded and _line.text != ""
	_line.reset_size()
	_line.position = Vector2(0.0, size.y + 4.0)
