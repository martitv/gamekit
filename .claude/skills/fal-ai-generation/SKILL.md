---
name: fal-ai-generation
description: "Paid generation of images, video, audio, meshes and material maps through fal.ai: model discovery, cost, submit, recovery, download. Needs FAL_KEY and the director's yes in design/direction.md. Usage: /fal-ai-generation <section> <asset>"
---

It costs the person's own money. "Paid generation" in `design/direction.md` says whether you may, and up to how much on one ticket. Nothing written there yet: ask once, write the answer there. Only models whose page says "Commercial use". Look up the price first, write the cost of each batch on the ticket; at the limit, or when more money does not make it better, stop and ask.

**No `FAL_KEY` in `.env`, or no yes:** step aside, do not stop the ticket. Pictures: photos and art with a free licence, a paintover by script, a plan as SVG. Models: Blender by script. Sounds: free recordings and synthesis. Say on the ticket what would be better with it.

`gk` = `uv run tools/gk.py`. Use the fal MCP when it is connected, else [scripts/fal_job.py](scripts/fal_job.py), which also uploads local files. More: [MCP tools and recovery](references/mcp-workflow.md), [setup](references/setup.md), [meshes](mesh.md), [**which image model**](images.md): one to explore, one for the pick.

1. `recommend_model`, `get_model_schema`, `get_pricing`. Build the arguments from the live schema: field names differ per endpoint, ids change.
2. Upload only what the task needs. 3-4 candidates at most. No extras (web search, background removal, more views).
3. Save endpoint, request id and inputs in `.gk/jobs/fal/<name>/` the moment they come back.
4. Waiting is `check_job`. A timeout, `processing`, `IN_QUEUE` or `IN_PROGRESS` never allows a second submit. No request id: look in the account history first.
5. Download, look at each at full size, then `gk ref add <section> <id> <file> --provider fal --model <endpoint> --job <request id> --prompt "<prompt>"`. Reject with a reason.

- Helper from the repo root: `uv run .claude/skills/fal-ai-generation/scripts/fal_job.py <command>`. One receipt per job; an existing one blocks a second submit. `--help` and `submit --dry-run` cost nothing.
- `COMPLETED` can still hold a provider error.
- The hosted MCP cannot read a local path.
- An edit model keeps the rendering of its input: edits change content, not style. Style words in an edit prompt redesign the thing. Two near-identical results mean stop.
- `fal-ai/patina/material` makes maps from text, `fal-ai/patina` from a picture.
- Never print a key or a signed link.
