# Godot conventions

## Code

- Typed GDScript everywhere. An untyped declaration is an error (`var x: int`, `func f() -> void`).
- A component owns one concern. It talks to others through signals. It does not reach into siblings.
- State machine: `enum State`, one `_transition(to)`, enter and exit handlers.
- Tunables: `Resource` scripts saved as `.tres`, not constants in scene scripts. The demo tweak panel saves to them.
- Code terms match `design/ubiquitous-language.md`.

## Scenes

- Small, composed scenes. One scene per thing a person edits alone.
- One ticket edits a given `.tscn` at a time. List scenes under Touches.
- `project.godot` changes (autoloads, input map, layers): announce in the ticket, one small commit.
- Input: letters, digits, F-keys, arrows, space, enter, mouse. No punctuation keys.
- Runtime assets: `game/assets/<kind>/`, source and licence in `game/assets/CREDITS.md`. The pre-commit hook blocks files over 15 MB.

## Tests (GUT 9)

- `game/test/unit/test_<script>.gd` or `game/test/integration/`, `extends GutTest`, functions `test_<behaviour>`, a message on each assert. Add to an existing file, never overwrite one.
- A small test scene of your own for each kind of thing (a floor, a player, an event log) in `game/test/support/`, used by all its tests. Do not build a second one.
- Load the `.tscn` and `add_child_autofree` it; plain script: `autofree(MyClass.new())`. Not in `before_all`: free those in `after_all`.
- GUT fails a test on any engine error or warning during it, also from setup that has nothing to do with it.
- `watch_signals(obj)` before signal asserts. `assert_eq` compares arrays and dictionaries by value, `assert_same` by reference. `assert_setget` is gone: `assert_property`.
- Each inner test class must `extends GutTest`.
- **The smallest thing that can show the bug.** A rule or a number: call the function, or read the data file. One thing acting on another: the small test scene. A whole level only for what depends on that place.
- Tests that only look, or put back what they move, share one scene: `before_all`, `free()` in `after_all`. One that breaks, opens or kills something gets its own.
- `wait_until` what should happen, with a limit. A fixed wait only to show that something does **not** happen.
- What a scene loads with `load()` while it runs is read from the disk again for each test once the scene is gone: keep it in a static variable of a helper.
- Before you delete a test: break the code, and see the one that stays turn red.
- Never change a test to get green unless the test itself was wrong; then say so.
