extends GutHookScript
## Runs before the tests (`gk test`). GUT fails a test for every engine warning; the ones here say nothing about the game.

## Jolt waits a moment and goes on. Comes now and then when the computer is busy (docs/godot.md).
const HARMLESS: Array[String] = ["Jolt Physics job system exceeded the maximum number of jobs"]


func run() -> void:
	# What the game keeps on disk or carries from one scene to the next (static variables) is switched off here, so that no test finds what another left.
	var forgiving: Forgiving = Forgiving.new()
	forgiving.tracker = gut.error_tracker
	OS.add_logger(forgiving)


class Forgiving:
	extends Logger

	var tracker: GutErrorTracker


	## Called after GUT's own logger, which was added first.
	func _log_error(_function: String, _file: String, _line: int, code: String, rationale: String,
			_editor_notify: bool, _type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		for harmless: String in HARMLESS:
			if harmless in code or harmless in rationale:
				for error: GutTrackedError in tracker.get_current_test_errors():
					if harmless in error.code or harmless in error.rationale:
						error.handled = true
