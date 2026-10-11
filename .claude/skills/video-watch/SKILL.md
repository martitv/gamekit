---
name: video-watch
description: Inspect a local or publicly accessible video through sampled scene frames, timestamps and a visual report, especially for motion and 3D reference analysis.
---

# Video Watch

Run the bundled helper on a local file or a supported video URL. It needs extra packages, which `uv` installs on the fly:

```text
uv run --with-requirements .claude/skills/video-watch/scripts/requirements.txt .claude/skills/video-watch/scripts/extract.py "<file or url>" <date>_<name> --max-frames 40
```

Output lands in `.gk/video-watch/<date>_<name>/`: a local source copy, JPEG frames, `frames.json` with timestamps and `report.html`. URL downloads need FFmpeg and prefer a modest video-only stream; do not assume they contain audio.

Inspect the extracted frames with the Read tool. Cite timestamps for observations and open the original clip when a sparse sample cannot establish timing or continuity. For gait and fast action, sample a denser sequence around the relevant range with FFmpeg; a scene sample locates material, it is not a frame-by-frame motion measurement. For a walk cycle, look for contact, passing, lift and recovery poses. Do not claim to have watched every frame from a contact sheet.

Keep visual observations separate from audio or transcript claims. Captures made with `gk capture` already come with `stills/` and `sheet.png`; this skill is for video from elsewhere.

When the clip is a reference for the game, register it: `uv run tools/gk.py ref add <section> <id> <file-or-url> --caption "<what to take from it>"`, and put the timestamped findings in the section or the issue.
