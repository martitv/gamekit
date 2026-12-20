---
name: wayfinder
description: Plan an effort too big for one session as a map of decision tickets on GitHub, resolved one ticket per session until nothing is left to decide. Use for a new pillar or a huge feature (co-op, meta-progression), not for work /grill can settle in one sitting.
---

Plan, do not build. Each ticket resolves one decision. The map is done when nothing is left to decide before building; then hand off to `/to-spec` → `/to-tickets` → `/implement`.

The GDD stays the source of truth. A design decision resolved by a ticket goes into the GDD section before the ticket closes. The usual destination: the sections reach `Approved` and a spec can be written.

In text for humans, refer to maps and tickets by linked title, not bare `#42`.

Issue body formats and `gh` commands (labels, sub-issues, blocking edges, claim, frontier): [MAP.md](MAP.md).

## The map

One issue labelled `wayfinder:map`; tickets are its sub-issues. The map is an index: a decision lives in its ticket (and the GDD), the map only gists and links. Open tickets are found by query, not listed.

- **Not yet specified:** in-scope fog. A question you can state precisely now is a ticket, even if blocked; one you cannot is fog.
- **Out of scope:** work beyond the destination. Never graduates. A ticket found to be out of scope is closed with one line here.

## Tickets

One question per ticket, sized to one session. Each is `hitl` or `afk`, with a `wayfinder:<type>` label:

| Type | Mode | Resolve with |
| --- | --- | --- |
| grilling | HITL (default) | `/grill`; the agent never answers the human's side |
| prototype | HITL | `/prototype`; link the scene |
| research | AFK | linked markdown summary of docs, APIs, reference games |
| task | HITL or AFK | manual work that blocks a decision; record what was done |

## Chart the map (loose idea)

1. Settle the destination with `/grill`.
2. Grill breadth-first for open decisions and first steps. No fog: skip the map, use `/grill` → `/to-spec`.
3. Create the map; write fog into Not yet specified.
4. Create the tickets, then wire blocking edges in a second pass.
5. Stop. Do not resolve tickets in the same session.

## Work the map (map # given)

Never resolve more than one ticket per session. Other sessions may work other frontier tickets at the same time.

1. Load the map, not every ticket body.
2. Take the user's ticket or the first frontier ticket. Claim it before any work.
3. Resolve it with its type's skill.
4. Record: resolution comment, close, one Decisions-so-far line in the map, GDD updated.
5. Turn fog the answer sharpened into new tickets; mark new out-of-scope work; update or delete invalidated tickets.
