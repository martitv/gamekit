extends GutTest
## Smoke test for the demo scaffold: the pattern every demo scene relies on.

const SCENE: PackedScene = preload("res://demo/demo_example.tscn")

var _demo: GkDemo


func before_each() -> void:
	_demo = SCENE.instantiate() as GkDemo
	add_child_autofree(_demo)


func test_starts_on_first_variant() -> void:
	assert_eq(_demo.current_variant, "warm")


func test_switching_variant_emits_and_updates() -> void:
	watch_signals(_demo)
	_demo.set_variant("cold")
	assert_eq(_demo.current_variant, "cold")
	assert_signal_emitted_with_parameters(_demo, "variant_changed", ["cold"])


func test_feature_toggle_hides_subject() -> void:
	_demo.set_feature_enabled(false)
	var subject: MeshInstance3D = _demo.get_node("Subject") as MeshInstance3D
	assert_false(subject.visible)
