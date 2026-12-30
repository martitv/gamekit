# Audio

1. List the events: meaning, the signal or animation event it plays from, length. No cue for an event the game does not have.
2. Free recordings and synthesis first; note the licence. What they do not give, voices above all, through fal.ai (`fal-ai-generation`), if `design/direction.md` allows it. Without it: a free recording or none, and say so on the ticket.
3. Source in `design/media/sources/<section>/`, with the cuts, fades, gain and pitch you applied.
4. `gk ref add <section> <id> <file> --caption "<event>"`. You pick the one that lands and leave one or two others as candidates: the director hears it in the game and may want another.
5. `game/assets/audio/`: `.ogg` for music and long loops, `.wav` for one-shots. A named bus, never Master.
6. `gk capture`, then check `audio.wav` for presence, length, silence and clipping (`ffmpeg volumedetect`). That says nothing about how it sounds. **AI cannot hear**: until a person has listened, the ticket and every report say "nobody has listened to this", and the issue gets the label `play`.

- An attack has separate sounds: effort, swing, contact, reaction. A cancelled one plays no contact.
- Footsteps come from planted feet, not a timer.
- A group command plays one voice, with a repeat limit per speaker. Join related alerts. A match result plays once, from the result event, not from a HUD refresh.
- Set polyphony and distance per event. Check pause, mute, scene change, interruption.
- Never normalize or replace an accepted original. One source can serve several events: no copies.
