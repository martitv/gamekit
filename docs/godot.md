# Godot traps

One line per trap, each met while building a real game with this kit on Godot 4.8. Newest last within a group. Add from `/done`.

## Running, importing, checking

- Godot's exit code is not reliable in headless runs. Judge by the log. `gk` does this.
- After you add a `class_name` script, `.tres`, `.tscn` or asset, run `gk import`. Else the new class fails to parse everywhere. So does a `git pull` that brings one: `gk run` and `gk playtest` look for that and import first (`tools/stale.py`), the other commands do not.
- A runtime error in `_init` of a `--script` run never reaches `quit()`. It hangs until the timeout.
- Loading the running script with `CACHE_MODE_IGNORE` crashes the interpreter ("Internal script error! Opcode").
- Autoload names do not compile in a `-s` SceneTree script's `_init`; `game/tools/check_scripts.gd` loads scripts in `_initialize()`, after autoloads exist.
- A fresh worktree has no `.godot/` cache. `gk worktree add` copies it, and the copy can be stale ("hides a global script class"): run `gk import` before you trust the first check or test.
- Windows has a 260-character path limit. Keep worktrees on the short sibling path from `gk worktree add`.
- `gk run` comes back at once: two of them in a row run side by side and write one log. Wait for the last line of `.gk/logs/run.log`.
- An open Godot editor writes its own copy of a `.tscn` back when it saves, over your edit on disk. After you edit a scene it shows, it has to be reloaded there; read the file again before the next edit.
- After a pull that deletes a picture the first import says "Unrecognized UID" for every model that named it, and the next is clean. `gk import` runs the second one itself.
- **Reference ledgers use the section slug without its number prefix**: `gk ref add combat ...` for `design/sections/01-combat.md`, else the GDD page does not show them.

## Captures and measuring

- Headless renders nothing. `gk capture` runs windowed with the movie writer, at a fixed step: wall-clock time (`Time.get_ticks_msec`) does not match the recording. Drive demos from `delta`.
- `sheet.png` is tiled from evenly spaced frames and stops short of the end; the last moments of a capture are only in `stills/`.
- A sound still playing when a capture ends leaks its playback ("N resources still in use at exit", capture FAIL): end it after the sounds. A sound played on process frame N is heard from movie frame N+1, 10 to 50 ms in.
- `--size 1920x1080` still records at the project's window size. For a larger capture put `window/size/window_width_override` and `window_height_override` in a `game/override.cfg` for that run only, and delete it after.
- `RenderingServer.frame_post_draw` never comes headless: a script that awaits it hangs there in every test. Await `process_frame` where the game itself waits.
- Measure graphics cost in a live window with vsync off, with the thing on and off in turn within one run. In a capture the card runs at low clocks and the numbers mean nothing. `gk run --gpu 1` uses the second card; one built into the processor is about as weak as it gets. Measure before you make a shader cheaper: the slow part is often another one.
- `gfxcapture=hwnd=<window>` (ffmpeg) records one window; `window_title` can match another Godot window of the same name. The game writes its own handle (`DisplayServer.window_get_native_handle`) for the tools.
- ffmpeg `-copyts` shortens an `-ss`/`-t` cut of raw input (f32le) by the seek: cut raw sound in a call of its own. Input `-ss` on a film whose timestamps do not start at 0 counts from its start unless `-seek_timestamp 1`.

## GDScript

- A property read from a `const X = preload(...)` resource (`X.some_value`) is folded at compile time. It does not see later changes, so demo sliders move nothing. Keep the resource in a `var`.
- A `preload` of a scene in a script that the scene itself needs, through any chain of classes, fails as "Failed loading resource: ...tscn" on import. Naming the class is enough. Put shared constants in a class without preloads.
- An inner `class Foo` in any script stops parsing once a global `class_name Foo` exists ("hides a global script class").
- **`a if x else b` between two array literals gives an untyped array.** Assigned to a typed variable it is a runtime error that `gk check` does not see. `a if x else [] as Array[StringName]` casts only the empty branch. Start with one literal and `append`, or `clear()` and `assign()`.
- `_set` and `_get` are Object's: a static helper with that name fails to compile. `enum Side` clashes with Godot's global `Side`.
- `get_meta(name, null)` still logs an error when the meta is missing: null counts as "no default". Ask `has_meta` first.
- `!=` between a Vector3 and an Object is a runtime error: in a payload without types check which event it is first, or use `is_same()`.
- `Invalid type in function ... previously freed`: a freed object handed to a typed argument is refused before the first line, so `is_instance_valid` inside comes too late. Take a `Variant`, or ask before the call.
- `Lambda capture at index 0 was freed`: a lambda on a `SceneTree` timer outlives the scene, and `is_instance_valid` inside it comes too late. In tests it then fails whatever test runs next in that process. Bind an instance id to a static func.
- Time left counted down with `-= delta` can end on a tiny rest (1e-15) instead of 0, and dividing by it flings a clip to its end. Compare with `delta * 0.5`, not with 0.

