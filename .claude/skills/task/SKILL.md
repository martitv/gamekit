---
name: task
description: "Write a task as a GitHub issue fast - fill the ticket template, guess priority, tier and area labels, confirm once. Use when someone wants a task, todo or bug written down. Usage: /task \"<title>\""
---

Keep it short. Do not start a design session.

- A design decision goes in the GDD (`/grill`).
- A look or feel verdict that matters again goes in a style guide (`/style-guide`).
- A thing to do and finish is a task.

## Steps

1. Draft from `.github/ISSUE_TEMPLATE/ticket.md`: Goal, GDD section slug, Tier, Acceptance, Reference, Touches. Leave out a part you do not know. Do not invent it.
2. Labels:
   - one priority. Default `P2`. `P0` only for broken or blocking.
   - one tier. Default `T0`. A polish pass is one tier above the current state.
   - one or more `area:*`, plus `ticket`
   - `bug` or `hitl` where they apply. Never `afk`: only a human applies it.
   State the guesses in one line.
3. Write the body to a temp file. `gh issue create --title "<title>" --body-file <tmp> --label ...`.

Several tasks in one message: open all, then print one list.

## Output

One line per issue: `#<n> <title>  [P2, T0, area:x]` and the URL. Do not claim it or start work.
