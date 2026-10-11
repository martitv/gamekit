# Decisions

Architecture and tooling decisions that should not be re-argued without new information. One entry each: what, why, date.

- **All Godot runs go through `tools/gk.py`.** One cross-platform entry point, output in log files, verdict from the log. (2026-10)
- **GDD media stays out of git.** Shared through `MEDIA_REMOTE` with a manifest in git; runtime assets stay in git. (2026-10)
- **Ledgers are append-only JSONL with `merge=union`.** Parallel branches both add lines; the last line per id wins. (2026-10)
- **The Godot MCP plugin is optional and never committed.** It is commercial and per person; a clean filter strips its autoload from `project.godot`. Skills must work without it. (2026-10)
- **Landing is a self-merged PR after green CI.** No required human review. (2026-10)
