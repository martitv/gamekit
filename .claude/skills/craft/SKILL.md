---
name: craft
description: "How assets are made and get into this game, one page per craft - models and materials, animation, effects, audio, UI, levels. Use when a ticket builds or changes any of them. Usage: /craft <models|animation|vfx|audio|ui|levels>"
argument-hint: "<models|animation|vfx|audio|ui|levels>"
---

Read before you make something: the ticket's tier (`docs/tiers.md`), `design/style/master.md` with the guide of the craft, `docs/asset-conventions.md` (folders, ledger, credits, checks), then the page:

| Craft | Page | Style guide |
| --- | --- | --- |
| Models, materials, textures | [models.md](models.md) | `environment.md` for places |
| Rig, clips, clips in the game | [animation.md](animation.md) | `animation.md` |
| Effects | [vfx.md](vfx.md) | `vfx.md` |
| Sounds and music | [audio.md](audio.md) | `audio.md` |
| HUD, menus, icons | [ui.md](ui.md) | `ui.md` |
| Levels and layouts | [levels.md](levels.md) | `environment.md` |

T0 and T1 are primitives and placeholders: no generated assets, no rigs. Above that a reference is accepted first (`/reference`), and the result is judged in the game at gameplay distance (`/review-gate`). Make it ourselves or through a paid service, whichever comes out best and `design/direction.md` allows.
