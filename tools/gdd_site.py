"""Builds the interactive GDD page: design/.site/index.html

Everything shown is derived from files in design/ (sections, style guides, reference
ledgers, devlogs) plus GitHub issues. Nothing is stored in the page itself.
"""
from __future__ import annotations

import html
import json
import math
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import markdown

STATUS = ["Idea", "In Design", "Approved", "Implemented"]
STATUS_WEIGHT = {"Idea": 0.1, "In Design": 0.35, "Approved": 0.6, "Implemented": 1.0}
TIERS = ["T0", "T1", "T2", "T3"]
TIER_NAME = {"T0": "greybox", "T1": "readable", "T2": "styled", "T3": "polished"}
XP = {"owner": 20, "candidate": 5, "accepted": 30, "rejected": 3, "snapshot": 10, "issue": 25, "ruling": 15}
E = html.escape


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
    return markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])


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


def issues(root: Path) -> list[dict]:
    try:
        r = subprocess.run(["gh", "issue", "list", "--state", "all", "--limit", "500", "--json",
                            "number,title,state,labels,assignees,body,url"], cwd=root, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=40)
        return json.loads(r.stdout) if r.returncode == 0 else []
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return []


def media_tag(row: dict, cache: Path) -> str:
    cap = E(row.get("caption") or row.get("note") or row.get("id", ""))
    if row.get("url"):
        return f'<a class="linkref" href="{E(row["url"])}" target="_blank">&#128279; {cap}</a>'
    rel = row.get("file", "")
    src = "../media/" + rel
    if not (cache / rel).exists():
        return f'<div class="missing">not pulled<br><code>{E(rel)}</code></div>'
    kind = row.get("kind", "image")
    ext = Path(rel).suffix.lower()
    if kind == "video" or ext in (".mp4", ".webm"):
        return f'<video src="{E(src)}" controls loop muted preload="metadata"></video>'
    if kind == "audio" or ext in (".wav", ".ogg", ".mp3"):
        return f'<audio src="{E(src)}" controls preload="none"></audio>'
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        return f'<img src="{E(src)}" loading="lazy" alt="{cap}" onclick="zoom(this)">'
    return f'<a class="linkref" href="{E(src)}">{E(rel)}</a>'


def ref_card(row: dict, cache: Path) -> str:
    bits = [f'<span class="chip s-{row["state"]}">{row["state"]}</span>', f'<b>{E(row["id"])}</b>']
    if row.get("caption"):
        bits.append(E(row["caption"]))
    meta = " · ".join(E(str(row[k])) for k in ("provider", "model", "by") if row.get(k))
    extra = ""
    if row.get("reason"):
        extra += f'<div class="reason">{E(row["reason"])}</div>'
    if row.get("parent"):
        extra += f'<div class="meta">edit of {E(row["parent"])}</div>'
    if row.get("prompt"):
        extra += f'<details><summary>prompt</summary><p>{E(row["prompt"])}</p></details>'
    return (f'<figure class="ref">{media_tag(row, cache)}<figcaption>{" ".join(bits)}'
            f'<div class="meta">{meta}</div>{extra}</figcaption></figure>')


def bar(value: float, label: str = "") -> str:
    pct = round(max(0.0, min(1.0, value)) * 100)
    return f'<div class="bar" title="{pct}%"><i style="width:{pct}%"></i><span>{E(label) or str(pct) + "%"}</span></div>'


def pips(tier: str) -> str:
    cur = TIERS.index(tier) if tier in TIERS else -1
    return '<span class="pips">' + "".join(
        f'<i class="{"on" if i <= cur else ""}" title="{t} {TIER_NAME[t]}">{t}</i>' for i, t in enumerate(TIERS)) + "</span>"


