---
name: fal-ai-generation
description: Generate and edit images, create video, audio, 3D assets or material maps through fal.ai MCP or the Python queue client. Use for fal model discovery, reference uploads, generation, recovery and local delivery.
---

Use the fal.ai MCP when connected. Use [scripts/fal_job.py](scripts/fal_job.py) for local uploads and queue recovery when the MCP cannot read local files. Read `docs/asset-conventions.md` and the matching `design/style/` guide first.

Sub-files: [MCP calls and recovery](references/mcp-workflow.md), [setup on a new machine](references/setup.md), [example task](examples/WALKTHROUGH.md), inputs [concept.json](examples/concept.json) and [edit.json](examples/edit.json).

## Steps

1. **Model.** Keep a model the user or task already chose. None: `recommend_model` with the actual task, then `get_model_schema` for the exact endpoint. Similar names on different providers are different endpoints. Defaults in old scripts are not a choice.
2. **Cost.** Check pricing for the batch (video and 3D especially). State it before submitting. Do not ask again for work already approved.
3. **Inputs.** Upload only the references the task needs. Build arguments from the live schema; field names (`image_urls`, `image_url`, `aspect_ratio`, `image_size`, `resolution`, duration) differ per endpoint. No extras (web search, background removal, extra views, video) the task did not ask for.
4. **Submit.** `submit_job` for long jobs; `run_model` is fine for images. Save endpoint, request id, status/result URLs and inputs at once.
5. **Wait and fetch.** `check_job`, then `get_job_result`. Download outputs; do not rely on CDN links.
6. **Review and register.** Inspect each output at full size against the brief. Register takes with `gk ref add ... --provider fal --model <endpoint> --job <request id>`, rejected ones with reasons.

## Gotchas

- A hosted MCP cannot read a local Windows path. Upload with the helper, pass the URL.
- `processing` is normal. A wait timeout never authorises a resubmit. No request id returned: check request history before trying again.
- A terminal result can still contain a provider error.
- The helper writes one receipt per job; an existing receipt blocks a second submit. `--help` or `submit --dry-run` checks the install without spending.
- An edit changes the named feature only. Reuse the accepted image as input, do not rebuild it from text.
- A generated clip is a visual reference, not mocap. A generated mesh still needs topology, rig and export checks.
- Keys come from the environment or a chosen `.env`; never print them. No credentials or signed links in reports.

## Output

Receipts and downloads in `.gk/jobs/fal/<name>/`: prompt, source hashes, model id, request id, local files, review verdict per output. Technical completion and visual acceptance are separate facts.
