---
name: reference
description: "Get from an idea to an accepted picture, motion or sound reference and a look checklist in the GDD section. Use before visual or audio work above T0, for concept art and edits of it, or when a look is hard to put in words. Usage: /reference <section> <thing>"
argument-hint: "<GDD section slug> <what needs a reference>"
---

Inputs: section slug, thing. `gk` = `uv run tools/gk.py`. Flow details: [flows.md](flows.md).

Who picks (`design/direction.md`):

- **The craft has a Direction in its style guide:** you pick and accept, with the self-review below. Do not ask.
- **No Direction yet, or a new look for the whole game:** the director picks. Show 3-4 candidates, then write the Direction from their words.
- **Sound, feel:** you pick what lands; the director judges it later (`play`).

Claude makes every image. Never ask the director to draw.

## Self-review

Do this for each new take, in steps 3, 5 and 7, before it is accepted or the director sees it.

1. Read the take zoomed in next to its parent or the style authority, and at gameplay size.
2. Print what you see, worst first, as if someone else made it. Say what each changed part looks like to a person who does not know the request ("hair reads as a hood"), not what it was meant to be.
3. Check it against each rejection reason in `gk ref list <section>` and the notes in `design/compendium/<entity>.md`.
4. It fails if a changed part reads as something else, looks pasted on, differs from the paint around it, looks worse than its parent, or repeats a rejection reason. "Not visible at gameplay size" does not excuse a fail.
5. Fail: `gk ref set <section> <id> rejected --reason "Agent check: <what is wrong>"`. Do not present it as a candidate. After 2 failed tries, stop and report what does not work.

The requested change being present is not a pass. Better than your previous try is not a pass.

## Steps

1. **Brief.** Read the GDD section, `design/style/master.md`, the matching sub-guide and `gk ref list <section>`. Write 3 lines: what it is, what the player must read at gameplay distance, what it must not look like.
2. **Inputs.** First `gk lib find <words>` (also `--tag <entity>`): use what the Library holds before you make anything new, and file an entry under the thing with `gk lib tag <entity> <ids>`. Register a sketch, photo or game screenshot: `gk ref add <section> <id> <file-or-url> --kind sketch|inspiration --caption "<what to take>"`. Use it as edit input.
3. **Explore.** 3-4 candidates that vary one dimension. Everything that gets modelled: concept art from an image model first, with accepted pictures of the game as style input (paid through fal.ai when `design/direction.md` allows it: `images.md` in the `fal-ai-generation` skill says which model; without it, art and photos with a free licence). A render of our own model is no reference for that model: the gate would compare the work with itself. `gk land` refuses such a model. Layouts, effects and shaders may be explored ourselves: greybox, code study.

   | Thing | Flow |
   | --- | --- |
   | Object, character, effect, mood | Candidates that differ in one named thing: silhouette, construction, proportion or palette |
   | Exists as a greybox in the game | Paintover ([flows.md](flows.md)) |
   | Layout, map, structure | Plan: SVG or greybox capture, no image model |
   | Motion | [motion.md](motion.md) |
   | Sound | `audio.md` in the `craft` skill |
   | Character that gets modelled | [character-sheet.md](character-sheet.md), after the concept is accepted |

   Register each take: `gk ref add <section> <id> <file> --provider --model --prompt --job`.
4. **Pick.** Compare the candidates side by side with the style authority. For the director: show them with `gk gdd open`, ask which is closest and what is wrong with it.
   - Chosen: `gk ref set <section> <id> selected`.
   - Others: `gk ref set <section> <id> rejected --reason "<what is wrong in the image>"`.
   - "Not quite" with no reason: offer `gk markup` on the take, or 2 A/B variants.
   - Two rounds with no close take: go back to step 1.
5. **Edit.** Edit the selected take. Do not regenerate it from text. Each edit: new id, `--parent <previous id>`, one named change, and say what stays. No style adjectives: they redesign the thing. Do not draw faces, hair or anatomy with code (Pillow, OpenCV): it looks pasted on. Code is only for crops, comparison sheets and pasting a model output back in place.
6. **Accept.** It passes the self-review and follows the Direction, or the director says "that is it" (`--director`): `gk ref set <section> <id> accepted`. Then:
   1. Draft `## Look checklist` in the GDD section: 3-6 statements, each checkable in a still. Take them from the pick and the rejection reasons.
   2. Under "Look, sound and feel", write what to take from the reference and what to ignore.
   3. A verdict that came up before becomes a pattern (`gdd` skill, "Verdicts").
   4. `gk media push`. Commit the ledger and `design/media.jsonl`.
7. **Derive.** The page of the craft (`/craft`). Register derived takes with `--parent`.

## Gate

No work above T0 until the section has an accepted reference and a `## Look checklist`.
