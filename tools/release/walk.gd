extends Node
## Plays a release build once it is made (tools/release.py puts this in with an override.cfg beside the program), so that nobody downloads one that does
## not start. As it stands it only waits for the first picture and lets the first scene run for a while. MAKE IT PLAY YOUR GAME in `_play`: press start,
## walk the level to its end, with a hero that cannot die. It is about whether the build works, not about the fight.
## What it prints is judged: `[walk] FAIL <what>` stops the release, and so does a walk without `[walk] ended`.
## Pictures go beside the program as shot_*.png. Name classes of the game only through load() or a node: this script is not part of the build.

const GIVE_UP: float = 240.0  ## Seconds.
const WATCH: float = 8.0

var _memory: float = 0.0  ## Bytes of textures, the most there were.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().create_timer(GIVE_UP, true).timeout.connect(_give_up)
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	print("[walk] first frame at %d ms" % Time.get_ticks_msec())
	await shoot("start")
	await _play()
	print("[walk] most texture memory: %.0f MB" % (_memory / 1e6))
	await shoot("end")
	print("[walk] ended")
	get_tree().quit()


func _play() -> void:
	if get_tree().current_scene == null:
		print("[walk] FAIL it opens on no scene")
	await get_tree().create_timer(WATCH, true).timeout


func _process(_delta: float) -> void:
	_memory = maxf(_memory, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED))


func _give_up() -> void:
	print("[walk] FAIL it did not get to its end in %.0f s" % GIVE_UP)
	await shoot("stuck")
	get_tree().quit()


func shoot(what: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OS.get_executable_path().get_base_dir().path_join("shot_%s.png" % what))
