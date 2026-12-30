---
name: tickets
description: "Turn a design, an idea or a found problem into GitHub issues that sessions can build side by side. One small task or a whole feature with a spec. Usage: /tickets [GDD section | task]"
argument-hint: "[GDD section slug | task]"
---

The GDD holds the decisions, the issue holds the work. A decision that is missing: yours by `design/direction.md`, make it and write it in the section; the director's, an own issue labelled `director` that blocks what depends on it.

- **One thing to do:** one ticket. Body as in `.github/ISSUE_TEMPLATE/ticket.md`.
- **A feature:** a spec issue (label `spec`, title "Spec: ...") with GDD section, target tier, what the player gets, the seams to test at and what is out of scope. Its tickets are sub-issues.

## A good ticket

- A thin path through all layers (logic, scene, UI, data) that can be shown alone and fits one session. The first one is the thinnest thing that works, at T0.
- One tier (`docs/tiers.md`). T1 to T2 is another ticket. Above T1 only for `feel-critical` or when asked.
- Visual or audio above T0 names an accepted reference. None: a ticket "Reference for <thing>" blocks it.
- Acceptance can be checked by whoever builds it. Sound, feel or fun: write the question the director will get.
- Touches lists scenes and files truthfully: `gk who` and the coordinator keep sessions apart with it. Two tickets that edit one scene block each other. Otherwise prefer tickets that can run side by side.
- Labels: `ticket`, one priority (default `P2`; `P0` only for broken), one tier, `area:*`; `bug`, `feel-critical` where it applies.

## Commands

- Make them in dependency order, body from a file: `gh issue create --title ... --body-file <tmp> --label ...`
- Id of an issue for the two calls below, not its `#number`: `gh api repos/{owner}/{repo}/issues/<n> --jq .id`
- Sub-issue: `gh api --method POST repos/{owner}/{repo}/issues/<spec>/sub_issues -F sub_issue_id=<id>`
- Blocked by: `gh api --method POST repos/{owner}/{repo}/issues/<n>/dependencies/blocked_by -F issue_id=<id of the blocker>`
