# Asset conventions

Shared rules for everything made for the game (`/craft`, `/reference`, `/fal-ai-generation`). `gk` means `uv run tools/gk.py`.

## Order of work

1. **Reference first.** Nothing visual or audible above T0 is built without an accepted reference in the section's ledger (`/reference`).
2. **Tier decides the effort.** Read `docs/tiers.md`. T0 and T1 use primitives and placeholders; do not generate assets for them.
3. **Style guide decides the look.** `design/style/master.md` plus the sub-guide for the craft, patterns included.
4. **Engine decides whether it works.** A finished generation job, a nice render or a valid export proves nothing about the game. Check it in a demo scene at gameplay distance, then `/review-gate`.

## Four separate facts, and who said it

Keep these apart in ledgers, reports and comments. Never round one up to the next.

| State | Means |
| --- | --- |
| generated | A job finished and a file exists |
| agent-verified | A session or the review gate checked it against the brief |
| selected | Picked over alternatives; it may still change |
| accepted | This is it |

The ledger also keeps who judged (`judge`): `ai` or `director`.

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
Made from a reference: the source names its id in backticks, the last one before the asset (`(from `door-sheet`)`). `gk trace <file>` walks from there back to the first picture, so what the director dislikes in the game is found and fixed where it went wrong. Derived takes need `--parent` for the same reason.

## The ledger

`gk ref add <section> <id> <file-or-url> [--caption --prompt --provider --model --job --parent]` registers a take as `candidate`.
It stores the file as `<id>-<content hash>`, so captures that are all called `clip.mp4` stay apart. A changed take is a new id and a new file, never a new version of the old file. `gk check` fails when two entries share a file, `gk media pull` keeps local files that were never pushed, and `gk media push` does not replace a shared reference.
`gk ref set <section> <id> selected|accepted|rejected [--reason]` records the decision. A rejection needs a concrete reason. It is recorded as an AI verdict. Add `--director` only to write down what the director said. An AI verdict cannot replace one of the director.
Ids are stable and never reused: `fireball-a`, then `fireball-a-v2` with `--parent fireball-a`.
The ledger for a style guide is named `style-<guide>`.

## Paid generation

Only when "Paid generation" in `design/direction.md` says so, up to the sum it names.

- Each person uses their own keys from their own `.env`. A missing key means the skill stops and says which key, or offers another route.
- Look up what a batch will roughly cost before submitting it, and write what it did cost on the ticket. Small batches: three or four candidates.
- Save the job id the moment it is returned. A slow job is polled, never resubmitted.
- Download results before relying on a provider link.
- Prompts and model ids go in the ledger. Keys and signed URLs go nowhere.

## Godot-side checks

Before an asset counts as in the game:

- **Models**: `gk blender inspect -- <file>` for triangle count, size in metres (1 unit = 1 m, origin at the feet for characters, `-Z` forward after import), material and texture sizes. glb is the exchange format.
- **Textures**: power-of-two, no larger than the camera distance justifies. Normal maps OpenGL-style. How they are stored is not yours to set: `gk import` runs `tools/textures.py`, which keeps a picture several models carry once, stores painted ones as WebP 0.95 and takes out a roughness map that says one thing. One that suffers from it goes in `lossless` in `kit.json`.
- **Animation**: clips named and listed with duration and loop flag; events as method tracks or signals fired from the real gameplay moment, not from a timer that happens to match.
- **Audio**: `.ogg` for music and long loops, `.wav` for short one-shots; routed to a named bus, never Master directly.
- **VFX**: built from Godot particles and shaders; generated images are textures and references, not the effect. Spawn, ownership and cleanup stated (`/craft vfx`).
- After adding files: `gk import`, then look at it in a demo scene.

## A thing or a person from concept art

- Look at the very picture that goes to the mesh maker: one thing, whole, alone. With a second rock behind the first the mesh has two lumps.
- A simple hard shape is quicker by script: a hull of a few corners with painted stone on each facet.
- What flies has to look the same whichever way it goes: seen from its nose anything is a ball.
- Know how many centimetres one pixel is at the game's distance. Stains and stripes smaller than that are noise: make them larger. Below some 40 pixels no paint makes a face: change where the person stands, not the colours.
- Seen from above, a brim, a fringe or a bowed head eats the face. First ask what makes this one who it is, and see to it that it shows in the real game in every move.
- Judge beside the player and another body, in a picture as large as a player's screen.
