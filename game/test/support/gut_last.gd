extends GutHookScript
## Runs after the tests (`gk test`). A sound that a last test left playing is let go by the audio thread, which runs in real time;
## the game clock here does not, so Godot could quit first and report "resources still in use at exit".

const AUDIO_THREAD: int = 100  ## Milliseconds; it mixes many times in that.


func run() -> void:
	for i: int in 3:  # the thread stops the sound, the next frame frees it
		await gut.get_tree().process_frame
		OS.delay_msec(AUDIO_THREAD)
	await gut.get_tree().process_frame
