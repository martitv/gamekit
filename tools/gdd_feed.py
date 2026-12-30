"""The Feed of the GDD page: everything that happened, newest first, by day.

Nobody writes entries. They come from what already carries a date: merged pull requests (GitHub, else git), takes and verdicts
(design/refs), snapshots (design/devlog), dated lines in the style guides and sections, and new issues.
"""
from __future__ import annotations

import html
import re
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from gdd_site import md, media_tag, ref_card
from gk import judge_of

E = html.escape
SHOWN = 6  # cards of one entry in sight; the rest unfolds
KINDS = {"landed": "Landed", "takes": "New takes", "verdict": "Verdicts", "note": "Decisions", "snap": "Snapshots", "task": "Tasks"}
NOTE = re.compile(r"^\s*- .*\(([^()]*?)(\d{4}-\d{2}-\d{2})([^()]*)\)")


def when(text: str) -> datetime | None:
    """A time as written in a ledger or by GitHub, in local time."""
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return None


def fold(cards: list[str]) -> str:
    more = ""
    if len(cards) > SHOWN + 1:
        cards, rest = cards[:SHOWN], cards[SHOWN:]
        more = f'<details><summary>{len(rest)} more</summary><div class="gallery strip">{"".join(rest)}</div></details>'
    return f'<div class="gallery strip">{"".join(cards)}</div>{more}'


def said(body: str) -> str:
    """What a pull request says, without its bookkeeping."""
    keep = [line for line in body.replace("\r", "").splitlines()
            if not re.match(r"\s*(closes|fixes|resolves|refs?) +#|.*Generated with \[Claude Code\]|\s*https://claude\.ai/code/|\s*Co-Authored-By:", line, re.I)]
    return md(html.escape("\n".join(keep).strip(), quote=False))


