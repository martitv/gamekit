# Wayfinder map: formats and GitHub commands

## Map issue body (label `wayfinder:map`)

```markdown
## Destination

<what the end looks like: usually which GDD section(s) reach Approved and which spec becomes writable. 1-2 lines. Each session reads this first.>

## Notes

<domain; skills each session uses; standing preferences for this effort>

## Decisions so far

- [<closed ticket title>](link) — <one-line gist of the answer>

## Not yet specified

<in-scope fog you cannot ticket yet. It becomes tickets as the frontier moves.>

## Out of scope

<work past the destination. Never becomes tickets.>
```

## Map rules

- **Not yet specified:** in-scope fog. A question you can state exactly now is a ticket, also if blocked.
- **Out of scope:** work past the destination. It never becomes a ticket. Close an out-of-scope ticket with one line in Out of scope.

## Ticket issue body

```markdown
## Question

<the decision or investigation this ticket resolves>
```

## GitHub operations

- **Labels** (make when first needed): `gh label create "wayfinder:map" --color "#8B4513" 2>/dev/null || true`. Same for `wayfinder:grilling|prototype|research|task`.
- **Map**: `gh issue create --label wayfinder:map --title "<effort name>"`.
- **Child ticket**: make the issue, then attach it as a sub-issue of the map with the `gh api` sub-issues endpoint. Fallback: a task-list line in the map body and `Part of #<map>` at the top of the child.
- **Blocking**: `gh api --method POST repos/{owner}/{repo}/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`. Get the database id with `gh api repos/{owner}/{repo}/issues/<n> --jq .id`. Not the `#number`. Wire edges in a second pass, after all tickets exist.
- **Claim**: `gh issue edit <n> --add-assignee @me`. This is the session's first write. The assignee is the claim. Open and unassigned = unclaimed.
- **Frontier**: open children with no open blockers (`issue_dependencies_summary.blocked_by == 0`) and no assignee.
- **Resolve**: post the answer as a comment, close the issue, add one Decisions-so-far line to the map.
