# gamekit: original plan

Written before the kit was built. Kept for the reasoning; `docs/spikes.md` tracks what is still unproven.

Template repo that gets a group of friends, each running Claude Code, from "idea decided today" to a
playable, well-documented Godot game. Target: ready by December 2026.

## Decisions

| Topic | Decision |
| --- | --- |
| Engine | Godot 4.7, 3D. GDScript first, C# only when needed |
| Team | All devs, each with own Claude Code. Windows mostly, macOS must work |
| Game concept | Decided in December. Skeleton stays game-agnostic |
| Packaging | One template repo. Skills/hooks checked in under `.claude/`. No plugin, no desktop app |
| Scripts/hooks | Python via `uv`. Nothing PowerShell-only. Godot/Blender paths from env |
| Board | GitHub Issues + labels. GitHub Project board added later if wanted |
| Merging | Self-merge after CI is green. No approval-token guard |
| API keys | Each person brings their own. `.env.example` + setup check. Skills degrade when a key is missing |
| Generation | fal.ai primary. Tripo3D direct (existing credits). Higgsfield and ElevenLabs optional per person |
| Asset pipelines | Based on Mr. Mak skills. Earlier own repos are inspiration only |
| Media storage | Runtime assets in git. Reference/process media outside git (see Media) |

## Phases of a game made with gamekit

1. **Preproduction.** Build the GDD together: vision, mechanics, style guides, reference packs
   (concept art, clips, sounds). No game code beyond throwaway prototypes.
2. **Greybox.** Core loop playable at T0. Feel-critical mechanics identified and pushed further.
3. **Iterate.** Vertical slices, each raised one fidelity tier at a time.

## Pillars

### 1. Interactive GDD

- `design/GDD.md` index, `design/sections/NN-slug.md`, status tags
  `Idea → In Design → Approved → Implemented`, `design/ubiquitous-language.md`.
- Each section has a **reference pack**: accepted concept art, clips, sounds, external examples,
  plus a take ledger (rejected takes and why).
- `design/style/`: master style guide and sub-guides (vfx, audio, animation, ui, environment).
  Fed by accepted references and rulings. Every asset skill reads the relevant one.
- Rendered as a local browsable page (`/gdd` builds and opens it): sections, media galleries,
  status, links to issues.
- **Gamification** (light, all derived from data already in the repo):
  - progress bar per section and for the whole game, driven by status tags and closed issues
  - contributor credits per section
  - devlog timeline per feature, built from process snapshots (below)
  - a few milestones ("first playable", "first accepted reference", "first T2 feature")
- Rule: no visual or audio ticket without an accepted reference in the GDD.

### 2. Fidelity tiers

- Every ticket declares a target: `T0` greybox, `T1` readable, `T2` styled, `T3` polished.
- Agents may not exceed the ticket's tier.
- GDD marks mechanics as **feel-critical**. Only those may go to T2+ early.

### 3. Not developing blind

- Before reporting "ready", the implementing session captures evidence from the real game:
  stills, short clips, audio report. Same camera, OFF/ON or before/after.
- A fresh-context reviewer agent gets only the spec, the reference and the captures. It fails or
  passes the work. Fail means iterate without involving the human.
- Four states stay separate: generated, agent-verified, selected, user-accepted.
- Human verdict happens in a live demo scene, not on screenshots.

### 4. Look and feel iteration

- Reference loop:
  1. Idea → brief in the GDD section.
  2. Explore: N labeled candidates, deliberately varied.
  3. Pick, then faithful edits ("keep B, change only X") from the accepted image, never re-prompted.
  4. Accept → reference pack + ledger.
  5. Derive per type: character sheet → mesh, motion clip → animation, layer breakdown → VFX,
     event inventory → audio.
  6. Implement to tier → native capture vs reference → reviewer → human verdict.
- Variants side by side in a demo scene: pick instead of describe.
- Live tweak panel in demo scenes: exposed parameters as sliders, "save" writes back to the resource.
- Verdicts that generalize become one line in the relevant style guide.

### 5. Asset pipelines

Adopted from Mr. Mak (MIT; check `THIRD_PARTY_NOTICES.md` before copying), plus a Godot adapter.