## Nodes, input, pause

- A node is still in the tree and in its groups after `queue_free()` until the frame ends; `remove_child()` first when its replacement must not see it.
- A Node made in a field (`var _bar: Bar = Bar.new()`) and only added in `_ready` leaks when its scene is instantiated and freed without entering the tree. Make it in `_ready`, or add it in `_init`.
- `call_group()` inside a `_process`, `_physics_process` or another group call skips a node made in that same call when it got the address of one freed there.
- `get_tree().paused` is one flag: two nodes that each set and clear it release each other's pause. `Pause.hold(self)` and `Pause.release(self)` (`scripts/core/pause.gd`) is its one owner.
- Input events are not delivered to paused nodes, so a button released during a pause is never seen; poll `Input.is_action_pressed` afterwards for anything held.
- A near-zero `Engine.time_scale` runs almost no physics frames, so `is_action_just_pressed` polled in `_physics_process` can miss a press; read one-shot actions in `_unhandled_input`.
- To let exactly one physics tick through a pause, unpause and pause again from a `_physics_process` that runs last (`process_physics_priority`). Awaiting `physics_frame` twice let two ticks through.
- `set_anchors_preset` on a Control keeps its old size as offsets. Use `set_anchors_and_offsets_preset`, and a CanvasLayer to reach the whole screen.
- A `Label` with `autowrap_mode` does not know its height in the frame its words are written: a box sized after it is empty or too low at first. Measure and draw with a `TextParagraph`.

## Physics and paths

- **Never set `Engine.time_scale` to 0.** A zero physics step makes RigidBody3D bodies created during it non-finite (NaN): error spam every frame and growing lag.
- A body added to the tree and moved after exists at the origin first and can hit what stands there. Set `transform` before `add_child`.
- `apply_central_impulse` on a RigidBody3D made in the same frame divides by a mass of 1 kg, not its own. Add to `linear_velocity` instead.
- `continuous_cd` on a fast RigidBody3D brakes it a frame before `body_entered` fires, so an impact speed read around the contact is near zero. Leave it off when speed x one tick is smaller than what it must hit, and keep the velocity from the tick before.
- A sleeping RigidBody3D keeps the velocity it had and wakes with it: set both velocities to zero before `sleeping = true`. It does not wake when what it lies on is freed, it hangs in the air: wake it on `body_exited` (with `contact_monitor`).
- A body that gets its collision back where a loose body or a wall already is, is not refused: the loose one is shot away, a CharacterBody3D is shoved out by up to its whole width. Clear the place first.
- A CharacterBody3D takes on the speed of whatever it stands on, and Godot adds that to `velocity` when it steps off. A body moved by code has a speed of distance / tick, and throws whoever stands on it. Let it ride only on the ground's layer (`platform_floor_layers`).
- Ragdolls: joints open when the core is moved by hand faster than the limbs can follow. Move all parts together. Many small jointed parts never sleep by themselves.
- A flat loose thing needs a collision shape as deep as its mesh, or it sinks through the floor face down. A cylinder can fall asleep on its rim: set `center_of_mass` a little outside its open face so it tips over.
- `test_move` says blocked in every direction, also straight back, for a body that touches a wall already. Ask with a shape a little smaller than the body.
- The navigation map is made on a thread of its own: paths are empty for the first frames after a scene loads, more of them on a slow computer, and `map_get_closest_point` then answers with the world's origin. Wait until a path is there, not a fixed number of frames.
- A navigation mesh is for one width of body. A wider one needs a mesh on a map of its own, and a gap has to be wider than the body by about one cell. A slope can be entered from the side where it is still low (`agent_max_climb`), but a body gets stuck there: block a strip along both sides.
- Bodies move only in physics frames, and a 144 Hz screen draws two or three frames for each. What follows a body and steps by `_process` delta shakes. Step it on physics frames, and test with `Engine.physics_ticks_per_second = 25` and `time_scale = 25.0 / 60.0`.

## Models and animation

- A mesh or material saved as a sub-resource of a scene is shared by every instance of that scene. Make it in code, or mark it local to scene.
- A glb imports its clips at 30 keys a second unless `animation/fps` in its `.import` says otherwise: a fast swing then turns the hand over 90 degrees between two keys.
- Importing a `.glb` takes `-loop` off its clip names (`walk-loop` becomes `walk`); reading the same file with `GLTFDocument` keeps it. Test that the clip plays, not only that the state is right.
- `AnimationPlayer`'s crossfade runs at `speed_scale`: a 0.09 s blend into a clip played at 0.25 takes 0.36 s. Pass `blend * speed`.
- SkeletonModifier3D nodes run in child order and in the skeleton's units: a later one overrides an earlier one, and metres need dividing by the skeleton's scale. Their pose is gone from the skeleton after the frame: a test reads the bones in `modification_processed`.
- `trimesh` exports a glb without normals. `uv run tools/glb_normals.py <file.glb>` adds rounded ones in place.
- Godot takes the pictures out of a glb into files beside it, one set for each glb, also when two carry the same. `tools/textures.py` (part of `gk import`) lets them share one.
- A big model read with `load()` while one plays holds a frame for a second or more in the exported game. Read it ahead on a thread (`ResourceLoader.load_threaded_request`). Work "one part a frame" still stutters when a part is big: give it a time limit a frame.

