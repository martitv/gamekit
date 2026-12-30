class_name Pause
## The one owner of `SceneTree.paused`: the world stands still as long as somebody holds it, so nobody lets go of what another one holds.
## Only for who plays alone: in a game with others hold() must do nothing.

static var _holders: Array[Node] = []


static func hold(by: Node) -> void:
	_drop(by)
	_holders.append(by)
	by.get_tree().paused = true


## Call it while `by` is still in the tree.
static func release(by: Node) -> void:
	if not _holders.has(by):
		return
	_drop(by)
	by.get_tree().paused = not _holders.is_empty()


static func _drop(by: Node) -> void:
	_holders = _holders.filter(func(one: Variant) -> bool: return is_instance_valid(one) and not is_same(one, by))
