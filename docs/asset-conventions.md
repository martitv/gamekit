# Asset conventions

Shared rules for every asset skill (`image-reference-workflow`, `fal-ai-generation`, `tripo-generation`, `blender-game-animation`, `game-vfx-workflow`, `game-audio-workflow` and the rest). `gk` means `uv run tools/gk.py`.

## Order of work

1. **Reference first.** Nothing visual or audible above T0 is built without an accepted reference in the section's ledger (`/reference`).
2. **Tier decides the effort.** Read `docs/tiers.md`. T0 and T1 use primitives and placeholders; do not generate assets for them.
3. **Style guide decides the look.** `design/style/master.md` plus the sub-guide for the craft, patterns included.
4. **Engine decides whether it works.** A finished generation job, a nice render or a valid export proves nothing about the game. Check it in a demo scene at gameplay distance (`/demo`), then `/review-gate`.

## Four separate facts

Keep these apart in ledgers, reports and comments. Never round one up to the next.

| State | Means |
| --- | --- |
| generated | A job finished and a file exists |
| agent-verified | A session or the review gate checked it against the brief |
| selected | A human picked it over alternatives; it may still change |
| accepted | A human said this is it |

## Where files go

| What | Where | In git |
| --- | --- | --- |
| Job receipts, raw downloads, scratch renders | `.gk/jobs/<provider>/<name>/` | no |
| Captures from the game | `.gk/captures/`, `.gk/review/<issue>/r<round>/` | no |
| Markup, paintover and plan scratch | `.gk/markup/`, `.gk/paintover/`, `.gk/plans/` | no |
| Takes worth showing: concepts, sheets, clips, sound candidates | `design/media/refs/<section>/` via `gk ref add` | no, shared with `gk media push` |
| Process snapshots | `design/media/devlog/<issue>/` via `gk snapshot` | no, shared the same way |
| Editable sources: `.blend`, high-poly, layered audio | `design/media/sources/<section>/`, then `gk media push` | no |
| Assets the game loads | `game/assets/<models|textures|audio|vfx|ui>/` | yes |

Every file in `game/assets/` gets a line in `game/assets/CREDITS.md`: path, source (provider and model, pack, or author), licence, issue number.

## The ledger

`gk ref add <section> <id> <file-or-url> [--caption --prompt --provider --model --job --parent]` registers a take as `candidate`.
It stores the file as `<id>-<content hash>`, so captures that are all called `clip.mp4` stay apart. A changed take is a new id and a new file, never a new version of the old file. `gk check` fails when two entries share a file, `gk media pull` keeps local files that were never pushed, and `gk media push` does not replace a shared reference.
`gk ref set <section> <id> selected|accepted|rejected [--reason]` records the decision. A rejection needs a concrete reason.
Ids are stable and never reused: `fireball-a`, then `fireball-a-v2` with `--parent fireball-a`.
The ledger for a style guide is named `style-<guide>`.

## Paid generation

- Each person uses their own keys from their own `.env`. A missing key means the skill stops and says which key, or offers another route.
- Say what a batch will roughly cost before submitting it. Small batches: three or four candidates.
- Save the job id the moment it is returned. A slow job is polled, never resubmitted.
- Download results before relying on a provider link.
- Prompts and model ids go in the ledger. Keys and signed URLs go nowhere.

## Godot-side checks

Before an asset counts as in the game:

- **Models**: `gk blender inspect -- <file>` for triangle count, size in metres (1 unit = 1 m, origin at the feet for characters, `-Z` forward after import), material and texture sizes. glb is the exchange format.
- **Textures**: power-of-two, no larger than the camera distance justifies. Normal maps OpenGL-style.
- **Animation**: clips named and listed with duration and loop flag; events as method tracks or signals fired from the real gameplay moment, not from a timer that happens to match.
- **Audio**: `.ogg` for music and long loops, `.wav` for short one-shots; routed to a named bus, never Master directly.
- **VFX**: built from Godot particles and shaders; generated images are textures and references, not the effect. Spawn, ownership and cleanup stated (see `game-vfx-workflow`).
- After adding files: `gk import`, then look at it in a demo scene.

## Headless Blender

Blender runs unattended through `gk blender <script> -- <args>` with scripts in `tools/blender/`. Add a script there for any operation worth repeating (decimate, re-origin, export clips) rather than doing it by hand twice. Interactive work through the Blender MCP is optional and per person (`gk blender-mcp install`). A skill must not assume it is connected.
