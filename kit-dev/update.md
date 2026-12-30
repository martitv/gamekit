# Update a game made from an older gamekit

For Claude, in the game's own folder, with the new kit cloned to `.gk/kit` (git ignores `.gk/`). `gk` = `uv run tools/gk.py`. One ticket, one branch, one pull request that can be reverted alone.

1. **Nothing else is being built.** `git status` is clean, `git fetch origin`, main is up to date, no worktrees with work in them that must land with the old tools. Ask the person whether they changed anything in `tools/`, `.claude/` or `docs/` themselves. See it yourself too: `git log --oneline -- tools .claude docs/workflow.md`. Those changes are carried over by hand in step 4, or dropped because the new kit has them.
2. A ticket "Update to the newest gamekit" (`ticket`, `P1`, `T0`, `area:tooling`) and a branch `task/<n>-kit` (the old `gk worktree add` works).
3. **Replaced whole**, from `.gk/kit` over the game's own. In these folders delete what the new kit no longer has, but only what an older kit brought (`git log --diff-filter=A` shows by which commit it came: the first one of the game, or an earlier update). What the game added itself stays.
   - `tools/`, except `tools/blender/` scripts of the game's own, `tools/suite_times.json`, `tools/release/rough.json`, `tools/release/walk.gd` once the game wrote its own
   - `.claude/skills/`, except skills of the game's own. `.claude/settings.json`: merge, the hooks are new
   - `docs/workflow.md`, `docs/tiers.md`, `docs/asset-conventions.md`, `licenses/`
   - `.github/`, `.gitattributes`, `.env.example`, `.mcp.example.json`
   - `game/addons/gut/`, `game/tools/check_scripts.gd`, `game/demo/gk_demo.gd`, `game/demo/demo_words.gd`, `game/scripts/debug/`, `game/scripts/core/pause.gd`, `game/test/support/gut_hook.gd`, `gut_last.gd`, `scratch_folder.gd`, `playtest_*`, `game/test/integration/test_playtest.gd`, `game/test/unit/test_demo_words.gd`, `test_export_alone.gd`, each with its `.uid`
   Not copied: `kit-dev/`, `README.md`.
4. **Merged by hand**, both sides kept:
   - `CLAUDE.md`: the new rules, the game's name, its own lines
   - `docs/godot.md`, `docs/decisions.md`: the new list, and below it the lines the game wrote itself
   - `.gitignore`
   - `game/project.godot`: `config/version="dev"`, the autoload `Playtest="*res://scripts/debug/playtest.gd"`, and `[debug]` warnings. Keep all of the game's
   - `game/export_presets.cfg`: the new one when the game has none, else only its `exclude_filter`
   - `README.md` of the game: its name and one line about it, then the kit's sections "What you need", "Join a game", "Day to day" and "Credits"
   - `design/ubiquitous-language.md` and the sections: names of skills that are gone
5. **Added when it is not there:** `kit.json`, `design/direction.md`, `design/page/hood.json`, `design/hood.jsonl`, `design/feedback.jsonl`, `design/compendium/_template.md`, `site/`. Fill in what the game already knows: the real level in `kit.json`, where its scenes, models and sounds lie (`shown`, `sound`: the kit guesses `game/assets/` and `game/scenes/`; a folder that is not named there lands without a gate), the director's name, what was decided about paid generation. Do not invent a yes.
6. **The game's own scripts:** what it calls `KeyList`, `PlainUi`, `Pause`, `Playtest` or `DemoWords` clashes with the kit's class of that name; rename the game's (`Pause` becomes `RunPause`, say). Who sets `get_tree().paused` itself calls `Pause.hold(self)` and `Pause.release(self)` instead: else the game runs on while the person types a comment. A demo built on `GkDemo` gets `func how()` and, if it reads keys, `func keys()`; `test_demo_words.gd` names the ones that miss it. A demo that must show numbers of its own gets a line with the reason in `MAY` there; those lines are the game's and stay at the next update. What the person plays goes in the group `player`.
7. **Issues:** `gk labels`. Open ones with `needs-playtest` get `play` instead. `hitl`, `afk` and `map` mean nothing any more; leave them or take them off.
8. `gk setup` (hooks and filter), `gk import`, `gk check`, `gk test`, `gk gdd build`. A tool test that fails because of the game's own files says what is missing: a credit line, a dead pointer to a skill that is gone (`test_skills.py`).
9. The new `nightly.yml` runs the whole suite on GitHub every night that main changed, and looks for a minute on the others. In a private repo with few minutes: `gh workflow disable nightly.yml`.
10. `/done`. In the pull request: what of the game's own was kept, what was dropped, and that Claude Code must be restarted for the new skills and hooks.

Then tell the person: `/coordinator` is the new way in, `/implement <n>` still works by itself, and what is missing for the first (`gk doctor`).
