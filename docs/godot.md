# Godot traps

One line per trap that cost someone time. Newest last. Add to it from `/done`.

- Godot's exit code is unreliable in headless runs; judge by the log. `gk` does this for you.
- After adding a `class_name` script, `.tres`, `.tscn` or asset, run `gk import` or the new class fails to parse everywhere.
- A script with a runtime error in `_init` of a `--script` run never reaches `quit()` and hangs until the timeout.
- Loading the currently running script with `CACHE_MODE_IGNORE` crashes the interpreter ("Internal script error! Opcode").
- Headless mode renders nothing; `gk capture` runs windowed with Godot's movie writer, so frame timing is exact regardless of machine speed.
- Movie-writer captures run at a fixed step: anything driven by wall-clock time (`Time.get_ticks_msec`) will not match what is recorded. Drive demos from `delta`.
- A fresh worktree has no `.godot/` cache; `gk worktree add` copies it, otherwise run `gk import` first.
- Windows has a 260-character path limit; keep worktrees on the short sibling path `gk worktree add` uses.
- A property read off a `const X = preload(...)` resource (`X.some_value`) is folded when the script compiles and never sees later changes (demo sliders then move nothing). Hold the resource in a `var` instead.