def from_git(root: Path) -> list[dict]:
    """Merged pull requests by their squash commits, for a page built without GitHub."""
    for ref in ("origin/main", "main", "HEAD"):
        r = subprocess.run(["git", "log", ref, "--first-parent", "--format=%cI%x1f%an%x1f%s"], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            break
    found = []
    for line in r.stdout.splitlines():
        at, who, title = line.split("\x1f", 2)
        if m := re.search(r"^(.*) \(#(\d+)\)$", title):
            found.append({"number": int(m[2]), "title": m[1], "mergedAt": at, "author": {"login": who}, "body": "", "url": ""})
    return found


def entries(root: Path, cache: Path, pulls: list[dict], issues: list[dict], pages: list[dict], docs: list[dict], devlog: list[dict]) -> list[dict]:
    """`pages`: what holds takes (title, href, refs). `docs`: what holds dated lines (title, href, body)."""
    out: list[dict] = []

    def add(kind: str, at: datetime, title: str, body: str, by: str = "", href: str = "") -> None:
        out.append({"kind": kind, "at": at, "title": title, "body": body, "by": by, "href": href})

    for p in pulls or from_git(root):
        if at := when(p.get("mergedAt") or ""):
            add("landed", at, E(p["title"]), said(p.get("body") or ""), (p.get("author") or {}).get("login", ""), p.get("url", ""))

    for page in pages:
        made: dict[str, list] = defaultdict(list)
        judged: dict[str, list] = defaultdict(list)
        for r in page["refs"]:
            at, ruled = when(r.get("at", "")), when(r.get("decided_at", ""))
            if ruled:
                judged[f"{ruled:%Y-%m-%d}"].append((ruled, r))
            if at and not (ruled and ruled.date() == at.date()):  # judged the same day: the verdict shows it
                made[f"{at:%Y-%m-%d}"].append((at, r))
        for kind, days in (("takes", made), ("verdict", judged)):
            for rows in days.values():
                rows.sort(key=lambda x: x[0], reverse=True)
                cards = [re.sub(r'(<figure class="ref") id="[^"]*"', r"\1", ref_card(r, cache)) for _, r in rows]  # its id is on its own page
                waits = sum(r["state"] == "candidate" for _, r in rows)
                chip = f' <span class="chip todo">{waits} no verdict</span>' if waits else ""
                count = "" if len(rows) == 1 else f' <span class="meta">{len(rows)}</span>'
                who = ", ".join(sorted({("AI" if kind == "verdict" and judge_of(r) == "ai" else r.get("decided_by" if kind == "verdict" else "by") or "") for _, r in rows} - {""}))
                add(kind, rows[0][0], E(page["title"]) + count + chip, fold(cards), who, page["href"])

    for d in docs:
        notes: dict[str, list] = defaultdict(list)
        for line in d["body"].splitlines():
            if m := NOTE.match(line):
                notes[m[2]].append((line, m[1].strip(" ,")))
        for day, lines in notes.items():
            if at := when(day):  # a day only: it comes last on that day
                add("note", at, E(d["title"]), md("\n".join(re.sub(r"^\s+", "", line) for line, _ in lines)),
                    ", ".join(sorted({w for _, w in lines if re.fullmatch(r"[\w-]+", w)})), d["href"])

    titles = {str(i["number"]): i["title"] for i in issues}
    shots: dict[tuple[str, str], list] = defaultdict(list)
    for r in devlog:
        if at := when(r.get("at", "")):
            shots[(f"{at:%Y-%m-%d}", str(r.get("issue", "?")))].append((at, r))
    for (_, issue), rows in shots.items():
        rows.sort(key=lambda x: x[0])
        cards = [f'<figure class="ref">{media_tag(r, cache)}<figcaption><span class="chip g-{E(r["stage"])}">{E(r["stage"])}</span> '
                 f'{E(r.get("note", ""))}</figcaption></figure>' for _, r in rows]
        add("snap", rows[-1][0], E(f"#{issue} {titles.get(issue, '')}".strip()), fold(cards), rows[-1][1].get("by", ""), "#devlog")

    asked: dict[str, list] = defaultdict(list)
    for i in issues:
        if at := when(i.get("createdAt") or ""):
            asked[f"{at:%Y-%m-%d}"].append((at, i))
    for rows in asked.values():
        rows.sort(key=lambda x: x[0], reverse=True)
        lines = "".join(f'<li class="{"done" if i["state"] == "CLOSED" else ""}"><a href="{E(i["url"])}" target="_blank">#{i["number"]}</a> '
                        f'{E(i["title"])}</li>' for _, i in rows)
        todo = sum(i["state"] != "CLOSED" for _, i in rows)
        add("task", rows[0][0], f'{len(rows)} new <span class="meta">{todo} still open</span>',
            f'<details><summary>show</summary><ul class="issues">{lines}</ul></details>')
    return sorted(out, key=lambda e: e["at"], reverse=True)


def page(rows: list[dict]) -> str:
    chips = '<button class="on" data-k="">All</button>' + "".join(
        f'<button data-k="{k}">{label}</button>' for k, label in KINDS.items() if any(r["kind"] == k for r in rows))
    out, day = "", ""
    for r in rows:
        this = f'{r["at"]:%Y-%m-%d}'
        if this != day:
            out += ("</div>" if day else "") + (f'<div class="day"><h2 data-day="{this}">{r["at"]:%A} {r["at"].day} {r["at"]:%B %Y}</h2>')
            day = this
        label = KINDS[r["kind"]]
        href = r["href"]
        title = f'<a href="{E(href)}"{"" if href.startswith("#") else " target=_blank"}>{r["title"]}</a>' if href else r["title"]
        clock = "" if r["kind"] == "note" else f'{r["at"]:%H:%M}'
        body = re.sub(r'preload="metadata"', 'preload="none" data-lazy', r["body"])
        out += (f'<article class="post k-{r["kind"]}" data-k="{r["kind"]}" data-at="{int(r["at"].timestamp())}"><div class="post-h">'
                f'<span class="chip">{label}</span> <b>{title}</b><span class="meta">{E(" · ".join(x for x in (r["by"], clock) if x))}</span>'
                f'</div>{f"<div class=post-b>{body}</div>" if body else ""}</article>')
    return (f'<h1>Feed</h1><div class="filter">{chips}</div>{out}{"</div>" if day else "<p class=meta>Nothing yet.</p>"}')


CSS = """
.filter{position:sticky;top:58px;z-index:3;display:flex;flex-wrap:wrap;gap:4px;padding:10px 0;background:var(--bg)}
.filter button.on{background:var(--rust);color:#fff3e0}
.day h2{margin:34px 0 14px}.post{padding:12px 18px;margin:0 0 12px}
.post .ref{background:var(--deep)}.post-h{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}.post-h>.meta{margin-left:auto}.post-h b{font-size:19px}.post-h b a{color:var(--text);text-decoration:none}.post-h b a:hover{text-decoration:underline}
.post-b{margin-top:8px;overflow-wrap:anywhere}.post-b>p,.post-b>ul{max-width:46em;margin:6px 0}.post summary{cursor:pointer;color:var(--dim);padding:6px 0}
.post .issues{list-style:none;padding:0}.issues .done{color:var(--dim)}
.k-landed .post-h>.chip{background:#4c6331}.k-verdict .post-h>.chip{background:#6d5220}
.post.new .post-h::before{content:"new";background:var(--rust);color:#fff;border-radius:3px;font-size:14px;font-weight:700;padding:0 7px}
"""

JS = """
(function(){var f=document.getElementById('feed');if(!f)return;var posts=[].slice.call(f.querySelectorAll('.post'));
var since=sessionStorage.getItem('feedSince');if(since===null){since=localStorage.getItem('feedSeen')||'';sessionStorage.setItem('feedSince',since)}
localStorage.setItem('feedSeen',Math.floor(Date.now()/1000));
var fresh=since?posts.filter(function(p){return +p.dataset.at>+since}):[];fresh.forEach(function(p){p.classList.add('new')});
var nav=document.querySelector('header a[data-tab="feed"]');if(nav&&fresh.length)nav.insertAdjacentHTML('beforeend',' <em>'+fresh.length+'</em>');
function key(d){return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)}
var t=new Date(),y=new Date();y.setDate(y.getDate()-1);f.querySelectorAll('h2[data-day]').forEach(function(h){
if(h.dataset.day===key(t))h.textContent='Today';else if(h.dataset.day===key(y))h.textContent='Yesterday'});
function pick(k){sessionStorage.setItem('feedKind',k);f.querySelectorAll('.filter button').forEach(function(b){b.classList.toggle('on',b.dataset.k===k)});
posts.forEach(function(p){p.hidden=!!k&&p.dataset.k!==k});f.querySelectorAll('.day').forEach(function(d){d.hidden=!d.querySelector('.post:not([hidden])')})}
f.querySelector('.filter').addEventListener('click',function(e){var b=e.target.closest('button');if(b)pick(b.dataset.k)});pick(sessionStorage.getItem('feedKind')||'');
var see=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.preload='metadata';see.unobserve(e.target)}})},{rootMargin:'400px'});
f.querySelectorAll('[data-lazy]').forEach(function(v){see.observe(v)})})();
"""
