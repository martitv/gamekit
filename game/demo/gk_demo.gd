class_name GkDemo
extends Node3D
## Base class for demo scenes: the place a human judges look and feel.
##
## Gives every demo the same three things:
##   - a fly camera (hold right mouse to look, WASD to move, Q/E down/up, Shift fast; F3 back to the game's view)
##   - variants: named alternatives switched with the digit keys, so you pick instead of describe
##   - a tweak panel: sliders bound to real properties, with Save writing the values back
##
## Captures (`gk capture`) pass user args after `--`:
##   --variant=<name>   start on that variant
##   --off              start with the feature disabled, for OFF/ON comparisons
##   --gk-capture       set by gk; hides the panel and freezes the camera
##
## Keys are letters, digits and F-keys only, so they work on every keyboard layout. They are in the list that H opens (DemoWords), those of
## the variants too; a demo adds its own in `keys()`. On the screen stands only which variant is on, and the sliders if there are any.

signal variant_changed(variant: String)
signal feature_toggled(enabled: bool)

const LOOK_SPEED: float = 0.003
const MOVE_SPEED: float = 6.0
const KEYS: String = "F2  %s on or off\nF3  the game's view\nHold right mouse  look round and fly:\n   WASD, Q down, E up, Shift fast"
const SLIDER_KEYS: String = "F1  the sliders, here or away\nF5  save them"

var words: DemoWords  ## Null until `setup` is done.
var capture_mode: bool = false
var feature_enabled: bool = true
var feature_name: String = "the feature"  ## What F2 switches, for the list of keys. Set it in `setup`.
var current_variant: String = ""

var _camera: Camera3D
var _variants: Dictionary[String, Callable] = {}
var _tweaks: Array[Dictionary] = []
var _panel: PanelContainer
var _rows: VBoxContainer
var _status: Label
var _yaw: float = 0.0
var _pitch: float = 0.0
var _game_view: Dictionary = {}  ## The camera as it was before the person took off; empty while not flying.


func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	capture_mode = args.has("--gk-capture")
	feature_enabled = not args.has("--off")
	_camera = _find_camera(self)
	if _camera != null:
		_yaw = _camera.rotation.y
		_pitch = _camera.rotation.x
	_build_panel()
	setup()
	words = DemoWords.of(self, _all_keys())
	if not capture_mode:
		words.how = how()
	_panel.visible = not capture_mode and not _tweaks.is_empty()
	_load_tweaks()
	var wanted: String = _arg_value(args, "--variant=")
	if wanted == "" and not _variants.is_empty():
		wanted = _variants.keys()[0]
	if wanted != "":
		set_variant(wanted)
	feature_toggled.emit(feature_enabled)


## Override: register variants and tweaks here.
func setup() -> void:
	pass


## Override: its own keys, a line each.
func keys() -> String:
	return ""


## Override: what it shows and what to press, in a line (DemoWords.how).
func how() -> String:
	return ""


func _all_keys() -> String:
	var lines: PackedStringArray = ["This demo:"]
	for i: int in mini(_variants.size(), 9):
		lines.append("%d  %s" % [i + 1, _variants.keys()[i]])
	for more: String in [keys(), KEYS % feature_name, SLIDER_KEYS if not _tweaks.is_empty() else ""] as Array[String]:
		if more != "":
			lines.append(more)
	return "\n".join(lines)


## Register a named alternative. `apply` is called when it is selected.
func add_variant(variant: String, apply: Callable) -> void:
	_variants[variant] = apply


## Bind a slider to `target.property`. Works for float and int properties.
func add_tweak(label: String, target: Object, property: String, min_value: float, max_value: float, step: float = 0.01) -> void:
	var row: HBoxContainer = HBoxContainer.new()
	var name_label: Label = Label.new()
	name_label.text = label
	name_label.custom_minimum_size.x = 120.0
	var slider: HSlider = HSlider.new()
	slider.min_value = min_value
	slider.max_value = max_value
	slider.step = step
	slider.custom_minimum_size.x = 180.0
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var value_label: Label = Label.new()
	value_label.custom_minimum_size.x = 56.0
	row.add_child(name_label)
	row.add_child(slider)
	row.add_child(value_label)
	_rows.add_child(row)
	var entry: Dictionary = {"label": label, "target": target, "property": property, "slider": slider, "value_label": value_label}
	_tweaks.append(entry)
	slider.value = float(target.get(property))
	value_label.text = _format(slider.value, step)
	slider.value_changed.connect(func(v: float) -> void:
		target.set(property, v)
		value_label.text = _format(v, step))


func set_variant(variant: String) -> void:
	if not _variants.has(variant):
		push_warning("GkDemo: unknown variant '%s'" % variant)
		return
	current_variant = variant
	_variants[variant].call()
	_sync_sliders()
	_show_words()
	variant_changed.emit(variant)


func set_feature_enabled(enabled: bool) -> void:
	feature_enabled = enabled
	feature_toggled.emit(enabled)
	_show_words()


## Writes tweaked values back: Resources with a path are saved in place, everything
## else goes to res://demo/tweaks/<scene>.json and is re-applied on the next run.
func save_tweaks() -> void:
	var loose: Dictionary = {}
	var saved: Array[String] = []
	for entry: Dictionary in _tweaks:
		var target: Object = entry["target"]
		var res: Resource = target as Resource
		if res != null and res.resource_path != "" and not res.resource_path.contains("::"):
			if not saved.has(res.resource_path):
				ResourceSaver.save(res)
				saved.append(res.resource_path)
		else:
			loose[entry["label"]] = target.get(entry["property"])
	if not loose.is_empty():
		var file: FileAccess = FileAccess.open(_tweak_path(), FileAccess.WRITE)
		if file != null:
			file.store_string(JSON.stringify(loose, "\t"))
			saved.append(_tweak_path())
	_status.text = "saved: " + ", ".join(saved)
	print("GkDemo saved tweaks: ", saved)


