# Spikes

Things the kit assumes but nobody has proven yet. Each spike pushes one small real asset end to end and ends with keep, change or cut. Record the outcome here and fix the skill it concerns.

| # | Question | Status |
| --- | --- | --- |
| S1 | fal.ai from Claude Code on Windows and macOS (MCP via `.mcp.example.json`, and `fal_job.py`); what the catalog covers for image, video, 3D, materials, audio; cost per asset type | open, needs a `FAL_KEY` |
| S2 | Tripo3D: can existing credits be spent through the API; write and test a job helper for `tripo-generation` | open, needs a `TRIPO_API_KEY` |
| S3 | Blender unattended | partly done: `gk blender inspect` works headless (Blender 5.2, Windows). Open: decimate, re-origin, clip export scripts; whether an interactive Blender MCP adds anything |
| S4 | Animation beyond stock clips: video reference to motion to Godot. What quality is realistic | open |
| S5 | Media backend: synced folder (Google Drive for desktop) vs rclone remote. Setup effort per person, limits | folder backend tested locally; shared-drive and rclone untested |
| S6 | Capture harness on both OSes | done on Windows (stills, sheet, clip, audio); macOS untested |
| S7 | Audio: fal audio models vs ElevenLabs for SFX and music | open |
| S8 | Higgsfield CLI: anything fal does not cover that is worth an optional account | open |
| S10 | `/gamekit` end to end: start in an empty folder, and join from a fresh clone on a second machine (incl. the winget/brew package ids) | open: first real run is the tryout game |
| S9 | CI on GitHub Actions (Linux headless import, check, GUT) | done: import, check and GUT pass on ubuntu-latest |
