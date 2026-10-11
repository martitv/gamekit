---
name: gamekit
description: Start a new game in the current empty folder - pulls the gamekit template (Godot project, GDD, tools, skills) into it, then runs the template's kickoff, which sets up git, GitHub and the machine and begins preproduction. Use when someone has made a folder for a new game and wants to get going. Usage: /gamekit [game idea]
argument-hint: [the game idea, in a sentence]
disable-model-invocation: true
---

The person made a folder and opened Claude Code in it. Everything else is yours to do.

1. **Look at the folder.**
   - `tools/gk.py` and `.claude/skills/kickoff/SKILL.md` exist: the template is already here. Go to step 3.
   - Empty, or only editor/OS droppings: continue.
   - Anything else in it: stop and ask whether this is really where the new game goes. Never overwrite existing files.

2. **Pull the template into this folder.** Needs `git` and `gh` (logged in). From the folder:

   ```
   gh repo clone martitv/gamekit .gamekit-tmp -- --depth 1
   ```

   Move everything from `.gamekit-tmp/` into the folder **except its `.git`**, then delete `.gamekit-tmp/`. The new game starts with no history and no link to the template. If the clone is refused, the person has no access to the template repo: say so and stop.

3. **Hand over to kickoff.** Read `.claude/skills/kickoff/SKILL.md` from disk and follow it from stage 0, passing along any game idea given here. Read the file directly rather than invoking `/kickoff`: skills added to a folder mid-session may not be registered yet. Also read `CLAUDE.md`, which now applies.

When kickoff's stage 0 is done, tell the person to restart Claude Code in this folder once, so the project's skills, settings and any MCP server are loaded, then continue with `/kickoff`.
