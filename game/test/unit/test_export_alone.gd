extends GutTest
## A download has no demos and no tests (`exclude_filter` in export_presets.cfg). What the game itself loads may name nothing out of them:
## in the project it works, in the download the script does not load.

const LEFT_OUT: Array[String] = ["res://demo", "res://test"]
const NOT_THE_GAME: Array[String] = ["res://demo", "res://test", "res://addons", "res://tools", "res://.godot"]
## Names such a path on purpose -> why.
const MAY: Dictionary[String, String] = {
	"res://scripts/debug/playtest.gd": "made-up key presses, only with --gk-playtest-drive"}


func test_the_game_names_no_class_of_a_demo_or_a_test() -> void:
	var theirs: Dictionary[String, String] = {}
	for entry: Dictionary in ProjectSettings.get_global_class_list():
		if LEFT_OUT.any(func(folder: String) -> bool: return (entry.path as String).begins_with(folder + "/")):
			theirs[entry["class"] as String] = entry.path as String
	assert_true(theirs.has("DemoWords"), "The classes of the demos are found")
	var word: RegEx = RegEx.create_from_string("\\b[A-Z]\\w*\\b")
	var seen: int = 0
	for path: String in _files("res://", [".gd"]):
		seen += 1
		for text: String in _code(path):
			for found: RegExMatch in word.search_all(text):
				assert_false(theirs.has(found.get_string()), "%s names %s, which no download has: %s" % [path, found.get_string(), text.strip_edges()])
	assert_gt(seen, 3, "The scripts of the game are found")


func test_the_game_loads_no_file_of_a_demo_or_a_test() -> void:
	for path: String in _files("res://", [".gd", ".tscn", ".tres", ".gdshader"]):
		if MAY.has(path):
			continue
		for text: String in _code(path):
			for folder: String in LEFT_OUT:
				assert_false(text.contains(folder + "/"), "%s: %s" % [path, text.strip_edges().left(160)])


## The lines without what is a comment or in quotes; a path stays.
func _code(path: String) -> PackedStringArray:
	var out: PackedStringArray = []
	var words: RegEx = RegEx.create_from_string("\"(?!res://)[^\"]*\"")
	for text: String in FileAccess.get_file_as_string(path).split("\n"):
		var bare: String = words.sub(text, "\"\"", true)
		out.append(bare.get_slice("#", 0) if path.ends_with(".gd") else bare)
	return out


func _files(folder: String, ends: Array[String]) -> PackedStringArray:
	var out: PackedStringArray = []
	for name: String in DirAccess.get_files_at(folder):
		if ends.any(func(end: String) -> bool: return name.ends_with(end)):
			out.append(folder.path_join(name))
	for name: String in DirAccess.get_directories_at(folder):
		var path: String = folder.path_join(name)
		if path not in NOT_THE_GAME:
			out.append_array(_files(path, ends))
	return out
