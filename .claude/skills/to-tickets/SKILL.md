---
name: to-tickets
description: "Break a spec into vertical-slice ticket issues, each with one tier, area labels, afk|hitl and native blocking edges. Use after /to-spec. Usage: /to-tickets <spec issue #>"
argument-hint: "<spec issue number>"
---

No plan file. Decisions live in the spec. Order lives in the blocking edges. Body format and `gh api` commands: [TEMPLATES.md](TEMPLATES.md).

## Steps

1. `gh issue view <n>`. No argument: use the spec in the conversation. No spec there: list `gh issue list --label spec` and ask.
2. Read `design/ubiquitous-language.md`, the GDD section, `docs/tiers.md`. Read the code the feature touches. A prefactor that makes the change easy is the first ticket.
3. Draft the slices:
   - Each slice is a narrow, complete path through all layers (logic, scene, UI, data). No horizontal slices.
   - Each slice is demoable or verifiable alone and fits one fresh context window.
   - Slice 1 is the tracer bullet: the thinnest working path, at T0.
   - One tier per ticket. T1 to T2 is a new ticket, blocked by the T1 ticket.
   - Make tickets above T1 only for `feel-critical` sections or on request. Else stop at the spec's target tier.
   - Visual and audio tickets above T0 name the accepted reference id. None: make a `hitl` ticket "Reference for <thing>" (`/reference`) and block on it.
   - Prefer a wide frontier to a false chain.
   - `hitl`: needs a feel judgment or decision during the work. `afk`: fully specified and objectively verifiable. Propose; the user confirms `afk`.
   - A wide mechanical refactor: expand, migrate in batches, contract.
4. Show a numbered list: Title, Tier, Area, AFK/HITL, Blocked by, What it delivers. Change it until the user approves.

## Gate

Make no issues before approval.

## Output

1. Make the issues in dependency order. Write each body to a temp file and pass `--body-file`.
2. Attach each as a sub-issue of the spec. Wire the blocking edges.
3. Print the report from TEMPLATES.md.
4. Tell the user: work the frontier with `/claim <n>`, then `/implement <n>`, one ticket per context window.
