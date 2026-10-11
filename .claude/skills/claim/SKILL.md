---
name: claim
description: Claim GitHub issue <n> - check for collisions with other people's work, create the task branch and worktree, assign, label in-progress, post the claim comment.
disable-model-invocation: true
---

`/claim <n>`. Stop at the first refusal; do not fix it yourself. `gk` means `uv run tools/gk.py`.

1. **Read the issue.** `gh issue view <n> --json number,title,labels,body,assignees,comments`. Restate Goal and Acceptance in one line each. Vague goal, missing acceptance or no tier label: ask before creating anything.

2. **Check what is in flight.** `git fetch --prune`, then `gh issue list --label in-progress --json number,title,labels,assignees`.
   - **#<n> already on the list?** Assigned to someone else: refuse and name them. Assigned to this user: find the branch (`git branch -a --list "*task/<n>-*"`) and offer to resume it instead of making a second one.
   - **Anything else sharing an `area:` label, or overlapping in Touches?** Name the issue, the person and the overlap, and ask whether to proceed or partition first (who owns which scenes and files). Two sessions editing one scene or `project.godot` is the collision git will not catch cleanly.

3. **Create the worktree.** Slug: 2-4 lowercase words from the title. `gk worktree add <n> <slug>` creates branch `task/<n>-<slug>` in a short sibling path and copies the Godot import cache. Then push the branch so others can see it: `git -C <worktree> push -u origin task/<n>-<slug>`.

4. **Mark and announce.**
   - `gh issue edit <n> --add-assignee @me --add-label in-progress`
   - `gh issue comment <n> --body "Claimed. branch: task/<n>-<slug>  started: <date>"`

5. **Hand off.** Print the worktree path and branch. All work for this issue happens there. An agent spawned for it is told that path explicitly; `isolation: "worktree"` would give it a different throwaway branch.

Comment on the issue as you go: what was tried, what was rejected and why. Landing is `/done`.
