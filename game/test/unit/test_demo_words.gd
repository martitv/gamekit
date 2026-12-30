extends GutTest
## A demo writes nothing over the picture but one short line. Its keys are in the list that H opens, and DemoWords puts them there.
## The keys of a test must not cover what is tested.

const FOLDER: String = "res://demo/"
const READS_KEYS: String = "event as InputEventKey"
## What puts text on the screen.
const TEXT: Array[String] = ["Label.new(", "RichTextLabel.new(", "PlainUi.text(", "draw_string(", "Label3D.new("]
## May make text of its own -> why, and how often.
const MAY: Dictionary[String, Array] = {"gk_demo.gd": ["names and values of the sliders, and what was saved", 3]}
const NO_HOW: Array[String] = ["gk_demo.gd"]  ## Does not say what to press: no demo of its own.


func after_each() -> void:
	KeyList.unfolded = false


func _source(file: String) -> String:
	return FileAccess.get_file_as_string(FOLDER + file)


func _demos() -> Array[String]:
	var files: Array[String] = []
	for file: String in DirAccess.get_files_at(FOLDER):
		if file.ends_with(".gd") and file != "demo_words.gd":
			files.append(file)
	return files


func test_no_demo_writes_on_the_screen_by_itself() -> void:
	assert_gt(_demos().size(), 1)
	for file: String in _demos():
		var source: String = _source(file)
		var count: int = 0
		for how: String in TEXT:
			count += source.count(how)
		var may: int = MAY[file][1] if MAY.has(file) else 0
		assert_eq(count, may, "%s: keys and words go through DemoWords.of(self, KEYS) and its line" % file)
		assert_false(source.contains("add_keys"), "%s: DemoWords.of(self, KEYS) instead" % file)


func test_a_demo_with_keys_lists_them() -> void:
	for file: String in _demos():
		var source: String = _source(file)
		if source.contains(READS_KEYS):
			var lists: String = "func keys()" if source.begins_with("extends GkDemo") else "DemoWords.of(self, "
			assert_string_contains(source, lists)


func test_a_demo_with_keys_says_on_the_screen_what_to_press() -> void:
	for file: String in _demos():
		var source: String = _source(file)
		if source.contains(READS_KEYS) and not NO_HOW.has(file):
			assert_true(source.contains(".how = ") or source.contains("func how()"), "%s: DemoWords.how, or how() in a GkDemo" % file)
	pass_test("also with no such demo yet")


## One key does one thing (CLAUDE.md 11).
func test_no_demo_takes_a_key_of_the_game() -> void:
	var taken: Dictionary[String, StringName] = {"H": &"key_list"}
	for action: StringName in InputMap.get_actions():
		for event: InputEvent in InputMap.action_get_events(action):
			var key: InputEventKey = event as InputEventKey
			if key != null and key.physical_keycode >= KEY_A and key.physical_keycode <= KEY_Z:
				taken[OS.get_keycode_string(key.physical_keycode)] = action
	var arm: RegEx = RegEx.create_from_string("(?m)^\\t+(?:KEY_\\w+, )*KEY_([A-Z])(?:, KEY_\\w+)*:|keycode == KEY_([A-Z])\\b")
	for file: String in _demos():
		for found: RegExMatch in arm.search_all(_source(file)):
			var letter: String = found.get_string(1) + found.get_string(2)
			assert_false(taken.has(letter), "%s takes %s, which is %s in the game" % [file, letter, taken.get(letter, &"")])
	pass_test("also with no such demo yet")


func _lists() -> Array[Node]:
	return get_tree().get_nodes_in_group(KeyList.GROUP)


func test_a_demo_without_a_list_gets_the_list() -> void:
	var demo: Node = Node.new()
	add_child_autofree(demo)
	var words: DemoWords = DemoWords.of(demo, "T  the next door")
	await wait_process_frames(2)
	assert_eq(_lists().size(), 1)
	assert_false(words.list.text.contains("the next door"), "folded")
	KeyList.unfolded = true
	words.line = "way B"
	assert_string_contains(words.list.text, "T  the next door")


func test_the_list_of_the_level_is_used_even_if_it_comes_later() -> void:
	var scene: Node = Node.new()
	var demo: Node = Node.new()
	scene.add_child(demo)
	add_child_autofree(scene)
	var words: DemoWords = DemoWords.of(demo, "T  the next door")
	var own: KeyList = KeyList.new()
	own.keys = "H  hide this\n\nWASD  move"
	scene.add_child(own)
	await wait_process_frames(2)
	assert_eq(_lists().size(), 1)
	assert_eq(words.list, own)
	assert_eq(own.keys, "H  hide this\n\nT  the next door\n\nWASD  move", "the demo's come first")


func test_what_it_says_is_one_line_also_from_two() -> void:
	var demo: Node = Node.new()
	add_child_autofree(demo)
	var one: DemoWords = DemoWords.of(demo)
	var other: DemoWords = DemoWords.of(demo)
	one.line = "way B\nand more"
	other.line = "slow way 2"
	await wait_process_frames(2)
	assert_eq(one.list.said(), "way B and more   slow way 2")
	one.line = ""
	assert_eq(one.list.said(), "slow way 2")


func test_the_scaffold_lists_its_variants() -> void:
	var demo: GkDemo = (load("res://demo/demo_example.tscn") as PackedScene).instantiate() as GkDemo
	add_child_autofree(demo)
	await wait_process_frames(2)
	assert_string_contains(demo.words.list.keys, "2  cold")
	demo.set_variant("cold")
	assert_eq(demo.words.list.said(), "cold")


func test_how_it_goes_stands_on_the_screen_without_the_list() -> void:
	var demo: Node = Node.new()
	add_child_autofree(demo)
	var words: DemoWords = DemoWords.of(demo, "T  the next door")
	words.how = "1 DOOR. E opens it"
	await wait_process_frames(3)
	var seen: Array[Node] = words.find_children("*", "Label", true, false).filter(
			func(label: Node) -> bool: return (label as Label).text == words.how and (label as Label).is_visible_in_tree())
	assert_eq(seen.size(), 1)
	words.how = "2 GATE"
	assert_eq((seen[0] as Label).text, "2 GATE")


func test_what_to_press_goes_while_the_list_is_open() -> void:
	var demo: Node = Node.new()
	add_child_autofree(demo)
	var words: DemoWords = DemoWords.of(demo)
	words.how = "DOOR. E opens it"
	await wait_process_frames(3)
	var label: Label = words._how
	assert_true(label.visible)
	KeyList.unfolded = true
	await wait_process_frames(2)
	assert_false(label.visible)


func test_what_to_press_is_not_behind_the_buttons_of_a_playtest() -> void:
	var demo: Node = add_child_autofree(Node.new())
	var words: DemoWords = DemoWords.of(demo)
	words.how = "DOOR. E opens it"
	await wait_process_frames(3)
	assert_almost_eq(words._how.position.y, DemoWords.HOW_AT, 0.5)
	var playtest: Node = add_child_autofree((load("res://scripts/debug/playtest.gd") as GDScript).new() as Node)
	playtest.call(&"_build_corner")
	await wait_process_frames(3)
	var corner: Control = get_tree().get_first_node_in_group(PlaytestNotes.CORNER) as Control
	assert_not_null(corner)
	assert_false(words._how.get_global_rect().intersects(corner.get_global_rect()))
