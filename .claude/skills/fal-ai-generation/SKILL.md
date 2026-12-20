---
name: fal-ai-generation
description: "Generate or edit images, video, audio, 3D and material maps through the fal.ai MCP or the bundled queue client - model discovery, uploads, submit, recovery, download. Use for any fal.ai job. Usage: /fal-ai-generation <section> <asset>"
---

Input: the brief and an accepted reference (`gk ref list <section>`). `gk` = `uv run tools/gk.py`. Use the fal MCP when it is connected. Use [scripts/fal_job.py](scripts/fal_job.py) for local uploads and queue recovery.

Sub-files: [MCP tools and recovery](references/mcp-workflow.md), [setup](references/setup.md), [example task](examples/WALKTHROUGH.md).

## Steps

1. Model: keep the model the user or task chose. Else run `recommend_model` with the task, then `get_model_schema` for the endpoint.
2. Cost: run `get_pricing` for the batch. State the cost before you submit. Do not ask again for work already approved.
3. Inputs: upload only the references the task needs. Build arguments from the live schema.
4. Submit: `submit_job` for long jobs, `run_model` for images. Save endpoint, request id, status and result URLs and inputs at once to `.gk/jobs/fal/<name>/`.
5. Wait: `check_job`, then `get_job_result`. Download the outputs.
6. Review each output at full size against the brief.
7. Register: `gk ref add <section> <id> <file> --provider fal --model <endpoint> --job <request id> --prompt "<prompt>"`. Reject with a reason.

## Output

`.gk/jobs/fal/<name>/`: prompt, source hashes, model id, request id, downloads, verdict per output.

## Gotchas

- Field names differ per endpoint (`image_urls`, `image_url`, `aspect_ratio`, `image_size`, `resolution`, duration).
- Similar names on different providers are different endpoints. A default in an old script is not a choice.
- Do not add extras the task did not ask for: web search, background removal, extra views, video.
- The hosted MCP cannot read a local path. Upload with the helper. Pass the URL.
- `processing`, `IN_QUEUE` and `IN_PROGRESS` mean wait. A wait timeout does not permit a resubmit.
- No request id returned: check the request history before a new submit.
- A `COMPLETED` result can contain a provider error.
- The helper writes one receipt per job. An existing receipt blocks a second submit. `--help` and `submit --dry-run` cost nothing.
- Never print keys. No keys or signed links in reports.
- Run the helper from the repo root: `uv run .claude/skills/fal-ai-generation/scripts/fal_job.py <command>`. It declares its own dependencies. `--out` is the task folder for `submit` and `upload`.
- An edit model keeps the rendering style of its input. Edits change content, not style. Two near-identical results mean stop.
