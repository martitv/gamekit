"""Builds the interactive GDD page: design/.site/index.html

Everything shown is derived from files in design/ (sections, style guides, reference
ledgers, devlogs) plus GitHub issues. Nothing is stored in the page itself.
Each tab answers one question: Now (what needs me), Aim (what are we making), Things and Systems
(what is it, how does it work), Rules (how must it look and sound), Feed (what happened),
Under the hood (what runs better, and how it stands).
tools/gdd_page/ is the same for every game; design/page/skin.css dresses it as this one.
"""
from __future__ import annotations

import fnmatch
import html
import json
import math
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import markdown

from gk import judge_of

STATUS = ["Idea", "In Design", "Approved", "Implemented"]
STATUS_WEIGHT = {"Idea": 0.1, "In Design": 0.35, "Approved": 0.6, "Implemented": 1.0}
TIERS = ["T0", "T1", "T2", "T3"]
TIER_NAME = {"T0": "greybox", "T1": "readable", "T2": "styled", "T3": "polished"}
XP = {"owner": 20, "candidate": 5, "accepted": 30, "rejected": 3, "snapshot": 10, "issue": 25, "ruling": 15}
E = html.escape
STATE_WORD = {"candidate": "no verdict", "selected": "liked"}  # what a ledger state means to the person who judges
HINT = re.compile(r"^A verdict that came up a second time\..*\n`- <pattern>.*`\n?", re.M)  # for whoever writes a style guide, not for who reads it
PAGE = Path(__file__).resolve().with_name("gdd_page")
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[3:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    return meta, text[end + 4:].lstrip("\n")


def md(text: str) -> str:
    return markdown.markdown(spaced(text), extensions=["tables", "fenced_code", "sane_lists"])


def spaced(text: str) -> str:
    """Blank lines where the writer meant a new list or paragraph; Markdown runs them together without."""
    out: list[str] = []
    in_list = in_code = False
    for line in text.splitlines():
        prev = out[-1] if out else ""
        in_code ^= line.startswith("```")
        item = bool(re.match(r"(-|\d+\.) ", line))
        if not in_code and prev.strip() and line.strip():
            ended = bool(re.search(r"""[.:!?)"`*]$""", prev.rstrip()))
            if (item and not in_list) or (line.startswith("**") and ended) or (in_list and not item and line[0] not in " \t" and ended):
                out.append("")
        in_list = item or (in_list and line.startswith((" ", "\t")))
        out.append(line)
    return "\n".join(out)


def jsonl(p: Path, key: str) -> list[dict]:
    rows: dict[str, dict] = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                rows[row[key]] = row
            except (json.JSONDecodeError, KeyError):
                continue
    return list(rows.values())


def github(root: Path, use_gh: bool) -> dict[str, list[dict]]:
    """Issues and pull requests. What GitHub said last is kept, for a build without it (after a veto)."""
    kept = root / "design" / ".site" / "github.json"
    try:
        old = json.loads(kept.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        old = {}
    asks = {"issues": ["issue", "list", "--state", "all", "--json", "number,title,state,labels,assignees,body,url,createdAt"],
            "pulls": ["pr", "list", "--state", "merged", "--json", "number,title,body,url,author,mergedAt,mergeCommit"],
            "open_pulls": ["pr", "list", "--state", "open", "--json", "number,title,body,url,isDraft"],
            "playtests": ["issue", "list", "--search", "label:play,needs-playtest", "--json", "number,comments"]}
    running = {}
    for key, ask in asks.items() if use_gh else ():
        try:
            running[key] = subprocess.Popen(["gh", *ask, "--limit", "1000"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            pass
    for key, p in running.items():
        try:
            out, _ = p.communicate(timeout=40)
            if p.returncode == 0:
                old[key] = json.loads(out.decode("utf-8", "replace"))
        except subprocess.TimeoutExpired:
            p.kill()
        except json.JSONDecodeError:
            pass
    if use_gh:
        kept.parent.mkdir(exist_ok=True)
        kept.write_text(json.dumps(old), encoding="utf-8")
    return {key: old.get(key, []) for key in asks}


def media_tag(row: dict, cache: Path) -> str:
    cap = E(row.get("caption") or row.get("note") or row.get("id", ""))
    if row.get("url"):
        return f'<a class="linkref" href="{E(row["url"])}" target="_blank">{cap}</a>'
    rel = row.get("file", "")
    if not rel:
        return '<div class="missing">the file is lost</div>'
    src = "../media/" + rel
    if not (cache / rel).exists():
        return f'<div class="missing">not pulled<br><code>{E(rel)}</code></div>'
    kind = row.get("kind", "image")
    ext = Path(rel).suffix.lower()
    if kind == "video" or ext in (".mp4", ".webm"):
        return f'<video src="{E(src)}" controls loop muted preload="metadata"></video>'
    if kind == "audio" or ext in (".wav", ".ogg", ".mp3"):
        return f'<audio src="{E(src)}" controls preload="none"></audio>'
    if ext in PICTURES:
        return f'<img src="{E(src)}" loading="lazy" alt="{cap}" onclick="zoom(this)">'
    return f'<a class="linkref" href="{E(src)}">{E(rel)}</a>'


def ref_card(row: dict, cache: Path) -> str:
    bits = [f'<span class="chip s-{row["state"]}">{STATE_WORD.get(row["state"], row["state"])}</span>', f'<b>{E(row["id"])}</b>']
    if row.get("caption"):
        bits.append(f'<div class="cap">{E(row["caption"])}</div>')
    meta = " · ".join(E(str(row[k])) for k in ("provider", "model", "by") if row.get(k))
    extra = ""
    if judge_of(row) == "ai":
        extra += '<div class="meta">AI picked this.</div>'
    if row.get("reason"):
        extra += f'<div class="reason">{E(row["reason"])}</div>'
    if row.get("parent"):
        extra += f'<div class="meta">edit of {E(row["parent"])}</div>'
    if row.get("prompt"):
        extra += f'<details><summary>prompt</summary><p>{E(row["prompt"])}</p></details>'
    return (f'<figure class="ref" id="r-{E(row.get("_ledger", ""))}-{E(row["id"])}">{media_tag(row, cache)}<figcaption>{" ".join(bits)}'
            f'<div class="meta">{meta}</div>{extra}</figcaption></figure>')


def bar(value: float, label: str = "") -> str:
    pct = round(max(0.0, min(1.0, value)) * 100)
    return f'<div class="bar" title="{pct}%"><i style="width:{pct}%"></i><span>{E(label) or str(pct) + "%"}</span></div>'


def pips(tier: str) -> str:
    cur = TIERS.index(tier) if tier in TIERS else -1
    return '<span class="pips">' + "".join(
        f'<i class="{"on" if i <= cur else ""}" title="{t} {TIER_NAME[t]}">{t}</i>' for i, t in enumerate(TIERS)) + "</span>"


def load(root: Path, use_gh: bool = True) -> dict:
    """Everything the page and `gk gdd now` are made of."""
    design = root / "design"
    meta, intro = front_matter((design / "GDD.md").read_text(encoding="utf-8"))
    title = meta.get("title") or "Game Design Document"

    sections: list[dict] = []
    for f in sorted((design / "sections").glob("*.md")):
        if f.name.startswith("_"):
            continue
        m, body = front_matter(f.read_text(encoding="utf-8"))
        slug = re.sub(r"^\d+-", "", f.stem)
        refs = [dict(r, _ledger=slug) for r in jsonl(design / "refs" / f"{slug}.jsonl", "id")]
        sections.append({
            "slug": slug, "file": f.name, "title": m.get("title") or slug.replace("-", " ").title(),
            "status": m.get("status") if m.get("status") in STATUS else "Idea",
            "tier": m.get("tier", ""), "feel": m.get("feel_critical", "").lower() in ("true", "yes", "1"),
            "owners": [o.strip() for o in m.get("owners", "").strip("[]").split(",") if o.strip()],
            "body": body, "refs": refs})

    styles = []
    for f in sorted((design / "style").glob("*.md")):
        m, body = front_matter(f.read_text(encoding="utf-8"))
        rulings = re.findall(r"^- .*\(.*\d{4}-\d{2}-\d{2}.*\)\s*$", body, re.M)
        styles.append({"slug": f.stem, "title": m.get("title") or f.stem.title(), "body": body,
                       "rulings": rulings, "refs": [dict(r, _ledger=f"style-{f.stem}")
                                                     for r in jsonl(design / "refs" / f"style-{f.stem}.jsonl", "id")]})

    entities: list[dict] = []
    for f in sorted((design / "compendium").glob("*.md")):
        if f.name.startswith("_"):
            continue
        m, body = front_matter(f.read_text(encoding="utf-8"))
        entities.append({"slug": f.stem, "title": m.get("title") or f.stem.replace("-", " ").title(),
                         "group": m.get("group") or "Other", "section": m.get("section", ""), "target": m.get("target", ""),
                         "order": int(m.get("order") or 99), "body": body, "refs": []})
    by_entity = {e["slug"]: e for e in entities}
    for s in sections + styles:  # a reference tagged with an entity lives on that entity's page
        keep = []
        for r in s["refs"]:
            (by_entity[r["entity"]]["refs"] if r.get("entity") in by_entity else keep).append(r)
        s["own_refs"] = keep
    for e in entities:  # parts of a decided take (e.g. one sound of an accepted kit) share its verdict
        ids = {r["id"]: r for r in e["refs"]}
        for r in e["refs"]:
            parent = ids.get(r.get("parent", ""))
            if parent and r["state"] == "candidate" and parent["state"] in ("accepted", "rejected"):
                # a take made after its parent was rejected is the redo: it still needs a verdict
                if parent["state"] == "rejected" and r.get("at", "") > parent.get("decided_at", ""):
                    continue
                r["state"] = parent["state"]
    for e in entities:  # what only the History of a page names waits for nobody
        now, _, past = e["body"].partition("\n## History\n")
        named = [set(re.findall(r"`([\w*-]+)`", t)) for t in (now, past)]
        for r in e["refs"]:
            r["_past"] = r["id"] not in named[0] and any(fnmatch.fnmatchcase(r["id"], n) for n in named[1])
    group_order = ["Player", "Enemies", "Characters", "World", "Places", "Items", "Mechanics", "Audio", "Art direction"]
    entities.sort(key=lambda e: (group_order.index(e["group"]) if e["group"] in group_order else 99, e["order"], e["title"]))

    devlog: list[dict] = []
    for f in sorted((design / "devlog").glob("*.jsonl")):
        devlog += jsonl(f, "id")
    devlog.sort(key=lambda r: r.get("at", ""))

    said = github(root, use_gh)
    by_section: dict[str, list[dict]] = defaultdict(list)
    for it in said["issues"]:
        for slug in re.findall(r"GDD(?: section)?:\s*`?([a-z0-9-]+)", it.get("body") or "", re.I):
            by_section[re.sub(r"^\d+-", "", slug.lower())].append(it)
    return {"title": title, "intro": intro, "sections": sections, "styles": styles, "entities": entities, "devlog": devlog,
            "by_section": by_section, **said}


def is_picture(row: dict) -> bool:
    return Path(row.get("file", "")).suffix.lower() in PICTURES


def targets(e: dict) -> tuple[str, list[dict]]:
    """What the thing must become: `target:` in its front matter (reference ids), else the first accepted picture, else a liked one."""
    ids = {r["id"]: r for r in e["refs"]}
    named = [ids[t] for t in re.split(r"[,\s]+", e["target"].strip("[]")) if t in ids]
    if named:
        return "What we are aiming for", named
    for state, word in (("accepted", "What we are aiming for"), ("selected", "Leaning towards, not final")):
        if found := next((r for r in e["refs"] if r["state"] == state and is_picture(r)), None):
            return word, [found]
    return "", []


def topics(page: str) -> str:
    """Long design text as a list one can scan: each paragraph that opens with a bold name folds, up to the next one."""
    parts = re.split(r"(?=<p><strong>)|(?=<h[23]>)", page)
    if sum(p.startswith("<p><strong>") for p in parts) < 4:
        return page
    out = ""
    for p in parts:
        m = re.match(r"<p><strong>(.*?)</strong>\s*(.*)", p, re.S)
        if not m:
            out += p
            continue
        words = re.sub(r"<[^>]+>", "", m[2])
        out += (f'<details class="topic"><summary><b>{m[1].rstrip(".:")}</b><span>{words[:170].lstrip(".:, ")}</span></summary>'
                f'<div><p>{m[2]}</div></details>')
    return out


def skin(root: Path, out_dir: Path) -> str:
    """The game's own look for this page (design/page/skin.css); the pictures and fonts it names are copied beside the page."""
    css = root / "design" / "page" / "skin.css"
    if not css.exists():
        return ""

    def bring(m: re.Match) -> str:
        src = root / "game" / "assets" / m[1]
        if not src.exists():
            print(f"skin.css: no game/assets/{m[1]}")
            return "none"
        to = out_dir / "skin" / m[1]
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, to)
        return f"url(skin/{m[1]})"

    return re.sub(r"url\(game:([^)]+)\)", bring, css.read_text(encoding="utf-8"))


def build(root: Path, cache: Path, use_gh: bool = True) -> Path:
    import gdd_decided
    import gdd_feed  # both use the cards of this file
    import gdd_hood
    import gdd_library
    import gdd_now
    import gdd_show
    data = load(root, use_gh)
    title, sections, styles, entities, devlog = (data[k] for k in ("title", "sections", "styles", "entities", "devlog"))
    all_issues, by_section = data["issues"], data["by_section"]
    now = gdd_now.gather(data)
    out_dir = root / "design" / ".site"
    out_dir.mkdir(exist_ok=True)

    all_refs = {r["id"]: r for h in sections + styles for r in h["refs"]}
    issue_title = {str(i["number"]): i for i in all_issues}
    home = {}  # the page a reference is shown on
    for h, pid in [(e, f'e-{e["slug"]}') for e in entities] + [(s, f's-{s["slug"]}') for s in sections] + [(s, f'g-{s["slug"]}') for s in styles]:
        for r in h.get("own_refs", h["refs"]):
            home[r["id"]] = pid

    def linked(page: str) -> str:
        """`#12` goes to the issue, a reference id shows its picture, a section file name goes to its page."""
        def code(m: re.Match) -> str:
            name = html.unescape(m[1])
            if r := all_refs.get(name):
                show = f' data-pic="../media/{E(r["file"])}"' if is_picture(r) else ""
                return f'<a class="refid" href="#{home[name]}"{show}>{m[1]}</a>'
            if s := next((s for s in sections if name in (s["file"], s["file"][:-3], s["slug"])), None):
                return f'<a href="#s-{s["slug"]}">{E(s["title"])}</a>'
            return m[0]

        def issue(m: re.Match) -> str:
            i = issue_title.get(m[1])
            return f'<a class="no" href="{E(i["url"])}" target="_blank" title="{E(i["title"])}">#{m[1]}</a>' if i else m[0]

        page = re.sub(r"<code>([^<]+)</code>", code, page)
        bits = re.split(r"(<a\b.*?</a>|<code>.*?</code>|<[^>]+>)", page, flags=re.S)
        return "".join(b if b.startswith("<") else re.sub(r"(?<![\w&])#(\d+)\b", issue, b) for b in bits)

    def prose(text: str) -> str:
        text, made = gdd_show.cut(text, root, out_dir)
        page = gdd_show.paste(linked(md(text)), made)
        return re.sub(r'<img[^>]*src="([^"]+\.(?:mp4|webm))"[^>]*>', r'<video src="\1" controls loop muted preload="metadata"></video>', page)

    def thing(body: str) -> str:
        """An entry: what counts now, and under `## History` everything older, folded topic by topic."""
        now, _, past = body.partition("\n## History\n")
        out = prose(now)
        if past:
            first, *old = re.split(r"^### ", past, flags=re.M)
            out += (f'<h2>History</h2><details class="fold"><summary>Older rounds <em>{len(old)}</em></summary>{prose(first)}'
                    + "".join(f'<details class="fold"><summary>{E(name.strip())}</summary>{prose(text)}</details>' for name, _, text in (o.partition("\n") for o in old)) + "</details>")
        return out

    def issue_row(i: dict, extra: str = "") -> str:
        p = gdd_now.priority(i)
        who = ", ".join(a["login"] for a in i.get("assignees") or [])
        return (f'<li><span class="pr {p}">{p if p != "P9" else "-"}</span><a href="{E(i["url"])}" target="_blank"><span class="no">#{i["number"]}</span> {E(i["title"])}</a>'
                f'<span class="meta">{E(who)}</span>{extra}</li>')

    def rows(items: list[str], nothing: str) -> str:
        return f'<ul class="rows">{"".join(items)}</ul>' if items else f'<p class="meta">{nothing}</p>'

    pages: list[tuple[str, str, str]] = []  # id, tab it belongs to, html
    tabs = [("now", "Now"), ("feed", "Feed"), ("hood", "Under the hood"), ("aim", "Aim"), ("things", "Things"), ("systems", "Systems"), ("rules", "Rules"), ("library", "Library")]
    library = gdd_library.catalogue(root / "design")

    # ---- Now
    look = next((e for e in entities if e["slug"] == "the-look"), None)
    look_pics = [r for r in targets(look)[1] if is_picture(r)] if look else []
    look_src = "../media/" + look_pics[0]["file"] if look_pics else ""
    play = gdd_decided.playtest_html(now["play"], {p["number"]: [c.get("body", "") for c in p.get("comments") or []] for p in data["playtests"]})
    decisions = gdd_decided.gather(data, root)
    gdd_decided.save_index(decisions, out_dir)

    def pick_card(p: dict) -> str:
        e, takes = p["entity"], p["takes"]
        shots = "".join(f'<i class="slot">{media_tag(r, cache)}</i>' for r in takes if is_picture(r))
        kinds = defaultdict(int)
        for r in takes:
            kinds["picture" if is_picture(r) else {"video": "clip", "audio": "sound"}.get(r.get("kind", ""), "other")] += 1
        return (f'<a class="pick" href="#e-{e["slug"]}"><b>{E(e["title"])}</b><span class="meta">{", ".join(f"{n} {k}{'s' * (n > 1)}" for k, n in kinds.items())}</span>'
                f'<span class="shots">{shots}</span></a>')

    pick = "".join(map(pick_card, now["pick"]))
    decide = [issue_row(i) for i in now["decide"]]
    asked = [f'<li><a href="#s-{q["section"]["slug"]}"><b>{E(q["section"]["title"])}</b></a><span class="q">{linked(md(q["question"]))}</span></li>' for q in now["asked"]]
    pull_rows = [f'<li><span class="pr">PR</span><a href="{E(p["url"])}" target="_blank"><span class="no">#{p["number"]}</span> {E(p["title"])}</a></li>' for p in now["pulls"]]
    pitch = re.search(r"^> (.*)$", data["intro"], re.M)
    n_takes = sum(len(p["takes"]) for p in now["pick"])
    settle = [issue_row(i) for i in now["settle"]]
    pages.append(("now", "now", f'''
<div class="banner{"" if look_src else " bare"}" style="background-image:url('{E(look_src)}')"><div><h1>{E(title)}</h1><p>{E(pitch[1]) if pitch else ""}</p></div></div>
<div class="needs frame"><div class="crest" aria-hidden="true"><i></i></div><h2>Needs you</h2>
<div class="needs-in"><div>{play}</div>
<div><h3>Decide <em>{len(decide)}</em></h3>{rows(decide, "Nothing to decide.")}</div></div>{gdd_decided.section(decisions, cache)}</div>
<div class="cols"><div class="panel"><h3>Being built</h3>{rows([issue_row(i) for i in now["building"]] + pull_rows, "Nothing in flight.")}</div>
<div class="panel"><h3>Next, free to claim</h3>{rows([issue_row(i) for i in now["next"][:8]], "Nothing ready.")}{f'<p class="meta">{len(now["next"]) - 8} more on the board</p>' if len(now["next"]) > 8 else ""}</div>
</div>
<details class="panel settle"><summary><b>AI settles these</b> <span class="meta">{len(settle)} design issues, {len(asked)} open questions, {n_takes} pictures and clips. Step in where you care.</span></summary>
{rows(settle, "No design issues.")}{f"<ul class='rows asked'>{''.join(asked)}</ul>" if asked else ""}{f"<div class=picks>{pick}</div>" if pick else ""}</details>'''))

    # ---- Aim
    parts = re.split(r"^## ", data["intro"], flags=re.M)
    aim = {name.strip(): text for name, _, text in (p.partition("\n") for p in parts[1:])}
    pillars = "".join(f"<li>{x}</li>" for x in re.findall(r"<li>(.*?)</li>", prose(aim.pop("Pillars", "")), re.S))
    aim_look = (f'<figure class="target wide">{media_tag(look_pics[0], cache)}<figcaption><b>The look.</b> Everything is judged against this picture. '
                f'<a href="#g-master">The rules it sets</a></figcaption></figure>') if look_pics else ""
    pages.append(("aim", "aim", f'<h1>What we are making</h1><blockquote class="pitch">{E(pitch[1]) if pitch else ""}</blockquote>{aim_look}'
                  + (f'<h2>Pillars</h2><ol class="pillars">{pillars}</ol>' if pillars else "")
                  + "".join(f'<h2>{E(name)}</h2><div class="prose">{prose(text)}</div>' for name, text in aim.items())))

    # ---- Things
    def thumb(e: dict) -> str:
        pics = [r for r in targets(e)[1] if is_picture(r)]
        if pics:
            return media_tag(pics[0], cache)
        kinds = {r.get("kind") for r in e["refs"]}
        return f'<span class="none">{"sounds" if "audio" in kinds else "clips" if "video" in kinds else "nothing picked yet" if e["refs"] else "no picture yet"}</span>'

    def standing(e: dict) -> str:
        return "" if any(r["state"] == "accepted" for r in e["refs"]) else '<span class="chip">no target yet</span>'

    groups = list(dict.fromkeys(e["group"] for e in entities))
    things = '<h1>Things</h1><p class="lead">Everything in the game, one page each: what it is, what it must look and sound like, what is still open.</p>'
    for g in groups:
        things += f'<h2>{E(g)}</h2><div class="cards">' + "".join(
            f'<a class="card" href="#e-{e["slug"]}"><div class="thumb">{thumb(e)}</div><h3>{E(e["title"])}</h3>{standing(e)}</a>'
            for e in entities if e["group"] == g) + "</div>"
    pages.append(("things", "things", things))

    def gallery(refs: list[dict]) -> str:
        return f'<div class="gallery">{"".join(ref_card(r, cache) for r in refs)}</div>'

    def takes(refs: list[dict], shown: list[dict] = ()) -> str:
        """References by what a reader does with them: go by, look back at."""
        wait, out = gdd_now.sort_takes(refs), ""
        good = [r for r in refs if r["state"] == "accepted" and r not in shown]
        if good:
            out += "<h2>Accepted</h2>"
            sorts = [(label, [r for r in good if test(r)]) for label, test in (
                ("Pictures", is_picture), ("Clips", lambda r: r.get("kind") == "video" or Path(r.get("file", "")).suffix.lower() in (".mp4", ".webm")),
                ("Sounds", lambda r: r.get("kind") == "audio"))]
            seen = [r["id"] for _, rs in sorts for r in rs]
            sorts.append(("Other", [r for r in good if r["id"] not in seen]))
            sorts = [(label, rs) for label, rs in sorts if rs]
            out += "".join((f"<h3>{label}</h3>" if len(sorts) > 1 else "") + gallery(rs) for label, rs in sorts)
        if wait["liked"]:
            out += f'<h2>Liked, not final</h2>{gallery(wait["liked"])}'
        for label, rs in (("No verdict yet: AI picks", wait["new"]), ("Overtaken: no verdict, but a later one was accepted", wait["settled"]),
                          ("Of older rounds, see History", wait["past"]),
                          ("Rejected, and why", [r for r in refs if r["state"] == "rejected"])):
            if rs:
                out += f'<details class="fold"><summary>{label} <em>{len(rs)}</em></summary>{gallery(rs)}</details>'
        return out

    for e in entities:
        word, pics = targets(e)
        sec = next((x for x in sections if x["slug"] == e["section"]), None)
        link = f'<a href="#s-{sec["slug"]}">How it works: {E(sec["title"])}</a>' if sec else ""
        aim_html = (f'<div class="aimed"><h3>{word}</h3>' + "".join(
            f'<figure class="target">{media_tag(r, cache)}<figcaption>{E(r["id"])}</figcaption></figure>' for r in pics) + "</div>") if pics else ""
        name = re.escape(re.sub(r"^The ", "", e["title"]))
        work = [i for i in all_issues if i["state"] == "OPEN" and re.search(rf"\b{name}(s|es)?\b", i["title"], re.I)]
        work_html = f'<h2>Open tasks</h2>{rows([issue_row(i) for i in work], "")}' if work else ""
        pages.append((f'e-{e["slug"]}', "things", f'<div class="thing{"" if pics else " bare"}"><div><p class="crumb"><a href="#things">Things</a> / {E(e["group"])}</p>'
                      f'<h1>{E(e["title"])}</h1><p>{standing(e)} {link}</p><div class="prose">{thing(e["body"])}</div></div>{aim_html}</div>'
                      + (takes(e["refs"], pics) or '<p class="meta">No references yet. Run /reference.</p>')
                      + gdd_library.on_entity(library, e["slug"], cache) + work_html))

    # ---- Systems
    cards = ""
    for s in sections:
        its = by_section.get(s["slug"], [])
        intent = re.search(r"^## Intent\s*(.+?)(?=\n\n|\n## |\Z)", s["body"], re.M | re.S)
        asks = len(gdd_now.questions(s["body"]))
        left = sum(i["state"] != "CLOSED" for i in its)
        cards += (f'<a class="card system" href="#s-{s["slug"]}"><h3>{E(s["title"])}</h3><p>{E(intent[1]) if intent else ""}</p>'
                  f'<div class="foot">{pips(s["tier"])}<span class="chip st-{s["status"].replace(" ", "")}">{s["status"]}</span>'
                  f'<span class="meta">{left} open task{"" if left == 1 else "s"}</span>{f"<span class=\'chip todo\'>{asks} open question{"s" if asks > 1 else ""}</span>" if asks else ""}</div></a>')
    pages.append(("systems", "systems", '<h1>Systems</h1><p class="lead">How the game works. The tier says how far the game itself is: '
                  + ", ".join(f"{t} {n}" for t, n in TIER_NAME.items()) + f'.</p><div class="cards two">{cards or "No sections yet. Run /kickoff."}</div>'))
    for s in sections:
        chunks = [(name.strip(), text.strip()) for name, _, text in (p.partition("\n") for p in re.split(r"^## ", s["body"], flags=re.M)[1:])]
        body_html, toc = "", ""
        for k, (name, text) in enumerate(chunks):
            if not re.sub(r"[-\s]", "", text):
                continue
            inner = prose(text)
            if name == "Intent":
                body_html += f'<div class="lead">{inner}</div>'
                continue
            cls = {"Look checklist": " checks", "Open questions": " asked-box"}.get(name, "")
            inner = topics(inner)
            fold = '<button class="all">Open all</button>' if 'class="topic"' in inner else ""
            toc += f'<button data-to="s-{s["slug"]}-{k}">{E(name)}</button>'
            body_html += f'<h2 id="s-{s["slug"]}-{k}">{E(name)}{fold}</h2><div class="prose{cls}">{inner}</div>'
        ents = [e for e in entities if e["section"] == s["slug"]]
        ent_html = '<h2>Things in it</h2><div class="cards small">' + "".join(
            f'<a class="card" href="#e-{e["slug"]}"><div class="thumb">{thumb(e)}</div><h3>{E(e["title"])}</h3></a>' for e in ents) + "</div>" if ents else ""
        its = sorted(by_section.get(s["slug"], []), key=lambda i: (gdd_now.priority(i), -i["number"]))
        still = [issue_row(i) for i in its if i["state"] != "CLOSED"]
        done = [issue_row(i) for i in its if i["state"] == "CLOSED"]
        issue_html = f'<h2 id="s-{s["slug"]}-tasks">Tasks</h2>{bar(len(done) / len(its), f"{len(done)} of {len(its)} done")}{rows(still, "None open.")}' if its else ""
        if done:
            issue_html += f'<details class="fold"><summary>Done <em>{len(done)}</em></summary>{rows(done, "")}</details>'
        toc += f'<button data-to="s-{s["slug"]}-tasks">Tasks</button>' if its else ""
        numbers = {str(i["number"]) for i in its}
        log = [d for d in devlog if d.get("section") == s["slug"] or str(d.get("issue")) in numbers]
        log_html = f'<details class="fold"><summary>How it changed <em>{len(log)}</em></summary>{timeline(log, cache)}</details>' if log else ""
        pages.append((f's-{s["slug"]}', "systems", f'<p class="crumb"><a href="#systems">Systems</a></p><h1>{E(s["title"])}</h1>'
                      f'<p>{pips(s["tier"])} <span class="chip st-{s["status"].replace(" ", "")}">{s["status"]}</span> '
                      f'{"<span class=chip>feel-critical</span>" if s["feel"] else ""} <span class="meta">{E(", ".join(s["owners"]))} · design/sections/{E(s["file"])}</span></p>'
                      f'<div class="toc">{toc}</div>{body_html}{ent_html}{takes(s["own_refs"])}{issue_html}{log_html}'))

    # ---- Rules
    rules = '<h1>Rules</h1><p class="lead">How everything must look, move and sound. A verdict that comes up twice becomes a rule here.</p><div class="cards two">'
    for s in sorted(styles, key=lambda s: s["slug"] != "master"):
        first = re.search(r"^## Direction\s*(.+?)(?=\n\n|\n## |\Z)", s["body"], re.M | re.S)
        n, written = len(s["rulings"]), bool(first) and not first[1].startswith("Max 5 lines")  # the template's own words
        rules += (f'<a class="card system" href="#g-{s["slug"]}"><h3>{E(s["title"])}</h3><p>{re.sub("<[^>]+>", "", md(first[1])) if written else ""}</p>'
                  f'<div class="foot"><span class="meta">{n} verdict{"" if n == 1 else "s"} that came up twice</span>{"" if written else "<span class='chip todo'>no direction yet</span>"}</div></a>')
    glossary = root / "design" / "ubiquitous-language.md"
    if glossary.exists():
        rules += '<a class="card system" href="#words"><h3>Words</h3><p>What each term means. Specs, code and talk use the same ones.</p></a>'
    pages.append(("rules", "rules", rules + "</div>"))
    for s in styles:
        pages.append((f'g-{s["slug"]}', "rules", f'<p class="crumb"><a href="#rules">Rules</a></p><h1>{E(s["title"])}</h1><p class="meta">design/style/{E(s["slug"])}.md</p>'
                      f'<div class="prose">{prose(HINT.sub("", s["body"]))}</div>{takes(s["own_refs"])}'))
    if glossary.exists():
        pages.append(("words", "rules", f'<p class="crumb"><a href="#rules">Rules</a></p><h1>Words</h1><div class="prose">{prose(front_matter(glossary.read_text(encoding="utf-8"))[1])}</div>'))

    # ---- Feed
    holders = ([{"title": e["title"], "href": f'#e-{e["slug"]}', "refs": e["refs"]} for e in entities]
               + [{"title": s["title"], "href": f'#s-{s["slug"]}', "refs": s["own_refs"]} for s in sections]
               + [{"title": s["title"], "href": f'#g-{s["slug"]}', "refs": s["own_refs"]} for s in styles])
    dated = ([{"title": f'{s["title"]} rules', "href": f'#g-{s["slug"]}', "body": s["body"]} for s in styles]
             + [{"title": s["title"], "href": f'#s-{s["slug"]}', "body": s["body"]} for s in sections])
    pages.append(("feed", "feed", gdd_feed.page(gdd_feed.entries(root, cache, data["pulls"], all_issues, holders, dated, devlog))))
    pages.append(("devlog", "feed", f'<h1>Before and after</h1>{timeline(devlog, cache) if devlog else "<p class=meta>No snapshots yet.</p>"}'))
    pages.append(("credits", "feed", credits(data)))
    pages.append(("hood", "hood", gdd_hood.page(gdd_hood.rows(root), gdd_hood.config(root), data["pulls"])))
    pages.append(("library", "library", gdd_library.page(library, root / "design", cache)))

    side = {"things": "".join(f'<h4>{E(g)}</h4>' + "".join(
                f'<a href="#e-{e["slug"]}">{E(e["title"])}' + "</a>"
                for e in entities if e["group"] == g) for g in groups),
            "systems": "".join(f'<a href="#s-{s["slug"]}">{E(s["title"])}</a>' for s in sections),
            "rules": "".join(f'<a href="#g-{s["slug"]}">{E(s["title"])}</a>' for s in sorted(styles, key=lambda s: s["slug"] != "master"))
                     + ('<a href="#words">Words</a>' if glossary.exists() else ""),
            "feed": '<a href="#feed">Everything</a><a href="#devlog">Before and after</a><a href="#credits">Credits</a>'}
    waiting = len(now["play"]) + len(now["decide"])
    nav = "".join(f'<a href="#{pid}" data-tab="{pid}">{label}{f" <em>{waiting}</em>" if pid == "now" and waiting else ""}</a>' for pid, label in tabs)
    find = "".join(f'<option value="{E(h["title"])}" data-to="{pid}">' for h, pid in
                   [(e, f'e-{e["slug"]}') for e in entities] + [(s, f's-{s["slug"]}') for s in sections] + [(s, f'g-{s["slug"]}') for s in styles])
    where = f"{E(root.name)} · " if (root / ".git").is_file() else ""  # a worktree: say which
    fill = {"title": E(title), "where": where, "folder": f"<em>{E(root.name)}</em>" if where else "", "css": (PAGE / "page.css").read_text(encoding="utf-8") + gdd_feed.CSS + gdd_hood.CSS + gdd_decided.CSS + (PAGE / "library.css").read_text(encoding="utf-8") + skin(root, out_dir), "nav": nav, "find": find,
            "look": E(look_src),
            "side": "".join(f'<nav data-tab="{t}">{x}</nav>' for t, x in side.items()),
            "body": "".join(f'<section id="{pid}" data-tab="{tab}">{content}</section>' for pid, tab, content in pages).replace('src="media/', 'src="../media/'),
            "js": (PAGE / "page.js").read_text(encoding="utf-8") + gdd_feed.JS + gdd_hood.JS + gdd_decided.JS + (PAGE / "library.js").read_text(encoding="utf-8")}
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m[1]], (PAGE / "page.html").read_text(encoding="utf-8"))
    for name in ("stage.js", "three.min.js"):  # fetched by page.js when a page shows a model
        shutil.copyfile(PAGE / name, out_dir / name)
    out = out_dir / "index.html"
    out.write_text(page, encoding="utf-8")
    return out


def credits(data: dict) -> str:
    """Milestones, and who did what."""
    sections, styles, devlog = data["sections"], data["styles"], data["devlog"]
    xp: dict[str, int] = defaultdict(int)
    deeds: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def award(person: str, what: str) -> None:
        if person:
            xp[person] += XP[what]
            deeds[person][what] += 1

    all_refs = [r for h in sections + styles for r in h["refs"]]
    for s in sections:
        for o in s["owners"]:
            award(o, "owner")
    for r in all_refs:
        award(r.get("by", ""), "candidate")
        if r["state"] in ("accepted", "rejected"):
            award(r.get("by", ""), r["state"])
    for d in devlog:
        award(d.get("by", ""), "snapshot")
    closed = [i for i in data["issues"] if i["state"] == "CLOSED"]
    for it in closed:
        for who in it.get("assignees") or []:
            award(who.get("login", ""), "issue")

    count = {st: sum(1 for s in sections if s["status"] == st) for st in STATUS}
    accepted = [r for r in all_refs if r["state"] == "accepted"]
    rejected = [r for r in all_refs if r["state"] == "rejected"]
    milestones = [
        ("First spark", "A section exists", len(sections) >= 1),
        ("Out of the fog", "No section is still an Idea", bool(sections) and count["Idea"] == 0),
        ("Green light", "First section Approved", count["Approved"] + count["Implemented"] >= 1),
        ("Eyes on the prize", "First accepted reference", len(accepted) >= 1),
        ("Mood board", "10 accepted references", len(accepted) >= 10),
        ("Kill your darlings", "10 rejected takes, each with a reason", len(rejected) >= 10),
        ("House style", "5 style patterns recorded", sum(len(s["rulings"]) for s in styles) >= 5),
        ("First playable", "First section Implemented", count["Implemented"] >= 1),
        ("Not just grey", "A section reached T2", any(s["tier"] in ("T2", "T3") for s in sections)),
        ("Paper trail", "10 devlog snapshots", len(devlog) >= 10),
        ("Shipping habit", "25 issues closed", len(closed) >= 25),
        ("Feature complete", "Every section Implemented", bool(sections) and count["Implemented"] == len(sections)),
    ]
    board = ""
    for person, points in sorted(xp.items(), key=lambda kv: -kv[1]):
        level = int(math.sqrt(points / 40)) + 1
        nxt, prev = 40 * level * level, 40 * (level - 1) * (level - 1)
        d = deeds[person]
        what = " · ".join(f"{d[k]} {label}" for k, label in (
            ("accepted", "accepted refs"), ("candidate", "takes"), ("rejected", "kills"), ("snapshot", "snapshots"),
            ("issue", "issues"), ("owner", "sections")) if d[k])
        board += (f'<div class="person"><div class="lvl">{level}</div><div><b>{E(person)}</b> <span class="meta">{points} xp</span>'
                  f'{bar((points - prev) / max(1, nxt - prev), f"{nxt - points} xp to level {level + 1}")}<div class="meta">{what}</div></div></div>')
    ms = "".join(f'<div class="ms {"got" if ok else ""}"><b>{E(name)}</b><span>{E(desc)}</span></div>' for name, desc, ok in milestones)
    return (f'<h1>Credits</h1>{board or "<p class=meta>Nobody has done anything yet.</p>"}<h2>Milestones</h2><div class="mss">{ms}</div>'
            f'<p class="meta">xp: accepted reference {XP["accepted"]}, closed issue {XP["issue"]}, section owner {XP["owner"]}, '
            f'snapshot {XP["snapshot"]}, take {XP["candidate"]}, rejected take +{XP["rejected"]}.</p>')


def timeline(rows: list[dict], cache: Path) -> str:
    by_issue: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_issue[str(r.get("issue", "?"))].append(r)
    out = ""
    for issue, items in sorted(by_issue.items(), key=lambda kv: kv[1][0].get("at", ""), reverse=True):
        cells = "".join(
            f'<figure class="ref">{media_tag(r, cache)}<figcaption><span class="chip g-{r["stage"]}">{r["stage"]}</span> '
            f'{E(r.get("note", ""))}<div class="meta">{E(r.get("by", ""))} · {E(r.get("at", "")[:10])}</div></figcaption></figure>'
            for r in sorted(items, key=lambda r: r.get("at", "")))
        out += f'<h3>#{E(issue)}</h3><div class="gallery strip">{cells}</div>'
    return out
