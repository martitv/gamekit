---
name: video-watch
description: "Inspect a local or public video through sampled scene frames with timestamps and a report. Use for motion and 3D reference analysis of video from outside the game. Usage: /video-watch <file or url>"
---

Input: a local file or a supported video URL. `gk` = `uv run tools/gk.py`. For game captures, use the `stills/` and `sheet.png` from `gk capture`.

## Steps

1. Run the helper. `uv` installs its packages:

   ```text
   uv run --with-requirements .claude/skills/video-watch/scripts/requirements.txt .claude/skills/video-watch/scripts/extract.py "<file or url>" <date>_<name> --max-frames 40
   ```

2. Read the frames in `.gk/video-watch/<date>_<name>/frames/` with the Read tool. `frames.json` has the timestamps.
3. For gait or fast action, extract a dense sequence around the range with FFmpeg.
4. Write each observation with its timestamp.
5. If the clip is a game reference, register it: `gk ref add <section> <id> <file-or-url> --caption "<what to take from it>"`. Put the timestamped findings in the section or the issue.

## Output

`.gk/video-watch/<date>_<name>/`: source copy, JPEG frames, `frames.json`, `report.html`.

## Gotchas

- URL downloads need FFmpeg. They take a video-only stream. Do not assume audio.
- A scene sample finds material. It is not a frame-by-frame motion measurement.
- Do not say you watched every frame from a contact sheet.
- Keep visual observations separate from audio or transcript claims.
- Walk cycle: find the contact, passing, lift and recovery poses.
