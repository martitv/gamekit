extends GkDemo
## Example demo: copy this pair (.gd + .tscn) for a new feature.
## Shows variants, tweaks bound to a saved Resource, and the feature toggle.

var _settings: ExampleSettings = preload("res://demo/example_settings.tres")

@onready var _subject: MeshInstance3D = $Subject

var _time: float = 0.0
var _material: StandardMaterial3D = StandardMaterial3D.new()


func setup() -> void:
	_subject.material_override = _material
	add_variant("warm", func() -> void: _material.albedo_color = Color(0.95, 0.55, 0.2))
	add_variant("cold", func() -> void: _material.albedo_color = Color(0.25, 0.6, 0.95))
	add_tweak("spin speed", _settings, "spin_speed", 0.0, 8.0)
	add_tweak("bob height", _settings, "bob_height", 0.0, 1.5)
	add_tweak("size", _settings, "size", 0.2, 3.0)
	feature_toggled.connect(func(enabled: bool) -> void: _subject.visible = enabled)


func _physics_process(delta: float) -> void:
	_time += delta
	_subject.rotation.y = _time * _settings.spin_speed
	_subject.position.y = 1.0 + sin(_time * 2.0) * _settings.bob_height
	_subject.scale = Vector3.ONE * _settings.size


func how() -> String:
	return "EXAMPLE.     1, 2: warm or cold     F2: the thing, on or off     Sliders on the right, F5 saves them"
