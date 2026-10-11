---
name: task
description: Capture a task as a GitHub issue in seconds - fills the ticket template, infers priority, tier and area labels, confirms once. Use when someone wants something written down as a task, todo or bug.
---

`/task "<title>"`. A ten-second operation. Do not turn it into a design session.

**Is it a task?** A design decision belongs in the GDD (`/grill-with-gdd`). A look-and-feel verdict that will matter again belongs in a style guide (`/style-guide`). A thing to be done and then finished is a task.

1. **Draft** from `.github/ISSUE_TEMPLATE/ticket.md`: Goal, GDD section slug, Tier, Acceptance, Reference, Touches. Leave a part out rather than inventing it.
2. **Label.** One priority (default `P2`; `P0` only for broken or blocking), one tier (default `T0`; a polish pass on something existing is one tier above its current state), at least one `area:*`, `ticket`, and `bug` or `hitl` where they apply. Never apply `afk`: that is a human's call. State the guesses in one line.
3. **Open.** Body in a temp file, `gh issue create --title "<title>" --body-file <tmp> --label ...`.
4. **Report** one line: `#<n> <title>  [P2, T0, area:x]` and the URL. Do not claim it or start work.

Several tasks in one message: open them all, then print one list.
