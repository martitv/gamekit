extends ColorRect
## For checking that a playtest's film and sound stay together: a white flash and a click that start at the same frame, every 2 s.
## `gk playtest test/support/playtest_sync.tscn --no-mic --seconds 60`, then compare the flashes and clicks in playtest.mp4.

const EVERY: float = 2.0
const RATE: int = 48000

var _player: AudioStreamPlayer
var _left: float = EVERY


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	color = Color.BLACK
	var click: AudioStreamWAV = AudioStreamWAV.new()
	click.mix_rate = RATE
	click.format = AudioStreamWAV.FORMAT_16_BITS
	var data: PackedByteArray = PackedByteArray()
	data.resize(RATE / 50 * 2)  # 20 ms of a loud square wave
	for i: int in RATE / 50:
		data.encode_s16(i * 2, 20000 if (i / 24) % 2 == 0 else -20000)
	click.data = data
	_player = AudioStreamPlayer.new()
	_player.stream = click
	add_child(_player)


func _process(delta: float) -> void:
	_left -= delta
	color = Color.WHITE if _left > EVERY - 0.1 else Color.BLACK  # 0.1 s: the film takes 30 pictures a second
	if _left <= 0.0:
		_left += EVERY
		color = Color.WHITE
		_player.play()