def build(root: Path, cache: Path, use_gh: bool = True) -> Path:
    design = root / "design"
    meta, intro = front_matter((design / "GDD.md").read_text(encoding="utf-8"))
    title = meta.get("title") or "Game Design Document"

    sections: list[dict] = []
    for f in sorted((design / "sections").glob("*.md")):
        if f.name.startswith("_"):
            continue
        m, body = front_matter(f.read_text(encoding="utf-8"))
        slug = re.sub(r"^\d+-", "", f.stem)
        refs = jsonl(design / "refs" / f"{slug}.jsonl", "id")
        sections.append({
            "slug": slug, "file": f.name, "title": m.get("title") or slug.replace("-", " ").title(),
            "status": m.get("status") if m.get("status") in STATUS else "Idea",
            "tier": m.get("tier", ""), "feel": m.get("feel_critical", "").lower() in ("true", "yes", "1"),
            "owners": [o.strip() for o in m.get("owners", "").split(",") if o.strip()],
            "body": body, "refs": refs})

    styles = []
    for f in sorted((design / "style").glob("*.md")):
        m, body = front_matter(f.read_text(encoding="utf-8"))
        rulings = re.findall(r"^- .*\(.*\d{4}-\d{2}-\d{2}.*\)\s*$", body, re.M)
        styles.append({"slug": f.stem, "title": m.get("title") or f.stem.title(), "body": body,
                       "rulings": rulings, "refs": jsonl(design / "refs" / f"style-{f.stem}.jsonl", "id")})

    devlog: list[dict] = []
    for f in sorted((design / "devlog").glob("*.jsonl")):
        devlog += jsonl(f, "id")
    devlog.sort(key=lambda r: r.get("at", ""))

    all_issues = issues(root) if use_gh else []
    by_section: dict[str, list[dict]] = defaultdict(list)
    for it in all_issues:
        for slug in re.findall(r"GDD(?: section)?:\s*`?([a-z0-9-]+)", it.get("body") or "", re.I):
            by_section[slug.lower()].append(it)

    # ---- score
    xp: dict[str, int] = defaultdict(int)
    deeds: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def award(person: str, what: str) -> None:
        if person:
            xp[person] += XP[what]
            deeds[person][what] += 1

    all_refs = [r for s in sections for r in s["refs"]] + [r for s in styles for r in s["refs"]]
    for s in sections:
        for o in s["owners"]:
            award(o, "owner")
    for r in all_refs:
        award(r.get("by", ""), "candidate")
        if r["state"] == "accepted":
            award(r.get("by", ""), "accepted")
        if r["state"] == "rejected":
            award(r.get("by", ""), "rejected")
    for d in devlog:
        award(d.get("by", ""), "snapshot")
    for it in all_issues:
        if it["state"] == "CLOSED":
            for who in it.get("assignees") or []:
                award(who.get("login", ""), "issue")

    n = max(1, len(sections))
    progress = sum(STATUS_WEIGHT[s["status"]] for s in sections) / n if sections else 0.0
    count = {st: sum(1 for s in sections if s["status"] == st) for st in STATUS}
    accepted = [r for r in all_refs if r["state"] == "accepted"]
    rejected = [r for r in all_refs if r["state"] == "rejected"]
    rulings_total = sum(len(s["rulings"]) for s in styles)
    closed = [i for i in all_issues if i["state"] == "CLOSED"]
    milestones = [
        ("First spark", "A section exists", len(sections) >= 1),
        ("Out of the fog", "No section is still an Idea", bool(sections) and count["Idea"] == 0),
        ("Green light", "First section Approved", count["Approved"] + count["Implemented"] >= 1),
        ("Eyes on the prize", "First accepted reference", len(accepted) >= 1),
        ("Mood board", "10 accepted references", len(accepted) >= 10),
        ("Kill your darlings", "10 rejected takes, each with a reason", len(rejected) >= 10),
        ("House style", "5 style patterns recorded", rulings_total >= 5),
        ("First playable", "First section Implemented", count["Implemented"] >= 1),
        ("Not just grey", "A section reached T2", any(s["tier"] in ("T2", "T3") for s in sections)),
        ("Paper trail", "10 devlog snapshots", len(devlog) >= 10),
        ("Shipping habit", "25 issues closed", len(closed) >= 25),
        ("Feature complete", "Every section Implemented", bool(sections) and count["Implemented"] == len(sections)),
    ]

    # ---- pages
    pages: list[tuple[str, str, str]] = []  # id, nav label, html

    cards = ""
    for s in sections:
        acc = [r for r in s["refs"] if r["state"] == "accepted"]
        thumb = next((media_tag(r, cache) for r in acc
                      if Path(r.get("file", "")).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif")), "")
        cards += (f'<a class="card" href="#s-{s["slug"]}"><div class="thumb">{thumb}</div>'
                  f'<h3>{E(s["title"])}{" &#9889;" if s["feel"] else ""}</h3>'
                  f'<span class="chip st-{s["status"].replace(" ", "")}">{s["status"]}</span> {pips(s["tier"])}'
                  f'<div class="meta">{len(acc)} accepted · {len(s["refs"])} takes · '
                  f'{len(by_section.get(s["slug"], []))} issues</div></a>')
    ms = "".join(f'<div class="ms {"got" if ok else ""}"><b>{"&#9733;" if ok else "&#9734;"} {E(name)}</b>'
                 f'<span>{E(desc)}</span></div>' for name, desc, ok in milestones)
    stats = (f'<div class="stats"><div><b>{len(sections)}</b>sections</div><div><b>{len(accepted)}</b>accepted refs</div>'
             f'<div><b>{len(rejected)}</b>rejected takes</div><div><b>{rulings_total}</b>style patterns</div>'
             f'<div><b>{len(devlog)}</b>snapshots</div><div><b>{len(closed)}</b>issues closed</div></div>')
    funnel = " ".join(f'<span class="chip st-{st.replace(" ", "")}">{count[st]} {st}</span>' for st in STATUS)
    overview = (f'<h1>{E(title)}</h1>{bar(progress, f"game progress {round(progress * 100)}%")}<p>{funnel}</p>{stats}'
                f'<div class="prose">{md(intro)}</div><h2>Sections</h2><div class="cards">{cards or "<p>No sections yet. Run /kickoff.</p>"}</div>'
                f'<h2>Milestones</h2><div class="mss">{ms}</div>')
    pages.append(("overview", "Overview", overview))

    def galleries(refs: list[dict]) -> str:
        groups = {st: [r for r in refs if r["state"] == st] for st in ("accepted", "selected", "candidate", "rejected")}
        out = ""
        for st, label in (("accepted", "Accepted references"), ("selected", "Selected, in revision"),
                          ("candidate", "Candidates")):
            if groups[st]:
                out += f'<h3>{label}</h3><div class="gallery">{"".join(ref_card(r, cache) for r in groups[st])}</div>'
        if groups["rejected"]:
            out += (f'<details class="grave"><summary>Graveyard: {len(groups["rejected"])} rejected take(s)</summary>'
                    f'<div class="gallery">{"".join(ref_card(r, cache) for r in groups["rejected"])}</div></details>')
        return out

    for s in sections:
        refs_html = galleries(s["refs"])
        its = by_section.get(s["slug"], [])
        issue_html = ""
        if its:
            done = sum(1 for i in its if i["state"] == "CLOSED")
            rows = "".join(
                f'<li class="{"done" if i["state"] == "CLOSED" else ""}"><a href="{E(i["url"])}" target="_blank">#{i["number"]}</a> '
                f'{E(i["title"])} ' + " ".join(f'<span class="chip">{E(l["name"])}</span>' for l in i.get("labels", [])) + "</li>"
                for i in sorted(its, key=lambda i: i["number"]))
            issue_html = f'<h2>Issues</h2>{bar(done / len(its), f"{done}/{len(its)} closed")}<ul class="issues">{rows}</ul>'
        numbers = {str(i["number"]) for i in its}
        log = [d for d in devlog if d.get("section") == s["slug"] or str(d.get("issue")) in numbers]
        log_html = f'<h2>Devlog</h2>{timeline(log, cache)}' if log else ""
        head = (f'<h1>{E(s["title"])}</h1><p><span class="chip st-{s["status"].replace(" ", "")}">{s["status"]}</span> '
                f'{pips(s["tier"])} {"<span class=chip>&#9889; feel-critical</span>" if s["feel"] else ""} '
                f'<span class="meta">{E(", ".join(s["owners"]))} · design/sections/{E(s["file"])}</span></p>')
        pages.append((f's-{s["slug"]}', "", head + f'<div class="prose">{md(s["body"])}</div>'
                      + (f"<h2>References</h2>{refs_html}" if refs_html else
                         '<h2>References</h2><p class="meta">None yet. Run /reference.</p>') + issue_html + log_html))

    style_html = "<h1>Style guides</h1>"
    for s in styles:
        style_html += (f'<details class="style" open><summary>{E(s["title"])} <span class="meta">{len(s["rulings"])} patterns</span></summary>'
                       f'<div class="prose">{md(s["body"])}</div>{galleries(s["refs"])}</details>')
    pages.append(("style", "Style", style_html))
    pages.append(("devlog", "Devlog", f"<h1>Devlog</h1>{timeline(devlog, cache) if devlog else '<p class=meta>No snapshots yet.</p>'}"))

    board = ""
    for person, points in sorted(xp.items(), key=lambda kv: -kv[1]):
        level = int(math.sqrt(points / 40)) + 1
        nxt = 40 * level * level
        prev = 40 * (level - 1) * (level - 1)
        d = deeds[person]
        what = " · ".join(f"{d[k]} {label}" for k, label in (
            ("accepted", "accepted refs"), ("candidate", "takes"), ("rejected", "kills"), ("snapshot", "snapshots"),
            ("issue", "issues"), ("owner", "sections")) if d[k])
        board += (f'<div class="person"><div class="lvl">{level}</div><div><b>{E(person)}</b> <span class="meta">{points} xp</span>'
                  f'{bar((points - prev) / max(1, nxt - prev), f"{nxt - points} xp to level {level + 1}")}<div class="meta">{what}</div></div></div>')
    pages.append(("credits", "Credits", f"<h1>Credits</h1>{board or '<p class=meta>Nobody has done anything yet.</p>'}"
                  f'<p class="meta">xp: accepted reference {XP["accepted"]}, closed issue {XP["issue"]}, section owner {XP["owner"]}, '
                  f'snapshot {XP["snapshot"]}, take {XP["candidate"]}, rejected take +{XP["rejected"]}.</p>'))

    nav = "".join(f'<a href="#{pid}">{label}</a>' for pid, label, _ in pages if label)
    side = "".join(f'<a href="#s-{s["slug"]}"><i class="dot st-{s["status"].replace(" ", "")}"></i>{E(s["title"])}</a>' for s in sections)
    body = "".join(f'<section id="{pid}">{content}</section>' for pid, _, content in pages)
    out = design / ".site" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(TEMPLATE.replace("{{title}}", E(title)).replace("{{nav}}", nav).replace("{{side}}", side)
                   .replace("{{body}}", body.replace('src="media/', 'src="../media/')), encoding="utf-8")
    return out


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


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title><style>
:root{--bg:#14161b;--panel:#1c1f27;--line:#2c313c;--text:#e6e8ee;--dim:#8d94a5;--acc:#f2a33a;--ok:#57c98a;--bad:#e2666b;--blue:#5aa9f0;--vio:#a58bf5}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,Segoe UI,sans-serif}
a{color:var(--blue);text-decoration:none}header{position:sticky;top:0;z-index:5;display:flex;gap:18px;align-items:center;padding:10px 20px;background:#101217;border-bottom:1px solid var(--line)}
header b{color:var(--acc);margin-right:10px}header a{color:var(--dim)}header a.on{color:var(--text)}
.wrap{display:grid;grid-template-columns:220px 1fr;max-width:1400px;margin:0 auto}
aside{padding:18px 10px;position:sticky;top:44px;align-self:start;max-height:calc(100vh - 44px);overflow:auto}
aside a{display:block;padding:5px 10px;color:var(--dim);border-radius:6px}aside a.on,aside a:hover{background:var(--panel);color:var(--text)}
main{padding:10px 28px 80px;min-width:0}section{display:none}section.on{display:block}
h1{font-size:30px;margin:18px 0 10px}h2{margin:34px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}h3{margin:20px 0 8px}
.prose{max-width:820px}.prose img{max-width:100%;border-radius:8px}.prose table{border-collapse:collapse}.prose td,.prose th{border:1px solid var(--line);padding:5px 10px}
.prose code{background:var(--panel);padding:1px 5px;border-radius:4px}.meta{color:var(--dim);font-size:13px}
.chip{display:inline-block;padding:1px 9px;border-radius:99px;font-size:12px;background:var(--line);color:var(--text);white-space:nowrap}
.st-Idea{background:#3a3f4b}.st-InDesign{background:#7a5a17}.st-Approved{background:#285f8f}.st-Implemented{background:#2c7a51}
.s-accepted{background:#2c7a51}.s-selected{background:#285f8f}.s-candidate{background:#3a3f4b}.s-rejected{background:#7c3237}
.g-before{background:#3a3f4b}.g-during{background:#7a5a17}.g-after{background:#2c7a51}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px}
.pips i{display:inline-block;font-style:normal;font-size:11px;padding:0 6px;margin-right:2px;border-radius:4px;background:var(--line);color:var(--dim)}.pips i.on{background:var(--vio);color:#14161b;font-weight:700}
.bar{position:relative;height:22px;background:var(--panel);border:1px solid var(--line);border-radius:99px;overflow:hidden;max-width:820px;margin:8px 0}
.bar i{position:absolute;inset:0 auto 0 0;background:linear-gradient(90deg,var(--acc),var(--ok))}.bar span{position:relative;display:block;text-align:center;font-size:12px;line-height:20px;text-shadow:0 1px 2px #000}
.stats{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}.stats div{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px 16px;color:var(--dim);font-size:13px}.stats b{display:block;font-size:22px;color:var(--text)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px;color:var(--text)}.card:hover{border-color:var(--acc)}.card h3{margin:8px 0 6px}
.thumb{height:120px;border-radius:8px;background:#0f1115;overflow:hidden;display:flex;align-items:center;justify-content:center}.thumb img{width:100%;height:100%;object-fit:cover;pointer-events:none}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}.strip{grid-template-columns:repeat(auto-fill,minmax(220px,1fr))}
.ref{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}.ref img,.ref video{width:100%;display:block;cursor:zoom-in;background:#0f1115}.ref audio{width:100%;padding:8px}
.ref figcaption{padding:8px 10px;font-size:13px}.reason{color:var(--bad);margin-top:4px}.missing{padding:26px 10px;text-align:center;color:var(--dim);font-size:12px}
.linkref{display:block;padding:18px 12px}.grave{margin-top:18px}.grave summary,.style summary{cursor:pointer;color:var(--dim);font-weight:600;padding:8px 0}.style summary{color:var(--text);font-size:20px}
.mss{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}.ms{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px;opacity:.45}
.ms.got{opacity:1;border-color:var(--acc)}.ms.got b{color:var(--acc)}.ms span{display:block;color:var(--dim);font-size:13px}
.issues{list-style:none;padding:0}.issues li{padding:3px 0}.issues li.done{color:var(--dim);text-decoration:line-through}
.person{display:flex;gap:14px;align-items:center;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin:10px 0;max-width:820px}.person>div:last-child{flex:1}
.lvl{width:46px;height:46px;border-radius:50%;background:var(--acc);color:#14161b;font-weight:800;font-size:20px;display:flex;align-items:center;justify-content:center}
#zoom{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#zoom img{max-width:96vw;max-height:96vh}
@media(max-width:800px){.wrap{grid-template-columns:1fr}aside{display:none}}
</style></head><body><header><b>{{title}}</b>{{nav}}</header><div class="wrap"><aside>{{side}}</aside><main>{{body}}</main></div>
<div id="zoom" onclick="this.style.display='none'"><img></div><script>
function show(){var id=(location.hash||'#overview').slice(1);var found=false;document.querySelectorAll('section').forEach(function(s){var on=s.id===id;s.classList.toggle('on',on);found=found||on});
if(!found)document.getElementById('overview').classList.add('on');document.querySelectorAll('header a,aside a').forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+id)});scrollTo(0,0)}
function zoom(i){var z=document.getElementById('zoom');z.firstChild.src=i.src;z.style.display='flex'}addEventListener('hashchange',show);show();
document.querySelectorAll('audio,video').forEach(function(m){m.volume=0.1});
</script></body></html>"""
