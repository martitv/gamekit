class_name ScratchFolder
## A folder of its own in user:// for one test, which all worktrees share: nobody else writes there, and drop() takes it away again.


static func make(what: String) -> String:
	return "user://%s_%d" % [what, randi()]


static func drop(dir: String) -> void:
	for sub: String in DirAccess.get_directories_at(dir):
		drop(dir.path_join(sub))
	for file: String in DirAccess.get_files_at(dir):
		DirAccess.remove_absolute(dir.path_join(file))
	DirAccess.remove_absolute(dir)
