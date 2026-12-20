---
name: architecture
description: "Find architecture friction in the game code, propose refactors toward deep modules, then grill the one the user picks. Use when the user wants better structure, interfaces or testability, or code is not testable through its interface."
disable-model-invocation: true
---

Terms: deep module, interface, seam, adapter (Ousterhout, *A Philosophy of Software Design*; Feathers, *Working Effectively with Legacy Code*). Domain names from `design/ubiquitous-language.md`.

Start when the user asks, or when `/tdd` or `/implement` finds code that cannot be tested through its interface.

## Steps

1. Scope: the area the user names. Else find hot spots in `git log --oneline`. Read `docs/decisions.md` and `docs/godot.md` for the area. Do not argue a recorded decision again without new information.
2. Explore with an Explore sub-agent: shallow modules, one concept spread over many files, leaks across seams, code not testable through its interface.
3. Write a self-contained HTML report to the OS temp dir (`architecture-review-<timestamp>.html`). Open it and give the path. One card per candidate: files, problem, proposed change, test benefit, before/after diagram, strength (`Strong`, `Worth exploring`, `Speculative`). End with the top recommendation.
   - Show a candidate that contradicts `docs/decisions.md` only if the friction justifies a new discussion. Mark it.
   - Do not propose interfaces yet.
4. Ask which candidate to explore.
5. Grill it with `/grill --no-gdd`. Exception: add new or sharper terms to `design/ubiquitous-language.md`. To compare interfaces, start 3 sub-agents with different constraints (minimal interface, most flexible, simplest common case).

## Output

- The HTML report, outside the repo.
- New or changed glossary terms.
- Candidate rejected for a reason a later review needs: offer one line in `docs/decisions.md` (what, why, date).
- The refactor goes through `/to-spec` or a ticket. Not this skill.
