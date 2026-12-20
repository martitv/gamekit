# to-tickets: formats and GitHub commands

## Ticket body

Labels: `ticket` + tier + `area:*` + `afk|hitl` + priority (default `P2`), plus `feel-critical` if the section is.

```markdown
## Parent

Spec: #<n>
GDD section: `<slug>`
Tier: T<n>

## Goal

[The end-to-end behaviour this ticket makes work, from the player's view. No method names or file paths.]

## Acceptance

- [ ] [observable, testable outcome]

## Reference

[Accepted reference id(s), or "n/a"]

## Touches

[Scenes, scripts and systems this edits. Parallel sessions read this for collisions.]

## Out of scope

- [what this tier leaves rough]
```

## Edges

- Sub-issue of the spec: the `gh api` sub-issues endpoint. Fallback: the Parent line.
- Blocking: `gh api --method POST repos/{owner}/{repo}/issues/<child>/dependencies/blocked_by -F issue_id=<blocker database id>`. Get the id with `gh api repos/{owner}/{repo}/issues/<n> --jq .id`. Not the `#number`. Fallback: a `Blocked by: #n` line at the top of the body.

## Report

```
Created N tickets:
  #<n> <title> [T0, area:x, AFK] - blocked by <#n | nothing>
Frontier: #<n>, #<n>
```
