---
name: reference
description: "Get from an idea to an accepted visual, motion or audio reference and a look checklist in the GDD section. Use before visual or audio work above T0, or when a person cannot describe a look in words. Usage: /reference <section> <thing>"
argument-hint: "<GDD section slug> <what needs a reference>"
---

Inputs: section slug, thing. `gk` = `uv run tools/gk.py`. Flow details: [flows.md](flows.md).

The person picks and marks. Claude makes every image. Do not ask the person to draw.

## Steps

1. **Brief.** Read the GDD section, `design/style/master.md`, the matching sub-guide and `gk ref list <section>`. Write 3 lines: what it is, what the player must read at gameplay distance, what it must not look like. Get a yes.
2. **Inputs.** Register the person's sketch, photo or game screenshot: `gk ref add <section> <id> <file-or-url> --kind sketch|inspiration --caption "<what to take>"`. Use it as edit input.
3. **Explore.** 3-4 candidates that vary one dimension. State the cost before a paid batch (`fal-ai-generation`).

   | Thing | Flow |
   | --- | --- |
   | Object, character, effect, mood | Concept batch (`image-reference-workflow`) |
   | Exists as a greybox in the game | Paintover |
   | Layout, map, structure | Plan: SVG or greybox capture, no image model |
   | Motion / sound | `motion-reference-workflow` / `game-audio-workflow` |

   Register each take: `gk ref add <section> <id> <file> --provider --model --prompt --job`.
4. **Pick.** Show the candidates side by side (`gk gdd open`). Ask which is closest and what is wrong with it.
   - Chosen: `gk ref set <section> <id> selected`.
   - Others: `gk ref set <section> <id> rejected --reason "<what is wrong in the image>"`.
   - "Not quite" with no reason: offer `gk markup` on the take, or 2 A/B variants.
   - Two rounds with no close take: go back to step 1.
5. **Edit.** Edit the selected take. Do not regenerate it from text. Each edit: new id, `--parent <previous id>`, one named change.
6. **Accept.** On "that is it": `gk ref set <section> <id> accepted`. Then:
   1. Draft `## Look checklist` in the GDD section: 3-6 statements, each checkable in a still. Take them from the pick and the rejection reasons. Get a yes.
   2. Under "Look, sound and feel", write what to take from the reference and what to ignore.
   3. Run `/style-guide` to check for a repeat verdict.
   4. `gk media push`. Commit the ledger and `design/media.jsonl`.
7. **Derive.** Read `docs/asset-conventions.md`. Use the asset skill for the thing. Check its MCP, CLI or key first. Register derived takes with `--parent`.

## Gate

No work above T0 until the section has an accepted reference and a `## Look checklist`.

## Output

Ledger `design/refs/<section>.jsonl`, media, look checklist in the GDD section.
