---
name: to-spec
description: "Turn the current conversation and its GDD section into a spec issue labelled spec. No interview; grilling made the decisions. Use after /grill or a wayfinder map. Usage: /to-spec [GDD section]"
argument-hint: "[GDD section slug]"
---

Run in the same context window as the grilling. Do not interview. An unresolved decision goes under Open questions. If it blocks all work, go back to `/grill`.

## Steps

1. Read `design/GDD.md`, the section in `design/sections/`, `design/ubiquitous-language.md`. Section status is `Idea`: stop. Specs need `In Design` or `Approved`.
2. Propose the test seams: public component APIs, signals, observable node state. Use existing seams. Use few, high seams. Confirm them with the user. This is the only question.
3. Propose the target tier (`docs/tiers.md`), normally one above the section's current tier. State what it excludes.
4. Write the body below to a temp file. `gh issue create --title "Spec: <feature>" --label spec --body-file <tmp>`.

```markdown
GDD section: `<slug>`
Target tier: T<n>

## Problem
[Player-experience problem. The game without this.]

## Solution
[Player's view, 2-4 sentences.]

## User stories
[Numbered: As a player, I want <x>, so that <y>.]

## Implementation decisions
[Data shapes, states, integration points, Godot constraints. No file paths or code,
except a prototype snippet that states a decision more exactly than text.]

## Testing decisions
[The confirmed seams. External behaviour only.]

## References
[Accepted reference ids per asset type. "None yet" blocks visual tickets above T0.]

## Out of scope

## Open questions
```

## Output

The spec issue. Suggest `/to-tickets <issue#>` in the same context window.
