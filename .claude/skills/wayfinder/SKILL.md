---
name: wayfinder
description: Plan a huge foggy effort — more than one session can hold — as a shared map of investigation tickets on GitHub, resolved one at a time until the way to the destination is clear. Use for a new pillar or a huge feature (co-op, meta-progression), not for work /grill-with-gdd can settle in one sitting.
---

# Wayfinder

A loose idea has arrived — too big for one session, and wrapped in fog: the way from here to the **destination** isn't visible yet. Wayfinder charts that way as a **shared map** of GitHub issues, then works its tickets one at a time until the route is clear.

**Plan, don't do.** Each ticket resolves a decision; the map is done when nothing is left to decide before someone builds the thing. The pull to just do the work is the signal you've reached the edge of the map — hand off to the main flow (`/to-spec` → `/to-tickets` → `/implement`).

**The GDD is still the source of truth.** A map routes *toward* the GDD, never around it: design decisions resolved by tickets are folded into the GDD section(s) as part of resolving the ticket. The destination is usually "section(s) reach `Approved` and a spec is ready to write" — the map indexes the decisions; the GDD holds them.

**Refer by name.** In everything the human reads, refer to maps and tickets by title (the link rides inside the name), never a bare `#42`.

## The map

A single GitHub issue labelled `wayfinder:map`; its tickets are child issues (sub-issues). The map is an **index**, not a store — a decision lives in exactly one place (its ticket, and the GDD if it's a design decision); the map only gists and links. Open tickets are not listed in the body — they're found by query.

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

## Tickets

Each ticket's body is one question, sized to one agent session:

```markdown
## Question

<the decision or investigation this ticket resolves>
```

Every ticket is **HITL** (worked live with the human — the agent never stands in for the human's side; a grilling session that answers its own questions has broken HITL) or **AFK** (agent alone). Types, each carrying a `wayfinder:<type>` label plus `hitl`/`afk`:

- **Grilling** (HITL, the default): resolve a decision via `/grilling` with the `/grill-with-gdd` discipline — glossary and GDD section updated inline.
- **Prototype** (HITL): raise the fidelity of the discussion — a cheap `/prototype` scene the human reacts to. Link the scene from the ticket.
- **Research** (AFK): read docs, APIs, or reference games; leave a linked markdown summary. For knowledge outside the repo.
- **Task** (HITL or AFK): manual work that blocks a *decision* — provisioning access, moving data, signing up for a service. The one type that does rather than decides; the answer records what was done and any facts later tickets depend on.

## Fog of war

The map is deliberately incomplete: don't chart what you can't yet see. **Fog or ticket?** — the test is whether you can state the question precisely *now*, not whether you can answer it now. Sharp question → ticket (even if blocked). Not yet phrasable → **Not yet specified**, written as loosely as the view allows; one patch of fog may graduate into several tickets, or none.

**Out of scope** is different from fog: work ruled beyond the destination. It never graduates. When an existing ticket turns out to sit past the destination, close it and leave one line in Out of scope (gist + why + link); it stays out of Decisions so far.

## GitHub operations

- **Labels** (create lazily): `gh label create "wayfinder:map" --color "#8B4513" 2>/dev/null || true` — same for `wayfinder:grilling|prototype|research|task`.
- **Map**: `gh issue create --label wayfinder:map --title "<effort name>"`.
- **Child ticket**: create the issue, then attach as a sub-issue of the map via the `gh api` sub-issues endpoint. Fallback if sub-issues misbehave: a task-list line in the map body + `Part of #<map>` atop the child.
- **Blocking**: native issue dependencies — `gh api --method POST repos/{owner}/{repo}/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where the blocker's **database id** comes from `gh api repos/{owner}/{repo}/issues/<n> --jq .id` (not the `#number`). Wire edges in a **second pass** after all tickets exist.
- **Claim**: `gh issue edit <n> --add-assignee @me` — the session's **first** write; the assignee is the claim. Open + unassigned = unclaimed.
- **Frontier**: open children with no open blockers (`issue_dependencies_summary.blocked_by == 0`) and no assignee.
- **Resolve**: post the answer as a comment → close the issue → append one Decisions-so-far line to the map.

## Invocation

Two modes. Either way, **never resolve more than one ticket per session.**

### Chart the map (loose idea)

1. **Name the destination** via `/grilling` — the destination fixes the scope, so it's settled first.
2. **Grill breadth-first** to surface the open decisions and first takeable steps — fan out, don't go deep. **If no fog surfaces**, the effort fits one session: skip the map, route to `/grill-with-gdd` → `/to-spec`.
3. **Create the map**, sketch the fog into Not yet specified.
4. **Create the specifiable tickets**, then wire blocking edges in a second pass.
5. Stop — charting is one session's work; do not also resolve tickets.

### Work the map (map # given)

1. Load the map — the low-res view, not every ticket body.
2. Choose the ticket: the user's, or the first frontier ticket. **Claim it before any work.**
3. Resolve it with its type's skill, zooming into related closed tickets on demand.
4. Record: resolution comment → close → Decisions-so-far line. Design decisions also land in the GDD section before the ticket closes.
5. Graduate any fog the answer sharpened into new tickets (create, then wire edges), clearing those patches from Not yet specified. Rule newly-exposed beyond-destination work out of scope. Update or delete tickets the decision invalidated.

Expect concurrent sessions: another agent may be working a different frontier ticket at the same time.
