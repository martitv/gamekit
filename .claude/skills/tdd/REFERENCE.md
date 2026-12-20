# GUT in this repo

API (asserts, lifecycle, doubles, signals, await): https://gut.readthedocs.io. GUT 9.x for Godot 4.

## Repo specifics

- Config: `game/.gutconfig.json`. It scans `test/unit` and `test/integration`, prefix `test_`.
- Run: `uv run tools/gk.py test [test/unit/test_<name>.gd]`. Log: `.gk/logs/test.log`.

## Gotchas

- `autofree` and `add_child_autofree` free after each test. Do not use them in `before_all`. Free `before_all` objects in `after_all`.
- Call `watch_signals(obj)` before signal asserts. `wait_for_signal` calls it for you.
- `assert_eq` on arrays and dictionaries compares by value. Use `assert_same` for reference equality.
- `assert_setget` does not exist in Godot 4. Use `assert_property` or `assert_set_property`.
- Each inner test class must `extends GutTest`.
