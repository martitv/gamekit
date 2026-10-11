---
name: board
description: Show what needs doing - open GitHub issues by priority, who is working on what, what is blocked or waiting on a playtest, and orphaned branches or worktrees. Use when someone asks what to work on, what is in flight, or for the state of the board.
---

Read-only. **Write nothing**: no labels, no comments, no branches. Report what you find and wait.

1. **Pull the data**, in parallel:
   - `gh issue list --state open --limit 200 --json number,title,labels,assignees,updatedAt`
   - `git fetch --prune` then `git branch -a --list "*task/*" --format "%(refname:short) %(committerdate:relative)"`
   - `git worktree list`

   If `gh` errors, say so plainly rather than reporting an empty board.

2. **Queue.** Group by priority, `P0` first (no priority label: `unprioritised`, last). One line each: `#<n> <title>  [T<n>, area:..]  <flags>  @assignee`. Flags: `in-progress`, `hitl`, `afk`, `needs-playtest`, `feel-critical`, `blocked`. Specs and wayfinder maps list their children indented.

3. **In flight.** Each `in-progress` issue with its assignee and branch. This is the "who is on what" view; put it first when several people are working.

4. **Waiting on a human.** Every `needs-playtest` issue and who should look.

5. **Blocked.** Each with what blocks it, from native blocking edges or the latest comment that says so. No reason recorded is itself the finding.

6. **Health.** Mismatches, each with the concrete cleanup, not performed:
   - `task/*` branch whose issue is not open
   - `in-progress` issue with no branch, or a branch with no commits past `git merge-base main <branch>`
   - local worktree whose branch is gone
   - ticket with no tier label, or a visual ticket above T0 with no reference

7. **Recommendation.** One line: the highest-priority unclaimed, unblocked ticket that shares no `area:` label with anything in flight. A second line if an `afk` ticket fits the same test.

Keep it scannable. This answers "what needs doing" at a glance.
