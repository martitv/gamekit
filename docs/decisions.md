# Decisions

Architecture and tooling decisions. Do not argue them again without new information. One entry each: what, why, date. The first ones came with gamekit; your game's own go below them.

- **All Godot runs go through `tools/gk.py`.** One cross-platform entry point, output in log files, verdict from the log.
- **GDD media stays out of git.** Shared through `MEDIA_REMOTE` with a manifest in git. Runtime assets stay in git. It syncs through git hooks: pre-commit pushes and stages `design/media.jsonl`, post-merge and post-checkout pull. No-op without `MEDIA_REMOTE`; never blocks git.
- **Ledgers are append-only JSONL with `merge=union`.** Parallel branches both add lines. The last line per id wins.
- **The Godot MCP plugin is optional and never committed.** It is commercial and per person. A clean filter strips its autoload from `project.godot`. Skills must work without it.
- **Landing is a self-merged pull request after green tests.** No required human review: a session lands its own work, and the director judges sound, feel and fun afterwards (`design/direction.md`). Everything can be reverted alone, because one ticket is one squash commit.
- **The whole suite runs on our own computers, not in CI.** Many sessions a day do not fit in the free CI minutes of a private repo. CI does one short job for a pull request and everything once a night on Linux. `gk test` writes its result on the commit, `gk land` and `gk publish` go by it. Two merges can meet untested until the night.
- **One program opens the sessions, and all calls to it are in one file** (`tools/sessions.py`, today herdr). Another one can take its place there. Messages between sessions are Claude Code's own.
- **What differs from game to game is in `kit.json`, `design/`, `site/` and `game/`.** `tools/`, `.claude/skills/` and `docs/workflow.md` are gamekit's: a change there is one you have to carry along when you update.
- **A published build carries nothing of the makers.** `gk release` reads every packed file, unpacked, for keys, e-mail addresses, computer paths and real names (taken from git and the computer when it runs, never written in the repo).
- **Going public is off until somebody sets it up, and each version needs the director's yes** for that version and commit, in their words in `site/approvals.jsonl` on main. `gk publish` stops without it. The public repo holds the page and the zips, never the game's history.
- **Painted pictures are stored as WebP at 0.95, each once; UI and effects stay lossless.** `tools/textures.py` does it with every `gk import`. Nobody could tell before from after, and a download was less than half.
- **Asset services have terms.** Look at the licence line of a model or a pack before you use it, and write the source in `game/assets/CREDITS.md`. Sounds from some services may go in a game but not as loose files in a public repo.
