---
name: done
description: Land a finished task - route the learnings, update the GDD, clean up, merge through a PR once CI is green, close the issue, remove the worktree.
disable-model-invocation: true
---

A human typing `/done` is the approval to land. Finishing the work is not, and neither is a passed review gate. One exception: an issue a human labelled `afk` may be landed by the session once its acceptance is objectively met; say so in the close comment. A session never applies `afk` to its own issue. `gk` means `uv run tools/gk.py`.

1. **Route the learnings.** Nothing important may live only in the conversation.
   - A look, sound or feel verdict that will matter again: one line in the matching `design/style/*.md` (`/style-guide`).
   - A design decision: the GDD section. A new or changed term: `design/ubiquitous-language.md`.
   - An engine or tooling trap: `docs/godot.md`.
   - What was tried and rejected: the issue thread.
   - Remaining work: new issues (`/task`), never a list in a markdown file.

2. **Update the GDD section.** Set `tier:` to what the game now actually has. Advance `status:` to `Implemented` only when the section's whole design is playable, not when one ticket landed.

3. **Clean the tree.** Remove rejected variants, scratch scenes and stray captures. Demo scenes that a human used to judge the work stay. `git status --short` shows nothing unexplained.

4. **Commit** on the task branch. Logical commits, imperative subjects, `.import` files included for kept assets.

5. **Sync and verify.** `git fetch origin` and `git merge origin/main` into the task branch; resolve conflicts properly, never by taking one side wholesale. The `.jsonl` ledgers are `merge=union`: both sides' lines survive, which is correct. Then `gk import`, `gk check`, `gk test`. All three must be clean.

6. **Share media.** If `gk media status` shows unpushed files: `gk media push`, then commit `design/media.jsonl`.

7. **Land through a PR.** `git push`, then
   `gh pr create --fill --base main --body "Closes #<n>"`,
   `gh pr checks --watch`, and when green
   `gh pr merge --squash --delete-branch`.
   Red CI: fix it on the branch. Never merge red, never force-push `main`.

8. **Close out.**
   - `gh issue comment <n>` with: what landed, the tier, what was rejected and why, follow-up issue numbers.
   - `gh issue edit <n> --remove-label in-progress --remove-label needs-playtest` (the PR closes the issue).
   - `gk worktree remove <n> <slug>` from the main checkout, then `git pull` there.
   - Remove only this task's worktree and branch.

9. **Report.** What landed, what was deleted, follow-up issue numbers, and `gk gdd open` if the GDD changed.
