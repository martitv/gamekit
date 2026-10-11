---
name: review
description: Analyze GDScript files for quality, best practices, code smells, extensibility, and Godot 4 documentation compliance. Use when reviewing a file, a diff, a category of issues, or the entire codebase before a commit or PR — or to check a slice against its issue's acceptance criteria.
argument-hint: [res://path/to/Script.gd | diff [<ref>] | #<issue> | refactoring | structure | optimization | patterns | bestpractices | smells | extensibility]
---

Read-only code review of GDScript files in the `game/` project. **No mutations.** Do not edit files.

## Scope

| Input | Scope |
|-------|-------|
| *(empty)* or `all` | All `.gd` scripts, all categories |
| Path ending in `.gd` | Single file, all categories |
| `diff [<ref>]` | Only `.gd` files changed since `<ref>` (`git diff <ref>...HEAD` + working tree), all categories. No ref → uncommitted changes vs `HEAD`; if the tree is clean, ask for a fixed point. |
| `#<issue>` | Implies diff mode; adds the **Spec axis** — check the diff against the issue's acceptance criteria |
| Category keyword | All scripts, that category only |

Inputs combine: `diff HEAD~3 #42 smells`.

Categories: `refactoring`, `structure`, `optimization`, `patterns`, `bestpractices`, `smells`, `extensibility`

---

## Phase 1 — Gather

1. List the in-scope `.gd` files (Glob under `game/`, skipping `addons/`). In diff mode, pin the file list first: `git diff <ref>...HEAD --name-only` plus `git status` for working-tree changes; confirm the ref resolves and the diff is non-empty before reviewing.
2. Read each in-scope script. If a `#<issue>` was given, fetch it (`gh issue view <n>`) and extract its acceptance criteria for the Spec axis.
3. Read `game/project.godot` (autoloads, settings, input map).
4. For scripts with matching `.tscn` files, read the scene file.
5. Where API usage is in doubt, verify it against the Godot 4.7 docs rather than from memory.

---

## Phase 2 — Analyze

### Refactoring & Code Reuse *(highest priority)*
- Duplicated values — constants defined in multiple places instead of one source of truth
- Duplicated logic — same pattern copy-pasted across files (extract to shared function or component)
- Functions longer than ~40 lines
- Magic numbers (unnamed literals, except 0/1/-1) — define as constants
- Dead code: unreachable branches, unused variables, unused functions
- Inconsistent naming (snake_case for vars/functions, PascalCase for classes/nodes)

### Structure
- Scripts reaching deep into sibling/parent trees via hardcoded node paths
- Separation of concerns — one script doing too many unrelated jobs
- Component extraction: inline logic that belongs in `res://scripts/components/`
- Circular dependencies

### Optimization
- `_process` vs `_physics_process` — use physics process for anything affecting CharacterBody movement
- Per-frame allocations: `Array`/`Dictionary` created every frame, group queries every frame
- Signal vs polling — repeated checks in `_process` that should be signals
- Heavy work in `_ready` that could be deferred

### Patterns
- **State machine:** `enum State`, `_transition()`, `_on_state_enter()`, `_on_state_exit()` — does it follow the project convention?
- **Component pattern:** Components in `res://scripts/components/` — self-contained, signal-based, no direct parent references
- Typed signals and typed variables throughout
- `preload` for resources used at startup; `load` for runtime-loaded resources

### Best Practices *(Godot 4 docs-verified)*
- API usage follows Godot 4 recommendations (check docs for key classes)
- Deprecated APIs flagged
- Signal connection timing and typing follows docs guidance
- `call_deferred` used appropriately

### Code Smells *(Fowler baseline — always judgement calls, never hard violations)*

Each smell reads *what it is* → *fix*. A documented project convention overrides the baseline; skip anything tooling already enforces.

- **Mysterious Name** — a function/variable/type whose name doesn't reveal what it does. → rename; if no honest name comes, the design's murky.
- **Duplicated Code** — the same logic shape in more than one place. → extract the shared shape, call it from both.
- **Feature Envy** — a method reaching into another node/component's data more than its own. → move the method onto the data it envies.
- **Data Clumps** — the same few fields/params always travelling together. → bundle into a Resource or small class, pass that.
- **Primitive Obsession** — an `int`/`String` standing in for a domain concept. → give the concept its own type (enum, Resource).
- **Repeated Switches** — the same `match`/`if`-cascade on the same type recurring across files. → polymorphism, or one lookup both sites share.
- **Shotgun Surgery** — one logical change forcing scattered edits across many files. → gather what changes together into one module.
- **Divergent Change** — one script edited for several unrelated reasons. → split so each script changes for one reason (component extraction).
- **Speculative Generality** — abstraction or hooks for needs no GDD section names. → delete; inline back until a real need shows. (See the extensibility category for the flip side.)
- **Message Chains** — long `a.b.c.d` navigation the caller shouldn't depend on. → hide the walk behind one method or signal.
- **Middle Man** — a class that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest** — a subclass ignoring or overriding most of what it inherits. → drop the inheritance, use composition (a component).

### Extensibility & Roadmap-Readiness

The game grows along **content axes** — enemy, villager, building, resource, weapon, wave. These must stay open: adding one more type of any of them should mean adding a data resource (à la `BuildingData`) and at most one registration point — never editing logic across the systems that consume them.

- **The one-more-type test** — for each content axis the reviewed code touches, ask: what would adding one more `<X>` require? Every file that needs editing besides the new data file is a finding.
- Type dispatch in consumers — `match`/`if` cascades on a type enum or name string (`if building_name == "farm"`) inside systems. → behavior/values belong in the data resource or a per-type scene.
- Hardcoded per-type tuning in logic. → move to the data resource.
- **Roadmap-readiness** — skim GDD sections (`design/GDD.md` index) with status `In Design`/`Approved` that touch the reviewed area; flag structures a promised feature would force to be rewritten.
- **The GDD is the arbiter** vs Speculative Generality: build the open seam when the GDD promises more of that axis (it always promises more enemies, buildings, resources); do **not** add hooks for features no GDD section names.

---

## Phase 3 — Report

```
# Code Review Report

**Scope:** <what was reviewed>
**Findings:** X critical, Y warnings, Z info

---

## CRITICAL

### [C1] <Short title>
**File:** `res://path/to/file.gd` lines XX–YY
**Category:** <category>
```gdscript
<relevant snippet, 1–5 lines>
```
**Issue:** <what's wrong>
**Suggestion:** <concrete fix>

---

## WARNING
### [W1] ...

## INFO
### [I1] ...

---

## Spec (only when #<issue> given)
- [ ] <acceptance criterion> — met / partial / missing (evidence: file:line)
- Scope creep: <behaviour in the diff the issue didn't ask for, or "none">

---

## Summary
<overall health, top priorities, any positive patterns>
```

The Spec axis is deliberately separate from the code-quality findings — don't merge or rerank across them: clean code implementing the wrong thing and messy code implementing the right thing are different failures, and one must not mask the other.

Severity:
- **CRITICAL** — bugs, broken contracts, data corruption risk
- **WARNING** — code smells, pattern violations, refactoring opportunities
- **INFO** — minor style, nice-to-haves

Omit sections with no findings. Number sequentially: C1 C2... W1 W2... I1 I2...
