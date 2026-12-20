---
name: game-ui-workflow
description: "Design and build HUDs, menus, icons and portraits in Godot from mockups on real game captures, with data binding and input checks. Use for any game interface work. Usage: /game-ui-workflow <issue>"
---

Input: the ticket, its tier and `design/style/ui.md`. `gk` = `uv run tools/gk.py`.

## Steps

1. List the information and actions the player needs. Do this before art.
2. Capture the game: `gk capture <scene>`. Use the same capture as the background for each proposal.
3. Make mockups on the capture. Register them with `gk ref add`. The user accepts one.
4. Build with Control nodes and one Theme. Define surface, type, spacing and selection values. Keep semantic colours for ownership, health and danger.
5. Bind values to runtime state. Buttons call existing commands. Show missing data as missing.
6. Put icons and panel art in `game/assets/ui/` at display size, with a `CREDITS.md` line. Run `gk import`.
7. Test: hover, pressed, disabled, focus, empty and overflow states. Narrow and wide aspect ratios. Long labels. Keyboard and controller focus. Pause and return. Write GUT tests for the logic. Run `gk test`.
8. Run `gk capture` and `/review-gate`.

## Output

Issue comment: theme path, asset map, captures, tested interactions, open choices.

## Gotchas

- An accepted browser mockup is a design decision, not integration.
- Do not invent a currency, timer or rule to fill a panel.
- A click on a panel must not reach the world. Set `mouse_filter` to Stop on panels. Read world input in `_unhandled_input`.
- Read timers and cooldowns from their system. Do not copy them into UI code.
- Nine-slice panels: check the corners at three sizes.
- Check icon alpha edges on light and dark backgrounds.
- Animated portraits: use the same crop as the still, keep a still fallback, limit concurrent players, release hidden views.
- Do not read back a texture each frame for a minimap.
- Keep existing UIDs and bindings when you update imported assets.
