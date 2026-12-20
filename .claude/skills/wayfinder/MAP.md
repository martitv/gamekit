# Wayfinder map: formats and GitHub commands

## Map issue body (label `wayfinder:map`)

```markdown
## Destination

<what reaching the end looks like — usually which GDD section(s) reach Approved and what spec becomes writable. One or two lines; every session orients to this first.>

## Notes

<domain; skills every session should consult; standing preferences for this effort>

## Decisions so far

- [<closed ticket title>](link) — <one-line gist of the answer>

## Not yet specified

<in-scope fog you can't ticket yet — graduates into tickets as the frontier advances>

## Out of scope

<work consciously ruled beyond the destination — never graduates>
```

## Ticket issue body

```markdown
## Question

<the decision or investigation this ticket resolves>
```

## GitHub operations

- **Labels** (create lazily): `gh label create "wayfinder:map" --color "#8B4513" 2>/dev/null || true` — same for `wayfinder:grilling|prototype|research|task`.
- **Map**: `gh issue create --label wayfinder:map --title "<effort name>"`.
- **Child ticket**: create the issue, then attach as a sub-issue of the map via the `gh api` sub-issues endpoint. Fallback if sub-issues misbehave: a task-list line in the map body + `Part of #<map>` atop the child.
- **Blocking**: native issue dependencies — `gh api --method POST repos/{owner}/{repo}/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where the blocker's **database id** comes from `gh api repos/{owner}/{repo}/issues/<n> --jq .id` (not the `#number`). Wire edges in a **second pass** after all tickets exist.
- **Claim**: `gh issue edit <n> --add-assignee @me` — the session's **first** write; the assignee is the claim. Open + unassigned = unclaimed.
- **Frontier**: open children with no open blockers (`issue_dependencies_summary.blocked_by == 0`) and no assignee.
- **Resolve**: post the answer as a comment → close the issue → append one Decisions-so-far line to the map.
