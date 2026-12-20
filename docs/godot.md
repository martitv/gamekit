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
- An inner `class Foo` in any script stops parsing once a global `class_name Foo` exists ("hides a global script class"); the demo that owned the inner class is what breaks.
- `sheet.png` from `gk capture` is tiled from evenly spaced frames and stops short of the end; the last moments of a capture are only in `stills/`.
- A playing `AudioStreamPlayer` is cut off when its node leaves the tree, and `reparent()` leaves the tree: play after the reparent.
- A node is still in the tree and in its groups after `queue_free()` until the frame ends; `remove_child()` first when its replacement must not see it (a restarted scene's enemies kept stopping Arrows).
- Input events are not delivered to paused nodes, so a button released during a tree pause is never seen; poll `Input.is_action_pressed` afterwards for anything held.
- The `.godot/` cache `gk worktree add` copies can be stale (class names pointing at moved scripts, "hides a global script class"); run `gk import` before trusting the first check or test in a new worktree.
- A mesh or material saved as a sub-resource of a scene is shared by every instance of that scene; resizing or recolouring it per instance changes them all. Make it in code, or mark it local to scene.
- `get_tree().paused` is one flag: two nodes that each set and clear it release each other's pause (the hit pause ending unpaused a game the player had paused). Give it one owner that asks the others.
