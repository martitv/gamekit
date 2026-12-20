---
name: claim
description: "Claim GitHub issue <n> - check for collisions with work in flight, make the task branch and worktree, assign, label in-progress, post the claim comment. Usage: /claim <n>"
disable-model-invocation: true
---

`gk` = `uv run tools/gk.py`. Stop at the first refusal. Do not fix the cause yourself.

## Steps

1. `gh issue view <n> --json number,title,labels,body,assignees,comments`. Restate Goal and Acceptance in one line each. If the goal is vague, Acceptance is missing or there is no tier label, ask before you make anything.
2. `git fetch --prune`, then `gh issue list --label in-progress --json number,title,labels,assignees`.
   - #<n> is assigned to another person: refuse and name them.
   - #<n> is assigned to this user: find the branch (`git branch -a --list "*task/<n>-*"`). Offer to resume it. Do not make a second one.
   - Another issue shares an `area:` label or overlaps in Touches: name the issue, the person and the overlap. Ask to continue or to partition scenes and files first.
3. Slug: 2–4 lowercase words from the title. Run `gk worktree add <n> <slug>`. It makes branch `task/<n>-<slug>` on a short sibling path and copies the Godot import cache.
4. `git -C <worktree> push -u origin task/<n>-<slug>`.
5. `gh issue edit <n> --add-assignee @me --add-label in-progress`.
6. `gh issue comment <n> --body "Claimed. branch: task/<n>-<slug>  started: <date>"`.

## Output

Print the worktree path and branch. Do all work for the issue there.

## Gotchas

- Two sessions that edit one scene or `project.godot` make a collision that git does not merge cleanly.
- Give a spawned agent the worktree path. `isolation: "worktree"` gives it a different throwaway branch.
- Comment on the issue during the work: what you tried, what you rejected and the reason. Land with `/done`.
