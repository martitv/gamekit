---
name: wayfinder
description: "Plan an effort too big for one session as a GitHub map of decision tickets, one ticket per session. Use for a new pillar or a very large feature that /grill cannot settle in one sitting. Usage: /wayfinder [map #]"
---

Plan only. Do not build. Issue bodies, fog and out-of-scope rules, `gh` commands: [MAP.md](MAP.md).

- The map is one issue labelled `wayfinder:map`. Tickets are its sub-issues.
- The map is an index. A decision lives in its ticket and the GDD; the map has a one-line gist and link. Find open tickets by query.
- Put a resolved design decision in the GDD section before the ticket closes. Usual destination: sections reach `Approved` and a spec is writable.
- In text for humans, name maps and tickets by linked title, not bare `#42`.

One question per ticket, sized to one session:

| `wayfinder:` type | Mode | Resolve with |
| --- | --- | --- |
| grilling | `hitl` (default) | `/grill`. Never answer the human's side |
| prototype | `hitl` | `/prototype`. Link the scene |
| research | `afk` | Linked markdown summary of docs, APIs, reference games |
| task | `hitl` or `afk` | Manual work that blocks a decision. Record what you did |

## Chart a map (no map # given)

1. Settle the destination with `/grill`.
2. Grill breadth first for open decisions and first steps. No fog: skip the map. Use `/grill`, then `/to-spec`.
3. Make the map. Write fog into Not yet specified.
4. Make the tickets. Then wire blocking edges in a second pass.
5. Stop. Do not resolve tickets in this session.

## Work a map (map # given)

Resolve max one ticket per session. Other sessions can work other frontier tickets in parallel.

1. Load the map, not each ticket body.
2. Take the user's ticket or the first frontier ticket. Claim it before other work.
3. Resolve it with the skill for its type.
4. Comment the resolution, close the ticket, add one Decisions-so-far line to the map, update the GDD.
5. Make new tickets from fog the answer made clear. Mark new out-of-scope work. Update or delete tickets the answer made wrong.

## Gate

The map is done when no decision is left before building. Then: `/to-spec`, `/to-tickets`, `/implement`.