## Before the UI, or a HUD over the whole screen swallows the mouse.
func _input(event: InputEvent) -> void:
	if capture_mode:
		return
	var motion: InputEventMouseMotion = event as InputEventMouseMotion
	if motion != null and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and _camera != null:
		take_off()
		_yaw -= motion.relative.x * LOOK_SPEED
		_pitch = clampf(_pitch - motion.relative.y * LOOK_SPEED, -1.5, 1.5)
		_camera.rotation = Vector3(_pitch, _yaw, 0.0)


func _unhandled_input(event: InputEvent) -> void:
	if capture_mode:
		return
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	if key.keycode >= KEY_1 and key.keycode <= KEY_9:
		var index: int = key.keycode - KEY_1
		if index < _variants.size():
			set_variant(_variants.keys()[index])
	elif key.keycode == KEY_F1:
		_panel.visible = not _panel.visible and not _tweaks.is_empty()
	elif key.keycode == KEY_F2:
		set_feature_enabled(not feature_enabled)
	elif key.keycode == KEY_F3:
		land()
	elif key.keycode == KEY_F5:
		save_tweaks()


func _process(delta: float) -> void:
	if capture_mode or _camera == null or not Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		return
	take_off()
	var move: Vector3 = Vector3.ZERO
	if Input.is_physical_key_pressed(KEY_W):
		move.z -= 1.0
	if Input.is_physical_key_pressed(KEY_S):
		move.z += 1.0
	if Input.is_physical_key_pressed(KEY_A):
		move.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D):
		move.x += 1.0
	if Input.is_physical_key_pressed(KEY_E):
		move.y += 1.0
	if Input.is_physical_key_pressed(KEY_Q):
		move.y -= 1.0
	var speed: float = MOVE_SPEED * (3.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 1.0)
	_camera.translate(move.normalized() * speed * delta)


## Takes the camera from its own script, which would pull it back to its target. A flat (orthographic) camera gets
## depth, framed the same at the distance of what it looks at; without depth, flying forward shows nothing.
func take_off() -> void:
	if not _game_view.is_empty():
		return
	_game_view = {"transform": _camera.global_transform, "projection": _camera.projection, "fov": _camera.fov,
			"physics": _camera.is_physics_processing(), "process": _camera.is_processing()}
	_camera.set_physics_process(false)
	_camera.set_process(false)
	_yaw = _camera.rotation.y
	_pitch = _camera.rotation.x
	if _camera.projection == Camera3D.PROJECTION_ORTHOGONAL:
		var away: Variant = _camera.get("distance")
		_camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		_camera.fov = rad_to_deg(2.0 * atan(_camera.size * 0.5 / (float(away) if away != null else 30.0)))


## Back to the view the game has.
func land() -> void:
	if _game_view.is_empty():
		return
	_camera.projection = _game_view["projection"]
	_camera.fov = _game_view["fov"]
	_camera.global_transform = _game_view["transform"]
	_camera.set_physics_process(_game_view["physics"])
	_camera.set_process(_game_view["process"])
	_game_view = {}


func _build_panel() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	_panel = PanelContainer.new()
	layer.add_child(_panel)
	_panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 12)
	_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_panel.offset_top = 56.0  # under the buttons of a playtest
	var margin: MarginContainer = MarginContainer.new()
	for side: String in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
		margin.add_theme_constant_override(side, 10)
	_panel.add_child(margin)
	_rows = VBoxContainer.new()
	margin.add_child(_rows)
	var save: Button = Button.new()
	save.text = "Save tweaks (F5)"
	save.pressed.connect(save_tweaks)
	_rows.add_child(save)
	_status = Label.new()
	_status.modulate = Color(0.6, 1.0, 0.6)
	_rows.add_child(_status)


## Not in a capture, which has nothing but the picture.
func _show_words() -> void:
	if words != null and not capture_mode:
		words.line = current_variant + ("" if feature_enabled else "   feature off")


func _sync_sliders() -> void:
	for entry: Dictionary in _tweaks:
		var slider: HSlider = entry["slider"]
		var target: Object = entry["target"]
		slider.set_value_no_signal(float(target.get(entry["property"])))
		var value_label: Label = entry["value_label"]
		value_label.text = _format(slider.value, slider.step)


func _load_tweaks() -> void:
	if not FileAccess.file_exists(_tweak_path()):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(_tweak_path()))
	if not (parsed is Dictionary):
		return
	var values: Dictionary = parsed
	for entry: Dictionary in _tweaks:
		if values.has(entry["label"]):
			var target: Object = entry["target"]
			target.set(entry["property"], values[entry["label"]])
	_sync_sliders()


func _tweak_path() -> String:
	return "res://demo/tweaks/%s.json" % scene_file_path.get_file().get_basename()


func _find_camera(node: Node) -> Camera3D:
	for child: Node in node.get_children():
		var camera: Camera3D = child as Camera3D
		if camera != null:
			return camera
		var nested: Camera3D = _find_camera(child)
		if nested != null:
			return nested
	return null


static func _arg_value(args: PackedStringArray, prefix: String) -> String:
	for arg: String in args:
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return ""


static func _format(value: float, step: float) -> String:
	return ("%d" % int(value)) if step >= 1.0 else ("%.2f" % value)
