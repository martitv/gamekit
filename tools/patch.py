"""gk patch <version>: drafts the notes of a version. gk site: builds the website and opens it. Neither puts anything online: gk publish.

`gk patch` writes site/patches/<version>.json from the pull requests merged since the version before it. A session rewrites it for
players and sets "draft" to false; until then the site leaves it out. `gk site` makes plain pages in .gk/site out of site/ and stops when a
page says something a player should not read. What the page says and how notes are grouped: site/site.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import webbrowser
from collections.abc import Iterable
from pathlib import Path

import kit

VERSION = re.compile(r"\d+\.\d+\.\d+")
FIXES = "Fixes"
# What is ours and not the player's: issue numbers, code, tools, links, people.
INSIDE = {"an issue number": r"#\d+", "code": r"`|res://|\.(gd|tres|tscn)\b", "a tool": r"\bgk\b", "a link": r"https?://|github\.com",
          "an e-mail address": r"\S+@\S+\.\w+"}


def about_of(root: Path) -> dict:
    return json.loads((root / "site/site.json").read_text(encoding="utf-8"))


def people(root: Path, about: dict) -> set[str]:
    """Names of those who commit here, but the one we go by in public."""
    r = subprocess.run(["git", "log", "--all", "--format=%an"], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    names = {w for name in set(r.stdout.splitlines()) for w in (name, name.split(" ")[-1])}
    return {n for n in names if len(n) >= 5 and n.lower() != about["commits_as"]["name"].lower()}


# ----------------------------------------------------------------- draft

def order(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("."))


def patches(site: Path) -> list[dict]:
    """All of them, the newest first."""
    found = [json.loads(p.read_text(encoding="utf-8")) for p in (site / "patches").glob("*.json")]
    return sorted(found, key=lambda p: order(p["version"]), reverse=True)


def merged(log: str) -> list[dict]:
    """Pull requests out of `git log --format=%x00%s --name-only`. Only those that change the game."""
    out = []
    for block in log.split("\0")[1:]:
        subject, *files = [line for line in block.splitlines() if line]
        number = re.search(r"\(#(\d+)\)$", subject)
        files = [f for f in files if f.startswith("game/") and not f.startswith(("game/demo/", "game/test/", "game/tools/", "game/scripts/debug/"))]
        if number and files:
            out.append({"number": int(number[1]), "title": re.sub(r"\s*\(#[^)]*\)", "", subject), "files": files})
    return out


def group_of(pull: dict, places: list[list[str]]) -> str:
    """The first of `places` (a name and how its files begin) with a file that fits is the guess; whoever rewrites the draft puts it right."""
    if re.match(r"fix\b", pull["title"], re.I):
        return FIXES
    return next((name for name, place in places if any(re.match(place, f) for f in pull["files"])), FIXES)


def draft(version: str, since: str, until: str, pulls: list[dict], bodies: dict[int, str], places: list[list[str]]) -> dict:
    groups = []
    for name in [*(name for name, _ in places), FIXES]:
        entries = [{"icon": "", "title": p["title"], "from": [p["number"]], "lines": [], "values": [], "clip": "", "raw": bodies.get(p["number"], "")}
                   for p in pulls if group_of(p, places) == name]
        if entries:
            groups.append({"name": name, "entries": entries})
    return {"version": version, "date": dt.date.today().isoformat(), "draft": True, "since": since, "until": until,
            "title": "", "picture": "", "alt": "", "intro": "", "groups": groups}


def cmd_draft(version: str, since: str | None, root: Path) -> int:
    def git(*args: str) -> str:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit(f"git {' '.join(args)}: {r.stderr.strip()}")
        return r.stdout.strip()

    if not VERSION.fullmatch(version):
        raise SystemExit(f"{version}: a version looks like 0.1.0")
    out = root / "site/patches" / f"{version}.json"
    if out.exists():
        raise SystemExit(f"{out} exists already; its text is never overwritten. Delete it yourself for a new draft.")
    older = [p for p in patches(root / "site") if order(p["version"]) < order(version)]
    if not since and not older:
        raise SystemExit("There is no version before this one: say where to start, --since <commit>")
    git("fetch", "-q", "origin", "main")
    start = git("rev-parse", "--short", since or older[0]["until"])
    until = git("rev-parse", "--short", "origin/main")
    pulls = merged(git("log", "--format=%x00%s", "--name-only", f"{start}..{until}"))
    r = subprocess.run(["gh", "pr", "list", "--state", "merged", "--base", "main", "--limit", "300", "--json", "number,body"],
                       cwd=root, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"gh pr list: {r.stderr.strip()}")
    bodies = {p["number"]: p["body"] for p in json.loads(r.stdout)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(draft(version, start, until, pulls, bodies, about_of(root)["groups"]), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"draft: {out}  {len(pulls)} pull requests, {start}..{until}")
    print("Now rewrite it for players (what they see and do, no spoilers, old and new values checked in the game's data), take out every `raw`, "
          "give each entry an icon, set draft to false, then: gk site")
    return 0


# ----------------------------------------------------------------- pages

def keys_of(scene: str) -> list[tuple[str, str]]:
    """The list H shows: (key, what it does)."""
    m = re.search(r'^keys = "(.*?)"$', scene, re.M | re.S)
    if not m:
        raise SystemExit("the scene that site.json names in `keys_from` has no key list (`keys = \"...\"`)")
    out: list[tuple[str, str]] = []
    for line in m[1].splitlines():
        if line.startswith("   ") and out:
            out[-1] = (out[-1][0], f"{out[-1][1]}; {line.strip()}")
        elif "  " in line:
            key, what = line.split("  ", 1)
            out.append((key, "show or hide the keys" if key == "H" else what.strip()))
    return out


def told(page: str, never: list[str], links: list[str] = [], people: Iterable[str] = ()) -> list[str]:
    """What this page says that a player should not read. `links` are the ones we put there, `people` the names of those who make the game."""
    for link in filter(None, links):
        page = page.replace(html.escape(link), "")
    out = [f"{what}: {m[0]}" for what, look in INSIDE.items() for m in re.finditer(look, page, re.I)]
    out += [f"a person: {name}" for name in people if re.search(rf"\b{re.escape(name)}\b", page, re.I)]
    return out + [f"not for players: {word}" for word in never if re.search(rf"\b{re.escape(word)}", page, re.I)]


def page(title: str, up: str, body: str, game: str, footer: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="{up}style.css">
</head>
<body>
<header><a class="name" href="{up}index.html">{html.escape(game)}</a><a href="{up}index.html#download">Download</a><a href="{up}patches/index.html">Patches</a></header>
<main>
{body}
</main>
<footer>{html.escape(footer)}</footer>
</body>
</html>
"""


