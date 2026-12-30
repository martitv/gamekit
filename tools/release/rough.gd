extends SceneTree
## Run by tools/rough.py: what one sees in the game that is still a plain shape (box, ball, tube) in one colour. It opens every scene of the folders
## it is given (`-- <kind>=<folder> ...`) and prints one GK_ROUGH line of JSON for each such thing, then GK_ROUGH_DONE.
## Nothing of the game is named by its class here: this script is compiled before the autoloads are there.

const FLAT: PackedStringArray = ["QuadMesh", "PlaneMesh", "PointMesh", "TextMesh", "RibbonTrailMesh", "TubeTrailMesh"]  ## They carry a picture.
const SETTLES: int = 5  ## Frames until all of a level is there.

var _seen: int = 0


func _initialize() -> void:
	_look.call_deferred()


func _look() -> void:
	for arg: String in OS.get_cmdline_user_args():
		var folder: String = arg.get_slice("=", 1)
		for file: String in DirAccess.get_files_at(folder):
			if file.ends_with(".tscn"):
				await _look_at(folder.path_join(file), arg.get_slice("=", 0))
	print("GK_ROUGH_DONE %d" % _seen)
	quit()


func _look_at(path: String, what: String) -> void:
	var thing: Node = (load(path) as PackedScene).instantiate()
	root.add_child(thing)  # some make their look when they enter the tree
	for i: int in SETTLES if what == "level" else 1:
		await process_frame
	var found: Dictionary[Node, Array] = {}  # what is plain -> its shapes
	_walk(thing, thing, found)
	for owner: Node in found:
		var line: Dictionary = {"kind": what, "scene": path.get_file().get_basename(), "name": _plain_name(owner), "shapes": found[owner].size()}
		if what == "level":
			var at: Vector3 = (found[owner][0] as Node3D).global_position
			line["at"] = [snappedf(at.x, 0.1), snappedf(at.z, 0.1)]
		print("GK_ROUGH " + JSON.stringify(line))
	thing.queue_free()
	await process_frame


func _walk(node: Node, top: Node, found: Dictionary[Node, Array]) -> void:
	_seen += 1
	var shape: MeshInstance3D = node as MeshInstance3D
	if shape != null and _is_plain(shape):
		var owner: Node = _owner_of(shape, top)
		found.get_or_add(owner, []).append(shape)
	for child: Node in node.get_children():
		_walk(child, top, found)


## In one colour, or with no paint at all. What a shader draws, or a painted texture, is not.
func _is_plain(shape: MeshInstance3D) -> bool:
	if not shape.mesh is PrimitiveMesh or shape.mesh.get_class() in FLAT:
		return false
	var paint: Material = shape.get_active_material(0)
	return paint == null or (paint is BaseMaterial3D and (paint as BaseMaterial3D).albedo_texture == null)


## The nearest one above it that somebody gave a name or a script. What stands in the scene by itself is told by its own.
func _owner_of(shape: Node, top: Node) -> Node:
	var node: Node = shape.get_parent() if shape != top else shape
	while node != top and node.get_script() == null and String(node.name).begins_with("@"):
		node = node.get_parent()
	return shape if node == top else node


func _plain_name(node: Node) -> String:
	var made: Script = node.get_script() as Script
	var name: String = String(node.name)
	if name.begins_with("@"):  # @Name@12: Godot made it one of a kind
		if made != null:
			return String(made.get_global_name()) if made.get_global_name() != &"" else made.resource_path.get_file().get_basename()
		name = name.get_slice("@", 1)
	return name.rstrip("0123456789") if name != "MeshInstance3D" else "unnamed"
