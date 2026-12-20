# MCP tools and recovery

Tool names checked on 2026-09-15. A host can add a prefix. Use the names the session lists.

| Stage | Tool | Inputs |
| --- | --- | --- |
| Choose a model | `recommend_model` | `task` |
| Find a named model | `search_models` | query or category |
| Read inputs and outputs | `get_model_schema` | `endpoint_id` |
| Estimate a batch | `get_pricing` | endpoint, parameters |
| Upload a public reference | `upload_file` | `url`, or small inline upload |
| Submit and wait briefly | `run_model` | `endpoint_id`, `input` |
| Submit without waiting | `submit_job` | `endpoint_id`, `input` |
| Check status | `check_job` | `endpoint_id`, `request_id`, `status_url` |
| Get the result | `get_job_result` | `endpoint_id`, `request_id`, `response_url` |

## Known endpoints (schemas checked 2026-09-15)

- `fal-ai/patina/material`: text to material maps. Required: `prompt`. Also `maps`, `image_size`, `tiling_mode`, `output_format`.
- `fal-ai/patina`: processes an image. Different from the above.
- `tripo3d/h3.1/image-to-3d`: required `image_url`. Geometry quality, texture quality, PBR, orientation and face limit are separate controls. The result can contain a mesh, alternative model URLs and a render.
- `fal-ai/nano-banana-pro/edit`: input example below.

Check price and limits again when the task runs.

## Example: one faithful edit

Replace the URL with your upload. Do not submit the placeholder.

```json
{
  "endpoint_id": "fal-ai/nano-banana-pro/edit",
  "input": {
    "prompt": "Keep the same object, proportions, camera, background and lighting. Change only the blue painted panels to muted green. Preserve unpainted metal and all small details.",
    "image_urls": ["https://example.invalid/replace-with-your-upload.png"],
    "aspect_ratio": "auto",
    "resolution": "2K",
    "num_images": 1,
    "output_format": "png"
  }
}
```

For a new concept, use the text-to-image endpoint. Do not drop the references from an edit.

## Local upload

The hosted MCP cannot read local files. Run:

```text
uv run --with-requirements .claude/skills/fal-ai-generation/scripts/requirements.txt .claude/skills/fal-ai-generation/scripts/fal_job.py --env .env upload --file <image> --out .gk/jobs/fal/<name>/upload.json
```

Read `url` from the saved JSON. Do not paste base64 into the chat. Localhost URLs are not public.

## Recovery

1. Save `request_id`, endpoint and queue URLs at once.
2. `IN_QUEUE`, `IN_PROGRESS` and `processing`: poll the same request.
3. `COMPLETED`: read the result for errors. Check every expected output.
4. Download failed: download again from the same result. Do not regenerate.
5. Submit outcome unknown: check the account history before a new paid request.
6. Do not cancel a slow request unless the user asks.

Helper equivalents: `fal_job.py status --job <dir>/job.json`, `fal_job.py result --job <dir>/job.json`.

## Auth

- Hosted MCP: `Authorization: Bearer <key>`.
- REST model API: `Authorization: Key <key>`.
- Python SDK: reads `FAL_KEY`.
- Do not swap the header formats. Jobs bill the person's fal account.

Sources: [MCP setup](https://fal.ai/docs/documentation/setting-up/mcp), [queue API](https://fal.ai/docs/documentation/model-apis/inference/queue), [Python SDK](https://github.com/fal-ai/fal/tree/main/projects/fal_client).