def clip(name: str, up: str, label: str) -> str:
    return (f'<video controls muted loop playsinline preload="none" poster="{up}media/{name}.jpg" src="{up}media/{name}.mp4" '
            f'aria-label="{html.escape(label)}"></video>')


def items(lines: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{html.escape(line)}</li>" for line in lines) + "</ul>" if lines else ""


def entry_html(entry: dict, icon: str, up: str) -> str:
    rows = "".join(f'<tr><td>{html.escape(what)}</td><td{' class="short"' if len(old + new) < 20 else ""}><span class="old">{html.escape(old)}</span> → <span class="new">{html.escape(new)}</span></td></tr>'
                   for what, old, new in entry.get("values", []))
    picture = f'<img src="{up}{icon}" alt="" width="64" height="64">' if icon else ""
    return (f'<div class="entry{"" if icon else " bare"}">{picture}<div><h3>{html.escape(entry["title"])}</h3>'
            + items(entry.get("lines", [])) + (f"<table>{rows}</table>" if rows else "")
            + (clip(entry["clip"], up, entry["title"]) if entry.get("clip") else "")
            + (f'<img class="picture" src="{up}media/{entry["still"]}.jpg" alt="{html.escape(entry["title"])}">' if entry.get("still") else "")
            + (f'<p class="waits">Still to come: {html.escape(entry["waits"])}</p>' if entry.get("waits") else "") + "</div></div>")


def patch_body(patch: dict, up: str) -> str:
    """The groups in the order of the file: what the patch is about comes first."""
    groups = "\n".join(f"<h2>{html.escape(g['name'])}</h2>\n" + "\n".join(entry_html(e, icon_path(e["icon"]) if e["icon"] else "", up) for e in g["entries"])
                       for g in patch["groups"])
    return (f'<h1>{html.escape(patch["title"])}</h1>\n<p class="note">Patch {patch["version"]}, {patch["date"]}</p>\n'
            + (f'<img class="picture" src="{up}media/{patch["picture"]}.jpg" alt="{html.escape(patch["alt"])}">\n' if patch["picture"] else "") +
            f'<p class="lead">{html.escape(patch["intro"])}</p>\n{groups}')


def icon_path(icon: str) -> str:
    return f"icons/{icon.removeprefix('item:')}.png" if icon.startswith("item:") else f"icons/{icon}.jpg"


def pages_url(repo: str) -> str:
    owner, name = repo.split("/")
    return f"https://{owner}.github.io/{name}/"


def issues_url(repo: str) -> str:
    return f"https://github.com/{repo}/issues"


def zip_name(root: Path, version: str) -> str:
    return f"{kit.slug(root)}-{version}-windows.zip"


def zip_url(root: Path, repo: str, version: str) -> str:
    return f"https://github.com/{repo}/releases/download/{version}/{zip_name(root, version)}"


def front_body(game: str, about: dict, newest: dict | None, link: str, bytes_: int, keys: list[tuple[str, str]], has_clip: bool) -> str:
    e = html.escape
    size = f", {bytes_ / 1e6:.0f} MB" if bytes_ else ""
    version = newest["version"] if newest else ""
    get = (f'<a class="get" href="{e(link)}">Download {e(game)} {version} for Windows{size}</a>' if link
           else '<span class="get off">No build to download at the moment</span>')
    news = (f'<h2>Newest patch</h2>\n<p><a href="patches/{version}.html">{version}: {e(newest["title"])}</a></p>\n<p>{e(newest["intro"])}</p>' if newest else "")
    say = f'<p><a href="{e(issues_url(about["repo"]))}">Write to us here.</a> {e(about["say"])}</p>' if about["repo"] else ""
    return "\n".join([
        f"<h1>{e(game)}</h1>", f'<p class="lead">{e(about["tagline"])}</p>', clip("front", "", f"{game}, from the game") if has_clip else "",
        "<h2>The game</h2>", *[f"<p>{e(p)}</p>" for p in about["pitch"]],
        '<h2 id="download">Download</h2>', f"<p>{e(about['state'])}</p>", f"<p><strong>{e(about['adults'])}</strong></p>" if about["adults"] else "", f"<p>{get}</p>", "<p>You need:</p>", items(about["needs"]), f"<p>{e(about['start'])}</p>",
        "<h3>The first start</h3>", *[f"<p>{e(p)}</p>" for p in about["windows"]],
        news, ("<h2>Keys</h2>\n<dl>" + "".join(f"<dt>{e(k)}</dt><dd>{e(what)}</dd>" for k, what in keys) + "</dl>") if keys else "",
        "<h2>Tell us what you think</h2>", "<p>We change the game after what people say about it. What helps most:</p>", items(about["ask"]), say])


def find_bundle(version: str, roots: list[Path]) -> Path | None:
    """The zip `gk release <version>` made, here or in the main checkout."""
    return next((p for r in roots if (p := r / ".gk/release" / zip_name(roots[0], version)).exists()), None)


def build(root: Path, main_root: Path, out: Path, online: dict[str, int] | None = None, drafts: bool = False) -> Path:
    """`online`: version -> size of its zip, of those that can be downloaded from the public repo; only they are on the site.
    None: the site for this computer, with all versions and the zip made here. `drafts`: with the unfinished ones too, to look at them; never online."""
    site, about, game = root / "site", about_of(root), kit.title(root)
    if drafts and online is not None:
        raise SystemExit("Drafts are only for this computer")
    ready = [p for p in patches(site) if (drafts or not p["draft"]) and (online is None or p["version"] in online)]
    if gone := set(online or {}) - {p["version"] for p in ready}:
        raise SystemExit(f"No finished notes here for {', '.join(sorted(gone))}, which is online: git pull")
    newest = ready[0] if ready else None
    bundle = find_bundle(newest["version"], [root, main_root]) if newest and online is None else None
    link, size = (f"download/{bundle.name}", bundle.stat().st_size) if bundle else ("", 0)
    if newest and online is not None:
        link, size = zip_url(root, about["repo"], newest["version"]), online[newest["version"]]
    has_clip = (site / "media/front.mp4").exists()
    keys = keys_of((root / about["keys_from"]).read_text(encoding="utf-8")) if about["keys_from"] else [(k, what) for k, what in about["keys"]]
    pages = {"index.html": page(game, "", front_body(game, about, newest, link, size, keys, has_clip), game, about["footer"])}
    rows = "".join(f'<li><a href="{p["version"]}.html">{p["version"]}: {html.escape(p["title"])}</a>, {p["date"]}</li>' for p in ready)
    pages["patches/index.html"] = page(f"{game} patches", "../", f"<h1>Patches</h1>\n<ul>{rows}</ul>", game, about["footer"])
    files = {"style.css": site / "style.css"}
    files |= {f"fonts/{f.name}": f for f in (site / "fonts").glob("*") if f.suffix in (".ttf", ".woff2", ".txt")}
    media = {"front"} if has_clip or online is not None else set()  # nothing goes online without it
    for p in ready:
        pages[f"patches/{p['version']}.html"] = page(f"{game} {p['version']}: {p['title']}", "../", patch_body(p, "../"), game, about["footer"])
        if p["picture"]:
            files[f"media/{p['picture']}.jpg"] = site / "media" / f"{p['picture']}.jpg"
        for entry in (e for g in p["groups"] for e in g["entries"]):
            icon = entry["icon"]
            if icon:
                files[icon_path(icon)] = root / about["item_pictures"] / f"{icon[5:]}.png" if icon.startswith("item:") else site / "icons" / f"{icon}.jpg"
            media |= {entry["clip"]} if entry.get("clip") else set()
            if entry.get("still"):
                files[f"media/{entry['still']}.jpg"] = site / "media" / f"{entry['still']}.jpg"
    files |= {f"media/{m}.{end}": site / "media" / f"{m}.{end}" for m in media for end in ("mp4", "jpg")}

    wrong = [f"{name}: {what}" for name, text in pages.items() for what in told(text, about["never"], [link, issues_url(about["repo"])], people(root, about))]
    wrong += [f"missing: {f}" for f in files.values() if not f.is_file()]
    wrong += [f"{p['version']}, {e['title']}: still waits for {e['waits']}" for p in ready if not p["draft"]
              for g in p["groups"] for e in g["entries"] if e.get("waits")]
    if wrong:
        raise SystemExit("FAIL the site is not built\n  " + "\n  ".join(wrong))
    shutil.rmtree(out, ignore_errors=True)
    for name, text in pages.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    for name, src in files.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, out / name)
    if bundle:  # so that the button works on this computer; a link costs no space
        (out / "download").mkdir()
        try:
            os.link(bundle, out / "download" / bundle.name)
        except OSError:
            shutil.copyfile(bundle, out / "download" / bundle.name)
    return out / "index.html"


def main(argv: list[str], root: Path, main_root: Path) -> int:
    p = argparse.ArgumentParser(prog="gk", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("patch", help="draft the notes of a version")
    s.add_argument("version", help="like 0.2.0")
    s.add_argument("--since", help="commit to start after; default: where the version before it ended")
    s = sub.add_parser("site", help="build the website and open it")
    s.add_argument("--no-open", action="store_true", help="only build it")
    s.add_argument("--drafts", action="store_true", help="with the notes that are still a draft, to look at them")
    a = p.parse_args(argv)
    if a.cmd == "patch":
        return cmd_draft(a.version, a.since, root)
    index = build(root, main_root, root / ".gk/site", drafts=a.drafts)
    print(f"site: {index}  (on this computer only)")
    for draft_ in (d for d in patches(root / "site") if d["draft"]):
        print(f"{'shown, but' if a.drafts else 'left out,'} still a draft: {draft_['version']}")
    if not a.no_open:
        webbrowser.open(index.as_uri())
    return 0
