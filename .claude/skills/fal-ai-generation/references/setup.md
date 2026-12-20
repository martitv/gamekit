# Setup

## Key

1. Make your own API key in the [fal dashboard](https://fal.ai/dashboard/keys). Use the API scope.
2. Put `FAL_KEY=<key>` in the repo's `.env` (git-ignored). The helper also reads legacy `FALAI_KEY`.

## MCP

1. Copy the `fal` entry from `.mcp.example.json` into your `.mcp.json`. It reads `${FAL_KEY}`. Merge into existing servers. Do not replace them.
2. Set `FAL_KEY` in the environment that starts Claude Code. MCP clients do not read `.env`.
3. Start a new session. Check that tools such as `get_model_schema` are listed. A config file does not prove a live connection.

Endpoint: Streamable HTTP, `https://mcp.fal.ai/mcp`, header `Authorization: Bearer <key>`. `https://docs.fal.ai/mcp` is a docs server, not the generation server.

## Helper

```text
uv run --with-requirements .claude/skills/fal-ai-generation/scripts/requirements.txt .claude/skills/fal-ai-generation/scripts/fal_job.py --help
```

Commands: `submit --endpoint --input --out [--dry-run]`, `status --job`, `result --job`, `upload --file --out`. `--env <file>` picks the `.env`; else only the current folder's `.env` is read.

`submit --dry-run` does not import the SDK, upload, contact fal or spend credits. A real `submit` spends credits.

Put receipts, uploads and downloads in `.gk/jobs/fal/<name>/`.