| Need | Skill |
| --- | --- |
| Routing | `3d-production-routing` |
| Concepts and edits | `image-reference-workflow` |
| Modeling references | `character-sheet-pipeline` |
| Generation | `fal-ai-generation`, `higgsfield-workflow`, new `tripo-generation` |
| Materials, high-to-low bake | `materials-to-game` |
| Motion references | `motion-reference-workflow`, `video-watch` |
| Rig, animate, export | `blender-game-animation` |
| Clips into gameplay | `game-animation-integration` |
| VFX | `game-vfx-workflow` |
| Audio | `game-audio-workflow` |
| Proof in engine | `gameplay-visual-review` |

Godot adapter (new): capture harness (stills, clips, audio), glb import checks, demo-scene
scaffold with fly cam and tweak panel, AnimationTree/event wording in place of Unity terms.

### 6. Collaboration

- Skills: `/board`, `/task`, `/claim`, `/done`. A claim names the human, creates worktree and
  branch `task/<n>-<slug>`, labels the issue `in-progress`.
- Labels: priority, `area:*` (collision surface), tier `T0`–`T3`, `HITL` / `AFK`, `needs-playtest`.
- `/claim` warns on overlapping `area:` with another in-progress issue.
- CI: GUT headless on every push. `/done` merges when green and tears down the worktree.
- Godot conflict rules: small scenes, one owner per scene per ticket, `project.godot` and input
  map edits called out in the ticket.
- Shared sessions: one driver for grilling and GDD work, everyone else on call. Parallel
  worktrees for building.

### 7. Engineering skills

From mattpocock/skills, adapted to the GDD: `wayfinder`, `grilling` / `grill-with-gdd`, `handoff`,
`to-spec`, `to-tickets`, `implement`, `improve-codebase-architecture`, `tdd`, `diagnosing-bugs`,
`prototype`.

`implement` gains an optional **process snapshot** step: capture before, during and after
(still or short clip + one line each) into the feature's devlog. On by default for visual
tickets, off for the rest, `--no-devlog` to skip.

## Media

- **In git:** runtime assets the game needs to run (glb, textures, ogg). Size budget enforced by a
  pre-commit check.
- **Outside git:** concept takes, rejected takes, clips, devlog captures, `.blend` sources,
  high-poly meshes.
- Mechanism: `media/manifest.json` in the repo (hash, path, provenance), files in a gitignored
  local cache, `media pull` / `media push` scripts on top of `rclone`.
- Backend is an rclone remote, so it is a config choice. Candidates: Cloudflare R2 free tier,
  shared Google Drive. Picked in spike S5.

## Repo layout

```
.claude/skills/  .claude/hooks/  .github/
design/   GDD.md  sections/  style/  ubiquitous-language.md
media/    manifest.json  (cache gitignored)
game/     Godot project: scenes/ scripts/ assets/ test/ demo/ tools/
tools/    setup, media sync, gdd build, capture
.env.example  .mcp.json  CLAUDE.md  README.md
```

## Spikes

Each spike pushes one tiny real asset end to end and ends with keep, change or cut.

| # | Question |
| --- | --- |
| S1 | fal.ai: MCP from Claude Code on Windows and macOS; what the catalog covers for image, video, 3D, materials, audio; cost per asset type |
| S2 | Tripo3D: can existing credits be spent through the API, or are web and API credits separate |
| S3 | Blender MCP: which server, can it decimate, rig-check, retarget and export glb unattended |
| S4 | Animation beyond Mixamo: video reference → motion → Godot. What quality is realistic |
| S5 | Media backend: R2 vs Google Drive via rclone. Setup effort per friend, limits |
| S6 | Godot capture harness: stills, clips and audio on both OSes, headless limits |
| S7 | Audio: fal audio models vs ElevenLabs for SFX and music |
| S8 | Higgsfield CLI: anything fal does not cover that is worth an optional account |

## Timeline

| Week | Work |
| --- | --- |
| 1 (Oct 12) | Repo skeleton, setup script, CI, cross-platform Godot runner |
| 2 | Collaboration skills, engineering skills ported, CLAUDE.md |
| 3 | Spikes S1, S2, S5, S6 |
| 4 | Spikes S3, S4, S7, S8. Adopt Mr. Mak skills, write Godot adapter |
| 5 | GDD kit: templates, style guides, reference loop, `/gdd` page, gamification |
| 6 | Review gate, tweak panel, process snapshots |
| 7 | Dry run: throwaway mini-game with one friend, on a Mac if possible |
| 8 | Fix what broke, onboarding doc |

## Out of scope

- Mr. Mak desktop app, mobile access, dictation
- `img2threejs`
- Multiplayer/netcode scaffolding
- Human PR review process
