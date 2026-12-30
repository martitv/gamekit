extends SceneTree
## Loads every project script so parse and type errors land in the log.
## Run through `gk check`; the result line is parsed there.

const SKIP: PackedStringArray = ["res://addons", "res://.godot"]
const SELF: String = "res://tools/check_scripts.gd"


## _initialize, not _init: autoloads are registered by then, so scripts that use them compile.
func _initialize() -> void:
	var scripts: PackedStringArray = _collect("res://")
	var failed: int = 0
	for path: String in scripts:
		var script: GDScript = ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE) as GDScript
		var ok: bool = script != null and script.can_instantiate()
		if not ok:
			failed += 1
			printerr("ERROR: gk check failed to load ", path)
	print("GK_CHECK scripts=%d failed=%d" % [scripts.size(), failed])
	quit(1 if failed > 0 else 0)


func _collect(dir_path: String) -> PackedStringArray:
	var out: PackedStringArray = []
	for skip: String in SKIP:
		if dir_path.begins_with(skip):
			return out
	var dir: DirAccess = DirAccess.open(dir_path)
	if dir == null:
		return out
	for sub: String in dir.get_directories():
		out.append_array(_collect(dir_path.path_join(sub)))
	for file: String in dir.get_files():
		if file.ends_with(".gd") and dir_path.path_join(file) != SELF:
			out.append(dir_path.path_join(file))
	return out
