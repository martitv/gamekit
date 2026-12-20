# Godot conventions

## Code

- Typed GDScript everywhere. An untyped declaration is an error (`var x: int`, `func f() -> void`).
- A component owns one concern. It talks to others through signals. It does not reach into siblings.
- State machine: `enum State`, one `_transition(to)`, enter and exit handlers.
- Tunables: `Resource` scripts saved as `.tres`, not constants in scene scripts. The demo tweak panel saves to them.
- Code terms match `design/ubiquitous-language.md`. Tests: `/tdd`.

## Scenes

- Small, composed scenes. One scene per thing a person edits alone.
- One ticket edits a given `.tscn` at a time. List scenes under Touches.
- `project.godot` changes (autoloads, input map, layers): announce in the ticket, one small commit.
- Input: letters, digits, F-keys, arrows, space, enter, mouse. No punctuation keys.
- Runtime assets: `game/assets/<kind>/`, source and licence in `game/assets/CREDITS.md`. The pre-commit hook blocks files over 15 MB.
