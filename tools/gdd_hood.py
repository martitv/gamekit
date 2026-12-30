"""gk hood: what was made faster, smaller, simpler or sturdier, and how the game stands now. The tab "Under the hood" of the GDD page.

    gk hood add "<one plain sentence>" --kind speed|memory|size|code|tests [--was "17.6 s" --now "6.0 s" --what "until one can play"]
                               one line for the feed: what a player or the director notices of it. Belongs to the ticket of this branch,
                               or --issue <n> / --pr <n>. --was and --now only as measured, never guessed; without numbers is fine
    gk hood measure [--no-game]   how it stands now, in about a minute, with the game in a window: at each /architecture and each release
    gk hood list               what is in the ledger

design/hood.jsonl holds both: rows with `text` are the feed, rows with `values` are measurements. design/page/hood.json says what this game
measures and shows. A scene that measures prints lines `[hood] <key> <number>`, a key once for each round, and `[hood] with <graphics card, size>`.
`measure` also takes the time of the last whole `gk test` and the size of the last `gk release` made in this folder.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

E = html.escape
KINDS = {"speed": "Speed", "memory": "Memory", "size": "Size", "code": "Code", "tests": "Tests"}
LEDGER = "design/hood.jsonl"
KEPT = "hood_{}.json"  # in .gk: the last whole green `gk test` and the last release that passed, until `measure` takes them
LONGEST = 5  # files named
SAID = re.compile(r"^\[hood\] (\w+) (.+?)\s*$", re.M)
# A pull request that says in its title that it is about this gets asked for a line (`missing`).
ABOUT = re.compile(r"^Architecture\b|\b(faster|quicker|smaller|slimmer|memory|download|performance|frame rate|fps|stutter\w*|refactor\w*|cached?|in parallel|"
                   r"parallel parts|cost less|costs less|half the|(?:third|quarter) of the time|instead of [\d.]+ ?(?:m?s|[MG]B)|(?:read|loaded) ahead|one (?:base|shared))\b", re.I)
NONE = re.compile(r"^\s*Hood: none, \S.*$", re.M)


# ----------------------------------------------------------------- the ledger

def rows(root: Path) -> list[dict]:
    path = root / LEDGER
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def append(root: Path, row: dict) -> dict:
    row = {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), **row}
    with open(root / LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def config(root: Path) -> dict:
    path = root / "design" / "page" / "hood.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def missing(title: str, body: str, files: Iterable[str]) -> str:
    """Why `gk land` does not take a pull request yet: it is about speed, memory, size or structure and says nothing for the tab."""
    if LEDGER in files or not ABOUT.search(title) or NONE.search(body.replace("\r", "")):
        return ""
    return ('by its title this is about speed, memory, size or structure. Add its line for "Under the hood": gk hood add "<what one notices>" --kind ..., '
            "commit it with the work. Not about that: a line `Hood: none, <why>` in the text of the pull request")


# ----------------------------------------------------------------- measuring

def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout


def of_files(root: Path, commit: str, cfg: dict) -> dict:
    """Size of the assets, lines of code and the longest files of any commit, also an old one."""
    sizes = [int(line.split()[3]) for line in git(root, "ls-tree", "-r", "-l", commit, "--", cfg["assets"]).splitlines()]
    out = subprocess.run(["git", "grep", "-c", "", commit, "--", f"{cfg['code']}/*.gd"], cwd=root, capture_output=True, text=True, encoding="utf-8").stdout
    lines = sorted(((int(n), name) for _, name, n in (line.rsplit(":", 2) for line in out.splitlines())), reverse=True)
    return {"values": {"assets_mb": round(sum(sizes) / 1e6, 1), "assets_files": len(sizes), "code_lines": sum(n for n, _ in lines), "code_files": len(lines)},
            "longest": [[name.rsplit("/", 1)[-1], n] for n, name in lines[:LONGEST]]}


def said(log: str) -> tuple[str, dict[str, list[float]]]:
    """(what it ran on, key -> its number in each round) of a scene that measures."""
    ran_on, found = "", {}
    for key, value in SAID.findall(log):
        if key == "with":
            ran_on = value
        else:
            found.setdefault(key, []).append(float(value))
    return ran_on, found


def keep(work: Path, by: str, values: dict[str, float]) -> None:
    """What `gk test` or `gk release` found out by the way. Not written in the ledger there: that would change files of git in the middle of their work."""
    work.mkdir(parents=True, exist_ok=True)
    (work / KEPT.format(by)).write_text(json.dumps({"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "from": f"gk {by}", "values": values}), encoding="utf-8")


def measure(root: Path, work: Path, play: Callable[[list[str]], str] | None) -> int:
    """`play` runs a scene with its arguments in a window and gives its log. None: only what needs no game."""
    cfg = config(root)
    if not cfg:
        print("FAIL design/page/hood.json is missing: it says what to measure")
        return 1
    commit = git(root, "rev-parse", "--short=8", "HEAD").strip()
    new = [{"commit": commit, "from": "the files", **of_files(root, "HEAD", cfg)}]
    for by in ("test", "release"):
        file = work / KEPT.format(by)
        if not file.exists():
            print(f"note: no whole green `gk {by}` in this folder yet, so what it measures is not in this one")
        elif (kept := json.loads(file.read_text(encoding="utf-8"))) not in rows(root):
            new.append(kept)
    for scene in cfg.get("runs", []) if play else []:
        ran_on, rounds = said(play(scene))
        if not rounds:
            print(f"FAIL {' '.join(scene)} measured nothing. Nothing is written")
            return 1
        for key, each in rounds.items():
            if max(each) > 1.25 * min(each) and "slow" not in key:
                print(f"note: the rounds differ a lot in {key}: {each}. Is something else busy?")
        new.append({"commit": commit, "from": "the game", "with": ran_on, "values": {key: round(sum(each) / len(each), 2) for key, each in rounds.items()}})
    for row in new:
        append(root, row)
        print(f"{row['from']}: " + ", ".join(f"{k} {v:g}" for k, v in row["values"].items()))
    return 0


# ----------------------------------------------------------------- the page

def when(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone()


def number(n: float) -> str:
    return f"{n:,.0f}".replace(",", "\u202f") if abs(n) >= 100 else f"{n:.1f}"


def day(at: dt.datetime) -> str:
    return f"{at.day} {at:%b}"


def points(found: list[dict], key: str) -> list[tuple[dt.datetime, float]]:
    """Oldest first. Numbers of another graphics card or another size of the picture are not on the same line as the newest."""
    mine = sorted((r for r in found if key in r.get("values", {})), key=lambda r: when(r["at"]))
    return [(when(r["at"]), r["values"][key]) for r in mine if r.get("with", "") == mine[-1].get("with", "")]


def line(spots: list[tuple[dt.datetime, float]], unit: str) -> str:
    """From nothing at the bottom, so that twice as high is twice as much. Days lie as far apart as they were."""
    wide, high, top, side = 300, 64, 8, 7
    begin, long = spots[0][0], (spots[-1][0] - spots[0][0]).total_seconds() or 1
    most = max(n for _, n in spots) or 1
    at = [(side + (t - begin).total_seconds() / long * (wide - 2 * side), top + (1 - n / most) * (high - top - 2)) for t, n in spots]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in at)
    zones = ""
    for i, ((x, y), (t, n)) in enumerate(zip(at, spots)):
        left = 0 if i == 0 else (at[i - 1][0] + x) / 2
        right = wide if i == len(at) - 1 else (x + at[i + 1][0]) / 2
        zones += (f'<g data-say="{E(day(t))}: {number(n)} {E(unit)}"><rect x="{left:.1f}" y="0" width="{right - left:.1f}" height="{high}"/>'
                  f'<circle class="{"last" if i == len(at) - 1 else ""}" cx="{x:.1f}" cy="{y:.1f}" r="4"/></g>')
    told = ", ".join(f"{day(t)} {number(n)}" for t, n in spots)
    return (f'<svg viewBox="0 0 {wide} {high}" role="img" aria-label="{E(told)}"><path class="base" d="M0 {high - 1}H{wide}"/>'
            f'<polygon points="{at[0][0]:.1f},{high - 1} {path} {at[-1][0]:.1f},{high - 1}"/><polyline points="{path}"/>{zones}</svg>')


def tile(spec: dict, found: list[dict]) -> str:
    spots, unit = points(found, spec["key"]), spec.get("unit", "")
    if not spots:
        return ""
    at, last = spots[-1]
    if len(spots) > 1:
        past = f"Measured {day(at)}. Before that {number(spots[-2][1])} {unit}".rstrip() + f", {day(spots[-2][0])}"
    else:
        past = f"First measured {day(at)}: the line begins here"
    return (f'<div class="gauge"><h3>{E(spec["label"])}</h3><div class="num">{number(last)}<small> {E(unit)}</small></div>'
            f'{line(spots, unit) if len(spots) > 1 else "<div class=no-line></div>"}<div class="meta past">{E(past)}</div><p>{E(spec.get("says", ""))}</p></div>')


def pair(row: dict) -> str:
    """Before and after, as they were written. Two bars where both are one number in the same unit."""
    if not row.get("was") or not row.get("now"):
        return ""
    plain = [re.fullmatch(r"(?:about )?(\d+(?:\.\d+)?) ?(\D*)", row[k]) for k in ("was", "now")]
    bars, less = ["", ""], ""
    if all(plain) and plain[0][2] == plain[1][2]:
        most = max(float(m[1]) for m in plain) or 1
        less = " less" if float(plain[1][1]) < float(plain[0][1]) else ""
        bars = [f'<i style="width:{max(1.0, float(m[1]) / most * 100):.1f}%"></i>' for m in plain]
    what = f'<div class="meta">{E(row["what"])}</div>' if row.get("what") else ""
    return (f'<div class="pair">{what}<div><span class="meta">before</span><b>{E(row["was"])}</b><span class="track">{bars[0]}</span></div>'
            f'<div class="now{less}"><span class="meta">after</span><b>{E(row["now"])}</b><span class="track">{bars[1]}</span></div></div>')


def link(row: dict, pulls: list[dict]) -> str:
    """To its pull request. A row written before there was one knows only its ticket."""
    if not row.get("pr") and row.get("issue"):
        names = re.compile(rf"\b(?:closes|fixes|resolves|refs?)\b[^\n]*#{row['issue']}\b", re.I)
        # the first that landed after the line was written
        row = {**row, "pr": min((p["number"] for p in pulls if names.search(p.get("body") or "") and when(p["mergedAt"]) >= when(row["at"])), default=None)}
    pull = next((p for p in pulls if p["number"] == row.get("pr")), None)
    if pull and pull.get("url"):
        return f'<a href="{E(pull["url"])}" target="_blank">#{pull["number"]}</a>'
    return f'#{row.get("pr") or row["issue"]}' if row.get("pr") or row.get("issue") else ""


def page(found: list[dict], cfg: dict, pulls: list[dict]) -> str:
    measured = [r for r in found if "values" in r]
    tiles = "".join(tile(spec, measured) for spec in cfg.get("tiles", []))
    out = ('<h1>Under the hood</h1><p class="lead">What was made faster, smaller, simpler or sturdier. Little of it shows in a picture; '
           'one notices it when the game starts sooner, runs smoother or breaks less.</p>')
    if tiles:
        ran_on = next((r["with"] for r in reversed(measured) if r.get("with")), "")
        out += f'<h2>How it stands</h2><div class="gauges">{tiles}</div>'
        if ran_on:
            out += f'<p class="meta">Pictures and memory measured on: {E(ran_on)}. A weaker card needs longer.</p>'
    files = max((r for r in measured if r.get("longest")), key=lambda r: when(r["at"]), default=None)
    if files:
        most = files["longest"][0][1]
        out += ('<h3>The longest files</h3><p class="meta">Long files are where the next clean-up pays off.</p><div class="longest">' + "".join(
            f'<div><span>{E(name)}</span><span class="track"><i style="width:{n / most * 100:.1f}%"></i></span><b>{number(n)}</b></div>' for name, n in files["longest"])
            + "</div>")
    if tiles:
        lines = "".join(f'<tr><td>{E(spec["label"])}</td><td>{E(day(t))}</td><td>{number(n)} {E(spec.get("unit", ""))}</td></tr>'
                        for spec in cfg["tiles"] for t, n in points(measured, spec["key"]))
        out += f'<details class="fold"><summary>All numbers</summary><div class="prose"><table><tr><th>What</th><th>Day</th><th>Measured</th></tr>{lines}</table></div></details>'
    posts = sorted((r for r in found if r.get("text")), key=lambda r: when(r["at"]), reverse=True)
    chips = '<button class="on" data-k="">All</button>' + "".join(f'<button data-k="{k}">{name}</button>' for k, name in KINDS.items() if any(r["kind"] == k for r in posts))
    out += f'<h2>What was done</h2><div class="filter">{chips}</div>'
    today = ""
    for r in posts:
        at = when(r["at"])
        if f"{at:%Y-%m-%d}" != today:
            out += ("</div>" if today else "") + f'<div class="day"><h2>{at:%A} {at.day} {at:%B %Y}</h2>'
            today = f"{at:%Y-%m-%d}"
        out += (f'<article class="post h-{r["kind"]}" data-k="{r["kind"]}"><div class="post-h"><span class="chip">{KINDS[r["kind"]]}</span> <b>{E(r["text"])}</b>'
                f'<span class="meta">{link(r, pulls)}</span></div>{pair(r)}</article>')
    return out + ("</div>" if today else '<p class="meta">Nothing yet.</p>')


CSS = """
.gauges{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:12px}@media(max-width:1000px){.gauges{grid-template-columns:repeat(auto-fill,minmax(230px,1fr))}}
.gauge{background:var(--panel);border:2px solid #0b0807;border-radius:5px;box-shadow:inset 0 0 0 1px var(--edge);padding:12px 16px;display:flex;flex-direction:column}
.gauge h3{margin:0;font-size:21px;min-height:2.3em}.gauge .num{font:700 40px/1.1 var(--body);font-variant-numeric:lining-nums proportional-nums}.gauge .num small{font-size:20px;color:var(--dim);font-weight:400}
.gauge svg,.no-line{display:block;width:100%;height:64px;margin:10px 0 4px}.gauge p{margin:8px 0 0;font-size:16px;color:var(--dim)}.past{color:var(--text)}
.gauge .base{stroke:var(--edge);fill:none}.gauge polygon{fill:var(--link);opacity:.12}.gauge polyline{fill:none;stroke:var(--link);stroke-width:2;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.gauge g rect{fill:transparent}.gauge circle{fill:var(--link);stroke:var(--panel);stroke-width:2;opacity:0}.gauge circle.last,.gauge g:hover circle{opacity:1}.gauge circle.last{fill:var(--acc)}
.track{display:block;height:8px;flex:1}.track i{display:block;height:8px;border-radius:0 4px 4px 0;background:var(--link)}
.longest{max-width:46em}.longest>div{display:flex;gap:14px;align-items:center;padding:3px 0}.longest>div>span:first-child{width:220px}.longest b{width:60px;text-align:right;font-variant-numeric:tabular-nums}
.pair{margin:10px 0 4px;max-width:46em}.pair>div:not(.meta){display:flex;gap:12px;align-items:center}.pair>div>.meta{width:52px}.pair b{min-width:120px;font-size:20px}.pair .track i{background:var(--dim)}.pair .less .track i{background:var(--ok)}
#hood .post-h{flex-wrap:nowrap}#hood .post-h>.chip{flex:none;min-width:76px;text-align:center}#hood .post-h b{font-weight:400}
.h-speed .post-h>.chip{background:#6d5220}.h-memory .post-h>.chip{background:#4c3a63}.h-size .post-h>.chip{background:#4c6331}.h-code .post-h>.chip{background:#2f5560}
"""

JS = """
(function(){var h=document.getElementById('hood');if(!h)return;var posts=[].slice.call(h.querySelectorAll('.post'));
function pick(k){sessionStorage.setItem('hoodKind',k);h.querySelectorAll('.filter button').forEach(function(b){b.classList.toggle('on',b.dataset.k===k)});
posts.forEach(function(p){p.hidden=!!k&&p.dataset.k!==k});h.querySelectorAll('.day').forEach(function(d){d.hidden=!d.querySelector('.post:not([hidden])')})}
h.querySelector('.filter').addEventListener('click',function(e){var b=e.target.closest('button');if(b)pick(b.dataset.k)});pick(sessionStorage.getItem('hoodKind')||'');
h.querySelectorAll('.gauge svg').forEach(function(s){var past=s.parentNode.querySelector('.past'),was=past.textContent;
s.addEventListener('mouseover',function(e){var g=e.target.closest('[data-say]');past.textContent=g?g.dataset.say:was});s.addEventListener('mouseleave',function(){past.textContent=was})})})();
"""


# ----------------------------------------------------------------- the command

def main(argv: list[str], root: Path, work: Path, play: Callable[[list[str]], str]) -> int:
    p = argparse.ArgumentParser(prog="gk hood", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add")
    s.add_argument("text")
    s.add_argument("--kind", choices=KINDS, required=True)
    s.add_argument("--was")
    s.add_argument("--now")
    s.add_argument("--what", help="what the numbers count")
    s.add_argument("--pr", type=int)
    s.add_argument("--issue", type=int)
    s = sub.add_parser("measure")
    s.add_argument("--no-game", action="store_true", help="only files and tests")
    sub.add_parser("list")
    a = p.parse_args(argv)
    if a.cmd == "measure":
        return measure(root, work, None if a.no_game else play)
    if a.cmd == "list":
        for r in rows(root):
            print(r["at"][:10], f"{r['kind']}: {r['text']}" if r.get("text") else f"measured, {r['from']}: {r['values']}")
        return 0
    if bool(a.was) != bool(a.now):
        p.error("--was and --now belong together")
    if not a.pr and not a.issue:
        branch = re.match(r"task/(\d+)-", git(root, "branch", "--show-current"))
        if not branch:
            p.error("which ticket? --issue <n> or --pr <n>")
        a.issue = int(branch[1])
    row = append(root, {k: v for k, v in vars(a).items() if k != "cmd" and v is not None})
    print(f"added: {row['text']}")
    return 0
