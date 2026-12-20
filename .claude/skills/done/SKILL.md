---
name: done
description: "Land a finished task - put learnings in their home, update the GDD, clean up, merge a PR after green CI, close the issue, remove the worktree. Usage: /done"
disable-model-invocation: true
---

`gk` = `uv run tools/gk.py`. A human who types `/done` approves the landing. Finished work or a passed review gate is not approval. Exception: a session may land an issue that a human labelled `afk` when its Acceptance is objectively met. Say so in the close comment. Never apply `afk` to your own issue.

## Steps

1. Put each learning in its home:
   - look, sound or feel verdict: one line in `design/style/*.md` (`/style-guide`)
   - design decision: the GDD section. New or changed term: `design/ubiquitous-language.md`
   - engine or tooling trap: `docs/godot.md`
   - tried and rejected: the issue thread
   - remaining work: new issues (`/task`). Never a markdown list.
2. Update the GDD section. Set `tier:` to what the game has now. Set `status: Implemented` only when the whole section design is playable.
3. Remove rejected variants, scratch scenes and stray captures. Keep demo scenes that a human used to judge the work. `git status --short` shows nothing unexplained.
4. Commit on the task branch. Logical commits, imperative subjects. Include `.import` files of kept assets.
5. `git fetch origin`, then `git merge origin/main`. Resolve each conflict. Do not take one side wholesale.
6. Run `gk import`, `gk check`, `gk test`. All three must be clean.
7. If `gk media status` shows unpushed files: `gk media push`, then commit `design/media.jsonl`.
8. `git push`. `gh pr create --fill --base main --body "Closes #<n>"`. `gh pr checks --watch`. When green: `gh pr merge --squash --delete-branch`.
9. `gh issue comment <n>`: what landed, the tier, what you rejected and the reason, follow-up issue numbers.
10. `gh issue edit <n> --remove-label in-progress --remove-label needs-playtest`. The PR closes the issue.
11. From the main checkout: `gk worktree remove <n> <slug>`, then `git pull`. Remove only this task's worktree and branch.

## Output

Report what landed, what you deleted, follow-up issue numbers. Give `gk gdd open` if the GDD changed.

## Gotchas

- Red CI: fix it on the branch. Never merge red. Never force-push `main`.
- `.jsonl` ledgers use `merge=union`. Lines from both sides stay. This is correct.
