---
name: done
description: "Land a finished task - put learnings in their home, update the GDD, clean up, merge a PR once its tests are green, close the issue, remove the worktree. Run it yourself when the work is finished and its gates passed. Usage: /done"
---

`gk` = `uv run tools/gk.py`. Run this yourself; nobody has to approve. Land only your own task, and only when:

- each Acceptance line is met, or the open ones are new issues
- visual or audio work: the last `/review-gate` round is PASS and its block is a comment on the ticket. `gk land` checks it, and there is no way round: a reason in the pull request counts for nothing. The director judged the result themselves: `gk ref set ... accepted --director --reason "#<n>: <their words>"` in this pull request, or the playtest comment closed with `--cause good --from <n>`
- a sound or a written line that no person has judged: the pull request and the ticket say "nobody has listened to this" or "no person has read this"
- it changes no vision, pillar or rule of the world without the director's yes (`design/direction.md`)

## Steps

1. Put each learning in its home:
   - look, sound or feel verdict: `gdd` skill, "Verdicts"
   - design decision: the GDD section. New or changed term: `design/ubiquitous-language.md`
   - engine or tooling trap: `docs/godot.md`
   - tried and rejected: the issue thread
   - remaining work: new issues (`/tickets`). Never a markdown list.
2. Update the GDD section. Set `tier:` to what the game has now. Set `status: Implemented` only when the whole section design is playable.
3. Remove rejected variants, scratch scenes and stray captures. Keep demo scenes that are useful to judge the work. `git status --short` shows nothing unexplained.
4. Work on speed, memory, size, tests or structure: `gk hood add "<what a player or the director notices of it>" --kind speed|memory|size|code|tests`, with `--was`, `--now` and `--what` when it was measured. Before `gk test`: a commit after it needs a new one. `gk land` asks for it by the title; not about that: `Hood: none, <why>` in the pull request.
5. Commit on the task branch. Logical commits, imperative subjects. Include `.import` files of kept assets. A new asset: its `CREDITS.md` line names the reference it was made from (`gk trace <file>` shows the chain).
6. `git fetch origin`, then `git merge origin/main`. Resolve each conflict. Do not take one side wholesale.
7. If `gk media status` shows unpushed files: `gk media push`, then commit `design/media.jsonl`.
8. Commit, `gk import`, then `gk test`: everything, with types and tool tests. It must be green and say that it is written on or kept for the commit; `gk land` goes by that. Not needed when nothing a game test reads changed (`docs/workflow.md`, "Tests and merging").
9. `git push`. `gh pr create --fill --base main --body "Closes #<n>"`; write `Refs #<n>` instead when the director must judge its sound, feel or fun. The body also has one line `Decided: <what you decided yourself, and why>`: Now shows it to the director beside the Veto. Then `gk land`: it waits for CI, merges only what is green, and deletes the branch on GitHub. Never `gh pr merge`: it asks nobody whether the tests are green. A commit after `gk test` needs a new `gk test`.
10. `gh issue comment <n>`: what landed, the tier, what you decided yourself and why, what you rejected and the reason, follow-up issue numbers.
11. `gh issue edit <n> --remove-label in-progress`. The PR closes the issue.
    Sound, feel or fun to judge: the issue stays open. Add the label `play` and a comment with one question and `` `uv run tools/gk.py playtest <scene>` ``. The verdict closes it, once it is written down.
12. From the main checkout: `gk worktree remove <n> <slug>`, then `git pull`. Only this task's worktree. You sit in that folder yourself (a builder, `t<n>`): leave it, the coordinator removes it.
13. A coordinator runs (`gk who`): one line to it, with the issue number.

## Code health

Every tenth merged pull request that touches `game/scripts` or `tools`: run `/architecture`. Count since the last one: `gh pr list --state merged --search "architecture in:title" --limit 1 --json number,mergedAt`, then the merges after it.

## Output

Report in a few lines what landed, what you decided yourself, what you deleted, follow-up issue numbers. Give `gk gdd open` if the GDD changed.

## Gotchas

- A revert is `git revert <squash commit>` in a pull request of its own. Reopen the issue with the reason.
- `gk land` says NOT MERGED: do what it says, fix red on the branch. Never merge red. Never force-push `main`.
- `.jsonl` ledgers use `merge=union`. Lines from both sides stay. This is correct.
