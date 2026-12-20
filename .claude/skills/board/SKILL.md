---
name: board
description: "Show the board - open issues by priority, who works on what, what is blocked or waits for a playtest, orphan branches and worktrees. Use when someone asks what to work on or what is in flight."
---

Read-only. Write no labels, comments or branches.

## Steps

1. Get the data in parallel:
   - `gh issue list --state open --limit 200 --json number,title,labels,assignees,updatedAt`
   - `git fetch --prune`, then `git branch -a --list "*task/*" --format "%(refname:short) %(committerdate:relative)"`
   - `git worktree list`

   If `gh` fails, report the error. Do not report an empty board.

## Output

Sections in this order. When several people work, put In flight first.

1. **Queue.** Group by priority, `P0` first. No priority label: `unprioritised`, last. One line each: `#<n> <title>  [T<n>, area:..]  <flags>  @assignee`. Flags: `in-progress`, `hitl`, `afk`, `needs-playtest`, `feel-critical`, `blocked`. Indent the children of specs and wayfinder maps.
2. **In flight.** Each `in-progress` issue, its assignee and its branch.
3. **Waiting on a human.** Each `needs-playtest` issue and who must look.
4. **Blocked.** Each with its blocker, from native blocking edges or the latest comment. No recorded reason is a finding.
5. **Health.** Each mismatch with the cleanup command. Do not run it.
   - `task/*` branch whose issue is not open
   - `in-progress` issue with no branch, or a branch with no commits past `git merge-base main <branch>`
   - local worktree whose branch is gone
   - ticket with no tier label, or a visual ticket above T0 with no reference
6. **Recommendation.** One line: the highest-priority unclaimed, unblocked ticket that shares no `area:` label with work in flight. Add a second line if an `afk` ticket passes the same test.
