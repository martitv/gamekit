---
name: to-spec
description: Synthesize the current conversation and its GDD section into a spec, published as a GitHub issue labelled spec. No interview; the decisions were made during grilling. Usage: /to-spec [GDD section]
argument-hint: [GDD section slug]
---

Turn the conversation into a spec. **Do not interview.** Grilling already happened (`/grill-with-gdd` or a `/wayfinder` map). If a load-bearing decision is unresolved, list it under Open questions, or route back to grilling if it blocks everything. Run in the same context window as the grilling.

1. **Read context.** `design/GDD.md`, the target section in `design/sections/`, `design/ubiquitous-language.md`. If the section's status is `Idea`, stop: specs are written against `In Design` or `Approved` sections.
2. **Confirm the seams.** Sketch where the feature will be tested: public component APIs, signals, observable node state. Prefer existing seams, as few and as high as possible. Check them with the user. This is the only question this skill asks.
3. **Set the target tier.** Propose the tier this spec builds to (`docs/tiers.md`), normally one above the section's current tier, and say what that excludes.
4. **Write and publish.** Body in a temp file, then `gh issue create --title "Spec: <feature>" --label spec --body-file <tmp>`:

```markdown
GDD section: `<slug>`
Target tier: T<n>

## Problem
[Player-experience problem. What is the game like without this?]

## Solution
[From the player's perspective, 2-4 sentences.]

## User stories
[Long numbered list: As a player, I want <x>, so that <y>.]

## Implementation decisions
[Durable decisions: data shapes, states, integration points, Godot constraints. No file paths or code,
except a prototype-derived snippet that encodes a decision more precisely than prose.]

## Testing decisions
[The confirmed seams. External behaviour only.]

## References
[Accepted reference ids this feature must match, per asset type. "None yet" blocks visual tickets above T0.]

## Out of scope

## Open questions
```

5. Suggest `/to-tickets <issue#>`, same context window.
