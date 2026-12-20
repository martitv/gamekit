# Godot traps

One line per trap. Newest last. Add from `/done`.

- Godot's exit code is not reliable in headless runs. Judge by the log. `gk` does this.
- After you add a `class_name` script, `.tres`, `.tscn` or asset, run `gk import`. Else the new class fails to parse everywhere.
- A runtime error in `_init` of a `--script` run never reaches `quit()`. It hangs until the timeout.
- Loading the running script with `CACHE_MODE_IGNORE` crashes the interpreter ("Internal script error! Opcode").
- Headless renders nothing. `gk capture` runs windowed with the movie writer, so frame timing is exact on any machine.
- Movie-writer captures run at a fixed step. Wall-clock time (`Time.get_ticks_msec`) does not match the recording. Drive demos from `delta`.
- A fresh worktree has no `.godot/` cache. `gk worktree add` copies it. Else run `gk import` first.
- Windows has a 260-character path limit. Keep worktrees on the short sibling path from `gk worktree add`.
- A property read from a `const X = preload(...)` resource (`X.some_value`) is folded at compile time. It does not see later changes, so demo sliders move nothing. Keep the resource in a `var`.