## Drawing

- A texture only used from code or a custom shader is imported without mipmaps and shimmers from far away: set `mipmaps/generate=true` in its `.import`.
- `fract(sin(dot(...)) * 43758.5)` in a shader can differ between two neighbouring cells for the same corner and leaves straight seams. Use an integer hash.
- In a shader `PROJECTION_MATRIX[1][1]` is negative (Vulkan's y is upside down): use `abs()` for metres per pixel.
- A shader `uniform float size` beside an included function that has a local `float size`: the function drew with the uniform's value, without an error. Give uniforms names no function uses.
- An outline made by pushing out back faces breaks at hard corners and disappears into the floor under a lying thing. Give the shell rounded normals and keep it out of the thing with the stencil buffer.
- Particle vertex colours are linear: a colour picked by eye needs `srgb_to_linear()`, or it comes out greyer and paler.
- `hint_screen_texture` holds only what is solid: fire, smoke and puddles are not in it. Draw what bends the screen before every other effect (`render_priority` at its lowest).
- The engine's fog is laid on every material, also on an unshaded see-through one: `fog_disabled` in the render mode. Volumetric fog works with an orthographic camera and is lit by the lamps by itself; it is mixed from several frames, so a clear place round a moving body lags.
- `Parameter "material" is null` from `material_get_instance_shader_parameters`: a MeshInstance3D and its own override material were freed in the frame they were made. Share such materials, or keep them a moment longer.
- A ray march asks each thing in its box at each step. Find once per pixel which of them the ray comes near, and `discard` when it is none: same picture, about a quarter cheaper.
- An orthographic camera shows no parallax, however far apart things stand. Move each layer by its own share of the camera's way.
- A compute shader can feed a material through `Texture2DRD`. Headless there is no `RenderingServer.get_rendering_device()`: check for null.

## Sound

- A playing `AudioStreamPlayer` is cut off when its node leaves the tree, and `reparent()` leaves the tree: play after the reparent.
- `AudioStreamPlayer3D` dulls what lies above 5 kHz by how soft the sound is, and its own `volume_db` counts as distance does (`attenuation_filter_db`). Judge a sound by a capture's `audio.wav`, not by its file.
- An `AudioEffectCapture` added while the first scene loads overflows and drops sound. Add it after two frames, and write silence for `get_discarded_frames()` so the sound keeps its time (`Playtest`).

## Tests

- `gk test` deals the test files over up to 4 Godot processes; tests must not share files on disk. When the `Seconds` it prints lie far apart: `gk test --save-times`. Two `gk test` runs at the same time in one worktree write the same result files: one after the other.
- `gk test` runs the game clock as fast as the computer can (`--fixed-fps 60`). Wait in game time (`wait_seconds`, `wait_physics_frames`) and count held time from `delta`, never by the wall clock. Threaded loading is the other way round: wait for it in real time.
- Several files in one run: `gk test "test/a.gd,res://test/b.gd"`. It ends with "TESTS FAILED, 2 of 1 test files ran" also when all is green: go by "Passing" and "Failing".
- GUT: do not `wait_for_signal` / `watch_signals` on an object the test itself frees. GUT can loop forever when the test ends. Use `wait_until`.
- GUT fails a test for any engine warning. `game/test/support/gut_hook.gd` lists the ones that mean nothing.
- A test run that ends while a sound plays failed now and then on Linux ("N resources still in use at exit") with every test green. `game/test/support/gut_last.gd` waits for it. It can come back: `gk test` prints under the error what was left. "RID allocations" beside it means a texture.
- A key sent with `Input.parse_input_event` in the same frame that made the node is now and then lost: `await wait_process_frames(2)` first.

## Builds

- A file read with `FileAccess` (`.json`, `.txt`) is only in a build when `include_filter` in `game/export_presets.cfg` names it. A path outside `res://` does not exist there. Demos and tests are left out: what the game loads may name nothing of theirs (`test_export_alone.gd`).
- An `override.cfg` beside an exported exe is read by it: an autoload in it with an absolute path to a `.gd` drives the build from outside, unchanged (`tools/release/walk.gd`). An exported game takes its `user://` from `APPDATA`: point that at an empty folder to start it as a new player.
- `ProjectSettings.load_resource_pack` in an empty project lists what is in a pck (`tools/release/look_in_pack.gd`); the empty project's own `project.godot` is in that list too.
- Writing an icon or version text into the exe makes it an unknown program: Windows then warns every player until it is signed. Godot's own release template, byte for byte, got no warning when we tried it.
