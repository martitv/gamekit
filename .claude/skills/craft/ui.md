# UI

Mock it up on a real capture of the game (`gk capture <scene>`, the same one for each proposal). You pick, inside `design/style/ui.md`; the layout of a whole new screen goes to the director when the guide does not cover it.

- Control nodes and one Theme. Semantic colours stay for ownership, health and danger. Icons and panel art in `game/assets/ui/` at display size.
- Bind to runtime state; read timers and cooldowns from their system, never a copy. Buttons call existing commands. Missing data shows as missing. No invented currency, timer or rule to fill a panel.
- A click on a panel must not reach the world: `mouse_filter` Stop on panels, world input in `_unhandled_input`.
- Nine-slice panels: check the corners at three sizes. Icon edges: on light and dark.
- Animated portraits: the same crop as the still, a still as fallback, few at once, released when hidden. No texture read-back each frame for a minimap.
- Keep UIDs and bindings when you replace imported assets.
- Check hover, pressed, disabled, focus, empty, overflow, long labels, narrow and wide screens, keyboard and controller focus, pause and return.
