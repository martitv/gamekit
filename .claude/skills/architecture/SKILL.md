---
name: architecture
description: "Code health - find where the game code is hard to change, turn shallow modules into deep ones, land the best refactor. Run it yourself every tenth merged pull request that touches game code or tools, when code cannot be tested through its interface, or when asked. Usage: /architecture [area]"
argument-hint: "[area or pain point]"
---

After Matt Pocock's `improve-codebase-architecture` and `codebase-design` (github.com/mattpocock/skills, MIT). `gk` = `uv run tools/gk.py`. Domain names from `design/ubiquitous-language.md`.

## Terms

Use these words, not component, service, API or boundary.

- **Module**: anything with an interface and an implementation: a function, class, scene or folder.
- **Interface**: all a caller must know to use it: signatures, order of calls, invariants, errors, settings.
- **Deep**: much behaviour behind a small interface. **Shallow**: the interface is nearly as complex as what is behind it.
- **Seam**: where behaviour can change without editing there. One adapter is a hypothetical seam, two make it real.
- **Leverage**: what callers gain from depth. **Locality**: change, bugs and knowledge sit in one place.
- **Deletion test**: imagine the module gone. The complexity disappears: it was a pass-through. It comes back in every caller: it earns its place.

## Steps

1. **Scope.** The area you were given. Else the hot spots, where a refactor pays off: `git log --since="3 weeks ago" --name-only --format= -- game/scripts tools | sort | uniq -c | sort -rn | head -30`. Leave out files that an `in-progress` issue touches. Read `docs/decisions.md` and `docs/godot.md`. Do not reopen a recorded decision unless the friction is real; say so when you do.
2. **Explore.** Read the code as somebody who has to change it. Note friction:
   - one concept needs many small files open at once
   - shallow modules, pass-throughs, the same rule in several places
   - pure functions split out for tests while the bugs sit in how they are called
   - modules that reach through each other's seams
   - code that is untested, or hard to test through its interface
3. **Candidates.** 2-5, best first. Each: files, problem, change, what gets easier to test, `Strong`, `Worth exploring` or `Speculative`. Write them in an issue titled "Architecture: <area>, <date>" (labels `ticket`, `area:tooling` or `area:gameplay`, tier `T0`).
4. **Pick one.** The top `Strong` one. None is `Strong`: write that in the issue, close it, stop. Code health that finds nothing is a good result.
5. **Design it twice.** Write two interfaces that really differ: the smallest possible one, and the one easiest for the most common caller. Compare depth, locality and where the seam is. Take the better one, or a mix.
6. **Refactor.** Claim the issue (`/implement`, "Claim"). Behaviour does not change:
   - Tests that hold the behaviour first, at the new interface. Then move the code behind it in small commits.
   - Delete the tests of the shallow parts once the new ones cover them: replace, do not layer.
   - Before and after: the same `gk test`, and a capture of a scene that uses it (`gk capture`).
   - More than about 400 changed lines: split it into tickets, land the first.
7. **Measure**: `gk hood add "<what one notices>" --kind code`, then `gk hood measure` (waits until no tests run). Commit `design/hood.jsonl` before the last `gk test`.
8. **Land** with `/done`. Pull request title starts with "Architecture:"; `/done` counts from it.

## Output

The issue with the candidates, one landed refactor or the reason for none, new terms in the glossary. A candidate rejected for a reason that a later review needs: one line in `docs/decisions.md`.

## Gotchas

- A refactor that also changes how the game plays is two pull requests.
- Moving code to more files is not depth. Fewer things to know is.
