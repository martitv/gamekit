# gamekit

A template for making a Godot 4.8 3D game with Claude Code, alone or with friends. It is less a framework than a way of working: you direct and play, several Claude sessions build, and the kit has the tools, tests and rules that keep that from falling apart.

## How it works

**You direct and play.** You say what the game is, what you like and what annoys you, in any words and any order. You play with `gk playtest`, and comment inside the game: type a line, or hold a key and talk.

**A coordinator hands out.** One Claude session is the one you talk to. It writes down what you say where it will be found again, makes tickets of it, and gives each ticket to a session of its own.

**Builders build.** Each has one ticket, one copy of the project and one branch. A ticket says how polished the thing should be, from grey boxes to finished, and the builder stops there. When it works and the tests are green, it lands by itself. You are not asked: whatever landed can be taken back, one ticket at a time.

**A gate looks.** Work one sees is captured from the real game and judged by a fresh session that did not make it, against pictures that were agreed on before. Three times failed, and it does not land.

**You are asked in three places:** before a big new feature, about unclear comments after you played, and before a version goes out to others. All that was decided for you is on one page, each with a veto.

What it cannot do: **AI cannot hear, and it cannot tell whether a line sounds like something a person would say.** It can measure a sound and check a text against rules, nothing more. So sound, music and dialogue say "nobody has listened to this" until you have. Feel and fun are yours to judge as well. It also makes mistakes that look right at first sight; the gate and the tests catch some of them, playing catches more.

## What you need

| | For what | |
| --- | --- | --- |
| [Claude Code](https://claude.com/claude-code) | All of it. Several sessions at once use up a plan several times as fast | needed |
| git, [GitHub CLI](https://cli.github.com), [uv](https://docs.astral.sh/uv/), [Godot 4.8](https://godotengine.org) | The code, the tickets, the tools, the game | needed |
| **[herdr](https://herdr.dev)** | Opens a session for each ticket, says whether it works or waits, and closes it | needed for the coordinator |
| **Messages between sessions** | A builder tells the coordinator that it is done. Part of Claude Code (`SendMessage`), for sessions on one computer | needed for the coordinator |
| [fal.ai](https://fal.ai) key | Concept art, models, voices, sounds and video. Costs money for each thing made; nothing is made before you say so and up to how much | optional |
| Blender, ffmpeg | Own models; film and clips of a playtest | optional |

Made and used on Windows 11. The tools are written for macOS and Linux too, and the tests of our own game run on Linux at night, but nobody has made a whole game there with it. It is young: one game is being made this way, and in a second one, made with this kit, only a few small tickets were tried. The film of a playtest is Windows only. Two games on one computer cannot have a coordinator at the same time.

**Without herdr** there is no coordinator, and nothing else changes: you use one session and build one ticket at a time with `/implement`. The design page, the gate, the tests and the playtest are the same. It is a good way to start; add herdr when you want more than one thing built at once. Another program can take its place: all calls to it are in one file, `tools/sessions.py`.

## Start a new game

1. Install Claude Code, git and the GitHub CLI, and log in with `gh auth login`.
2. Give Claude the setup skill, once per computer:

   ```
   git clone https://github.com/martitv/gamekit
   ```

   Copy the folder `gamekit/.claude/skills/gamekit` to `.claude/skills/gamekit` in your home folder. The clone can go after that.
3. Make an empty folder for the game, open Claude Code in it and type `/gamekit`. It checks your computer, offers to install what is missing, brings the template in, asks for a name, and makes a private GitHub repo.
4. Restart Claude Code in that folder and type `/kickoff`. It asks about your idea and writes the design with you: what the game is, what it is not, how it should look, who decides what, and the first tickets.
5. Type `/coordinator` and talk. The first time it asks whether you know this way of working, and explains it in under a minute if not. No herdr: type `/implement` with the number of a ticket.
6. Play: `uv run tools/gk.py playtest`. F11 writes a comment, F12 talks. Close the game when you are done; the session reads all of it then.

## Join a game

Clone its repo, open Claude Code in it and type `/gamekit`. It checks your computer, fetches the shared pictures and sounds, and shows you the design. Type it again whenever something on your computer seems off.

## Day to day

| You want to | |
| --- | --- |
| Give ideas and feedback, and have others build it | `/coordinator`, then just talk. `/coordinator help` explains the way of working again |
| See what needs you, what was decided and what is being built | `uv run tools/gk.py gdd open` |
| Play and comment | `uv run tools/gk.py playtest` |
| Think a design through | `/grill` |
| Write something down to be done | `/tickets <what>` |
| Have one ticket built in this session | `/implement <n>` |
| Show Claude what you mean on a picture | `uv run tools/gk.py markup <image>`: circle it, save, close |
| See which sessions run, and on what | `uv run tools/gk.py who` |

## What is in the box

- **`design/`**: what the game is: vision, one page per system and per thing in it, style guides, reference pictures and sounds with who judged them and why. `design/direction.md` says who decides what: read that one, and change what you want otherwise.
- **The design page** (`gk gdd open`): all of that to look at on your own computer. What needs you, what happened, what was decided for you, how the game stands under the hood, and a library to drop pictures and links in.
- **`game/`**: an almost empty Godot project with tests, a base for demo scenes (fly camera, variants, sliders that save) and the playtest keys.
- **`tools/gk.py`**: one command for everything: run, test, capture, playtest, tickets and sessions, landing, builds.
- **`.claude/skills/`**: how each kind of work is done, from first idea to landing, and a page per craft (models, animation, effects, audio, UI, levels).
- **`docs/`**: `workflow.md` is the whole path, `tiers.md` how polished is polished, `godot.md` more than eighty traps we fell into, so that you need not.
- **A public page, switched off**: a site with a download button and patch notes in a separate public repo. `gk release` builds a Windows zip, checks that nothing private is in it and plays it. Nothing goes online before you set it up and say yes to that version. How: "The public page" in `docs/workflow.md`.

## Update an older game

For a game that was made from an earlier gamekit. There is no button: `tools/`, the skills and the shared documents are replaced, what is yours stays, and a few files are merged by hand. Claude does it in one ticket.

1. Land or set aside what is being built. Everything committed, no other session at work.
2. In the game's folder, tell Claude: *"Update this game to the newest gamekit. Clone https://github.com/martitv/gamekit to `.gk/kit` and follow `kit-dev/update.md` there."*
3. It works on a branch, runs the whole test suite, and lands it like any other ticket. Don't like it: revert that one commit.

Changed something in `tools/` or a skill yourself? Say so first: those changes have to be carried over by hand.

## Godot and Blender, live (optional)

- With the paid [GDAI MCP](https://gdaimcp.com) plugin Claude can press keys in the running game and look at it: `uv run tools/gk.py gdai install <zip>`. It stays out of git, for you only.
- With the free [Blender MCP](https://github.com/ahujasid/blender-mcp) (GPL-3.0) Claude can work in your open Blender: `uv run tools/gk.py blender-mcp install`, then open Blender and restart Claude Code.

## Sharing pictures and sounds with friends

Concept art, clips and sound candidates are too big for git. They live in `design/media/` on your computer and are shared through `MEDIA_REMOTE` in `.env`: a folder that syncs by itself (Google Drive, Dropbox) or an rclone remote. Alone you need none of it.

## Credits

Engineering skills adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT). Asset and review skills adapted from [Mr. Mak Workspace](https://github.com/witnesstodark/mr-mak-workspace) (MIT). Tests use [GUT](https://github.com/bitwes/Gut) (MIT). The design page shows models with [three.js](https://threejs.org) (MIT). Licence texts are in `licenses/`.
