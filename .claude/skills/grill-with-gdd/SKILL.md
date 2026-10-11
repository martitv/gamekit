---
name: grill-with-gdd
description: Grill the user about a feature or design with the GDD and glossary open, landing decisions in the design docs as they crystallize. The front door for feature work; run it before /to-spec. Use when sparring on a feature headed for implementation, or whenever design decisions worth keeping are being made.
---

Run a `/grilling` session with the design docs open. What gets decided here must survive the conversation.

## Before the first question

Read `design/GDD.md`, `design/ubiquitous-language.md` and the section(s) the topic touches. No section yet: create it from `design/sections/_template.md` with status `Idea`. Use canonical terms in every question.

## During the session

- **Test against the pillars.** A decision that fights a pillar in `design/GDD.md` gets called out, not absorbed.
- **Challenge against the glossary.** A term used differently from `design/ubiquitous-language.md` is questioned on the spot.
- **Sharpen fuzzy language.** Propose a precise canonical term and get it confirmed.
- **Stress-test with concrete play moments** that force the boundaries between concepts.
- **Cross-reference GDD and code.** Surface contradictions rather than absorbing them.
- **Ask what it should look, sound and feel like, and ask for an example.** "Like X in game Y" becomes a link reference: `uv run tools/gk.py ref add <section> <id> <url> --caption "..."`. Words alone are a weak spec for feel; note where a `/reference` pass is needed.
- **Ask whether it is feel-critical.** Only mechanics the game dies without get `feel_critical: true`.
- **Write as you go.** Update the glossary and the section file the moment something resolves. Advance the section's `status` when it earns it.

## When done

The user confirms shared understanding. Then `/to-spec` in the same context window, or `/reference` first when the feature is visual and has no accepted reference. If the effort is too big for one session, stop and suggest `/wayfinder`.
