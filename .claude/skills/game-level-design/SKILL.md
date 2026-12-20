---
name: game-level-design
description: "Plan a level as a reviewable top-down map, then build the accepted plan in Godot with scale, navigation and route checks. Use for layouts, encounter placement and terrain. Usage: /game-level-design <section>"
---

Input: the section, the ticket tier and `design/style/environment.md`. `gk` = `uv run tools/gk.py`.

## Steps

1. Get the play goal, camera, character sizes and speeds, and navigation limits from the GDD and code.
2. Existing level: record a snapshot (scene path, git revision, units, axes, object ids). New level: mark the baseline as a proposal.
3. Draw a top-down plan as an image. Layers: terrain, passable area, obstacles, cover, objectives, markers. Give the cell size in metres. Give markers stable ids.
4. Check routes, chokepoint widths, clearances and travel distances against real character sizes and speeds.
5. Register the plan: `gk ref add <section> <id> <file> --caption "<revision>"`. The user accepts it.
6. Build to the tier (`docs/tiers.md`). Write a manifest: plan revision, coordinates, scene nodes.
7. Check in Godot: dimensions, colliders, navigation bake, spawns, camera bounds.
8. Walk the main routes in a demo scene (`/demo`). Run `gk capture`. Above T0, run `/review-gate`.

## Output

The plan image and its ledger id, the built scene, the manifest, captures, open choices.

## Gotchas

- Keep user edits separate from generated layers. A regeneration must not overwrite a user draft.
- If the scene changed after the snapshot, reject the plan. Make a new snapshot.
- A rebuild must not overwrite authored scenes or manual edits.
- Ground colour is not navigation data. Water, road and tree cover can have different rules.
- Count, capacity and starting occupants are different values. Keep them apart.
- A 2D simulation compares routes only under its assumptions. It does not prove navigation, combat or balance.
- New level: use the accepted lighting and materials. Do not change the look of the game.
