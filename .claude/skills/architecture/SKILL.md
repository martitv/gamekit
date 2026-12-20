---
name: architecture
description: Find architecture friction in the game code and propose refactors toward deep modules (small interface, much behaviour, testable through the interface), then grill the one the user picks. Use when the user wants to improve the codebase structure, a module's interface, testability, or where a seam goes.
disable-model-invocation: true
---

Terms: deep module, interface, seam, adapter (Ousterhout, *A Philosophy of Software Design*; Feathers, *Working Effectively with Legacy Code*). Domain names come from `design/ubiquitous-language.md`.

## When

- The user asks to improve the structure of the code, or of one module.
- `/tdd` or `/implement` hits code that cannot be tested through its interface.

## Steps

1. **Scope.** Take the area the user names. Otherwise find hot spots in `git log --oneline`. Read `docs/decisions.md` and `docs/godot.md` for the area; do not re-argue recorded decisions without new information.
2. **Explore** with an Explore sub-agent. Look for shallow modules, concepts spread over many files, leaks across seams, code that cannot be tested through its interface.
3. **Report.** Write a self-contained HTML file to the OS temp dir (`architecture-review-<timestamp>.html`), open it and give the path. One card per candidate: files, problem, proposed change, benefit for tests, before/after diagram, strength (`Strong`, `Worth exploring`, `Speculative`). End with the top recommendation. A candidate that contradicts `docs/decisions.md` appears only if the friction justifies reopening it, marked as such. Do not propose interfaces yet. Ask which candidate to explore.
4. **Grill** the chosen candidate with `/grill --no-gdd`, except glossary terms: add new or sharpened terms to `design/ubiquitous-language.md`. To compare interfaces, spawn 3 sub-agents with different constraints (minimal interface, most flexible, simplest common case) and compare.

## Output

- The HTML report (not in the repo).
- New or changed glossary terms.
- If the user rejects a candidate for a reason a future review needs, offer one line in `docs/decisions.md` (what, why, date).
- The refactor itself goes through `/to-spec` or a ticket, not this skill.
