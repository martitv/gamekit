extends SceneTree
## Run by tools/release.py in an empty project: what is in a pck, as Godot itself sees it, the engine's own licences, and each file
## as it can be read: Godot packs scripts and scenes compressed, where a search finds nothing.
## `-- <pck> <file list to write> <licence text to write> <folder for the readable files>`

const SCRIPT_HEAD: int = 12  ## "GDSC", version, size once unpacked.
const MOST: int = 1 << 28  ## Bytes. More than any file of ours is.

var _readable: String


func _initialize() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if not ProjectSettings.load_resource_pack(args[0]):
		printerr("ERROR: cannot open ", args[0])
		quit(1)
		return
	_readable = args[3]
	var list: FileAccess = FileAccess.open(args[1], FileAccess.WRITE)
	_walk("res://", list)
	list.close()
	var text: FileAccess = FileAccess.open(args[2], FileAccess.WRITE)
	text.store_string("This game is made with Godot Engine.\n\n%s\n\nParts of Godot Engine made by others\n\n" % Engine.get_license_text())
	for part: Dictionary in Engine.get_copyright_info():
		text.store_string("%s\n" % part["name"])
		for piece: Dictionary in part["parts"]:
			for owner: String in piece["copyright"]:
				text.store_string("    (c) %s\n" % owner)
			text.store_string("    Licence: %s\n" % piece["license"])
		text.store_string("\n")
	var licences: Dictionary = Engine.get_license_info()
	for id: String in licences:
		text.store_string("---- %s ----\n\n%s\n\n" % [id, licences[id]])
	text.close()
	quit()


func _walk(folder: String, list: FileAccess) -> void:
	var dir: DirAccess = DirAccess.open(folder)
	dir.include_hidden = true
	for file: String in dir.get_files():
		var path: String = folder.path_join(file)
		list.store_line(path.trim_prefix("res://"))
		var to: String = _readable.path_join(path.trim_prefix("res://"))
		DirAccess.make_dir_recursive_absolute(to.get_base_dir())
		FileAccess.open(to, FileAccess.WRITE).store_buffer(_unpacked(path, FileAccess.get_file_as_bytes(path)))
	for sub: String in dir.get_directories():
		_walk(folder.path_join(sub), list)


func _unpacked(path: String, data: PackedByteArray) -> PackedByteArray:
	var out: PackedByteArray = data
	match data.slice(0, 4).get_string_from_ascii():
		"GDSC":
			var size: int = data.decode_u32(8)
			if size > 0:
				out = data.slice(SCRIPT_HEAD).decompress(size, FileAccess.COMPRESSION_ZSTD)
		"RSCC":
			out = _blocks(data)
	if out.is_empty() and not data.is_empty():
		printerr("ERROR: cannot unpack ", path)
	return out


## A compressed resource: "RSCC", mode, block size, whole size, the size of each block, the blocks.
func _blocks(data: PackedByteArray) -> PackedByteArray:
	var mode: int = data.decode_u32(4)
	var block: int = data.decode_u32(8)
	var whole: int = data.decode_u32(12)
	var out: PackedByteArray = []
	if block <= 0 or whole > MOST:
		return out
	var count: int = whole / block + 1
	var at: int = 16 + count * 4
	for i: int in count:
		var size: int = data.decode_u32(16 + i * 4)
		var wanted: int = block if i < count - 1 else whole % block
		if wanted > 0:
			var piece: PackedByteArray = data.slice(at, at + size).decompress(wanted, mode)
			if piece.size() != wanted:
				return []
			out.append_array(piece)
		at += size
	return out
