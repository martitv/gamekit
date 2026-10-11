---
name: to-tickets
description: Break a spec (or the current conversation) into tracer-bullet vertical-slice GitHub issues, each with a tier, area, afk|hitl and native blocking edges. Usage: /to-tickets <spec issue #>
argument-hint: <spec issue number>
---

Break a spec into **tickets**: vertical slices, each declaring the tickets that block it, published as GitHub issues. No plan file: decisions live in the spec, sequencing in the blocking edges.

## 1. Gather context

1. The spec: `gh issue view <n>`. No argument: work from the conversation; if there is no spec in context, list `gh issue list --label spec` and ask.
2. `design/ubiquitous-language.md`, the GDD section, `docs/tiers.md`.
3. Skim the code the feature touches. A prefactor that makes the change easy becomes the first ticket.

## 2. Draft the slices

- Each slice cuts a narrow but complete path through every layer (logic, scene, UI, data). Never a horizontal slice of one layer.
- A finished slice is demoable or verifiable on its own, and fits one fresh context window.
- The first slice is the tracer bullet: the thinnest working path, at **T0**.
- **One tier per ticket.** Raising a feature from T1 to T2 is its own ticket, blocked by the T1 one. Do not write a ticket that builds and polishes.
- **Polish waits.** Tickets above T1 are only created for `feel-critical` sections, or when the user asks for that pass. Everything else stops at the spec's target tier.
- Visual and audio tickets above T0 name the accepted reference id they must match. No accepted reference: create a `hitl` ticket "Reference for <thing>" (worked with `/reference`) and block on it.
- Give each ticket its **blocking edges**. Prefer a wide frontier over a false chain.
- **HITL or AFK.** `hitl`: needs a feel judgment or decision mid-implementation. `afk`: fully specified and objectively verifiable. Propose the classification; the user confirms `afk`, since it lets a session land work unattended.
- A wide mechanical refactor is sequenced expand, migrate (in batches), contract.

## 3. Quiz the user

Numbered list, per ticket: **Title**, **Tier**, **Area**, **AFK/HITL**, **Blocked by**, **What it delivers**. Iterate until approved. **Create no issues before approval.**

## 4. Publish

Create in dependency order, body via `--body-file` from a temp file, labels `ticket` + tier + `area:*` + `afk|hitl` + priority (default `P2`), plus `feel-critical` where the section is:

```markdown
## Parent

Spec: #<n>
GDD section: `<slug>`
Tier: T<n>

## Goal

[The end-to-end behaviour this ticket makes work, from the player's perspective. No method names or file paths.]

## Acceptance

- [ ] [observable, testable outcome]

## Reference

[Accepted reference id(s), or "n/a"]

## Touches

[Scenes, scripts and systems this will edit. Parallel sessions read this for collisions.]

## Out of scope

- [what this tier deliberately leaves rough]
```

Then wire the edges:

- Sub-issue of the spec via the `gh api` sub-issues endpoint (the Parent line is the fallback).
- Native blocking: `gh api --method POST repos/{owner}/{repo}/issues/<child>/dependencies/blocked_by -F issue_id=<blocker database id>` (id from `gh api repos/{owner}/{repo}/issues/<n> --jq .id`). Fallback: a `Blocked by: #n` line at the top of the body.

## 5. Report

```
Created N tickets:
  #<n> <title> [T0, area:x, AFK] - blocked by <#n | nothing>
Frontier: #<n>, #<n>
```

Work the frontier with `/claim <n>` then `/implement <n>`, one ticket per context window.
