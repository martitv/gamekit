---
name: game-audio-workflow
description: "Map sounds to real game events, get and select takes, put them in Godot on named buses and check them in a capture. Use for voices, foley, impacts, UI cues, ambience and music. Usage: /game-audio-workflow <issue>"
---

Input: the ticket, its tier, the accepted audio reference and `design/style/audio.md`. `gk` = `uv run tools/gk.py`.

## Steps

1. List the events. For each: meaning, gameplay anchor (signal or animation event), length, source (stock, generated, recorded).
2. Match the tier (`docs/tiers.md`). T0: none or one blip. T1: one placeholder per key event.
3. Get candidates. Generated: `fal-ai-generation`, cost first, job ids saved. Stock: write the licence.
4. Keep source, edit and runtime file separate. Put sources in `design/media/sources/<section>/`. Record cuts, fades, gain and pitch changes.
5. Register takes: `gk ref add <section> <id> <file> --caption "<event>"`. The user selects.
6. Put runtime files in `game/assets/audio/`: `.ogg` for music and long loops, `.wav` for one-shots. Add a `CREDITS.md` line. Run `gk import`.
7. Play each sound from its real event. Route it to a named bus, not Master.
8. Run `gk capture`. Check `audio.wav` for presence, length, silence and clipping (`ffmpeg volumedetect`).
9. Run `/review-gate`.

## Output

Issue comment: table of event, file, source, licence, bus, anchor. Say which checks were technical and which were a human listen.

## Gotchas

- An attack has separate sounds: effort, swing, contact, reaction. A cancelled attack plays no contact sound.
- Play footsteps from planted-foot events, not from a timer.
- A group command plays one speaker voice. Set a repeat limit per speaker.
- Join related alerts. Play a match result once, from the result event, not from a HUD refresh.
- Do not add a cue for an event that the game does not have.
- Set polyphony and distance limits per event.
- Check pause, mute, scene change, interruption and player cleanup.
- A compressed preview is not a master. Do not normalize or replace an accepted original without telling the user.
- One accepted source can serve several events. Do not copy the file.
- Technical checks do not judge tone. Sound quality is a human verdict.
