class_name DemoWords
extends Node
## All the words a demo puts on the screen Its keys go into the list that H opens, before the game's own; a scene without that list gets one.
## `how` stands small at the top edge all the time, and goes while the list is open: what one looks at, what it does and what to
## press, so that nobody has to open a list to begin. `line` is for what one has to see while one plays, as which variant is on: one short line in the top left corner. Never keys.
##
##     _words.how = "DOOR. E opens it. It falls shut by itself"
##     var _words: DemoWords = DemoWords.of(self, "T  the next door\\nB  the next way")
##     _words.line = "way B"

const HOW_SIZE: int = 16
const HOW_AT: float = 8.0  ## Pixels from the top,
const HOW_UNDER_CORNER: float = 46.0  ## while the buttons of a playtest lie there.

var line: String = "":
	set(to):
		line = to
		if list != null:
			list.say(self, line)

var how: String = "":
	set(to):
		how = to
		if _how != null:
			_how.text = how

var list: KeyList  ## Null until the scene is whole.

var _keys: String = ""
var _is_played: bool = not Array(OS.get_cmdline_user_args()).any(func(arg: String) -> bool: return arg.begins_with("--auto"))  ## Else there is nothing to press.
var _how: Label  ## Null until the scene is whole.


## Call it in `_ready` of the demo.
static func of(demo: Node, keys: String = "") -> DemoWords:
	var words: DemoWords = DemoWords.new()
	words._keys = keys
	demo.add_child(words)
	return words


func _ready() -> void:
	_join.call_deferred()  # the level may come after the demo's script in the scene


func _join() -> void:
	if not is_inside_tree():
		return
	list = get_tree().get_first_node_in_group(KeyList.GROUP) as KeyList
	if list == null:
		list = _new_list()
	if _keys != "":
		list.add_keys_first(_keys)
	list.say(self, line)
	_add_how()


func _add_how() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	_how = PlainUi.text(how, PlainUi.TEXT, HOW_SIZE)
	_how.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_how.add_theme_constant_override(&"outline_size", 5)
	_how.add_theme_color_override(&"font_outline_color", Color(0.05, 0.04, 0.04))
	_how.add_theme_stylebox_override(&"normal", PlainUi.plate(0.6))
	layer.add_child(_how)
	add_child(layer)
	_how.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_how.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_how.offset_top = HOW_AT


func _process(_delta: float) -> void:
	if _how != null and is_instance_valid(list):
		_how.visible = how != "" and _is_played and list.visible and not KeyList.unfolded
		_how.position.y = HOW_UNDER_CORNER if get_tree().has_group(PlaytestNotes.CORNER) else HOW_AT


func _new_list() -> KeyList:
	var layer: CanvasLayer = CanvasLayer.new()
	var made: KeyList = KeyList.new()
	made.keys = "H  hide this"
	made.position = Vector2(12, 8)
	if OS.get_cmdline_user_args().has("--gk-capture"):
		made.self_modulate = Color.TRANSPARENT  # only the line, which is its child
	layer.add_child(made)
	add_child(layer)
	return made
