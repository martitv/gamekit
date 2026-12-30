"""Now, at the top: what AI decided since the director last looked, with a veto; and the playtest list.

Nobody keeps a list of decisions. They come from what already exists: merged pull requests (one line of reason in their
text, `Decided: ...`, which `/done` writes), the `(AI, YYYY-MM-DD, #issue)` lines in design/ that hang on the pull
request of that issue, its before and after snapshots (design/devlog), and AI verdicts in the reference ledgers.

"Since they last looked" is a marker in the main checkout's `.gk/director.json`, shared by the page of every checkout and
every browser. Only the Seen button moves it (POST /api/seen), never opening or reloading the page, so an agent, a
headless browser or a rebuild cannot make them miss something. It moves to the newest thing the page showed, not to the
time of the click, and the one before is kept for Undo.

A veto (POST /api/veto) makes a GitHub issue to revert or redo one decision, with their words, the pull request and the
commit, labelled P0 so that Now and the coordinator take it first. His words are saved in `.gk/vetoes.jsonl` before gh
runs, so a failed or offline gh loses nothing and the page offers to send again. A key that already has an issue
returns that issue: one click makes one issue.

Playtest: the open `play` issues are what is new since they last played, since a verdict closes them. The page shows the
most useful 5 of them, about 4 minutes each, with one question and the command to run.

Tests and a browser check can point the state elsewhere and fake gh: GK_DIRECTOR_STATE (a folder), GK_GH (gh, or a .py).
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import subprocess
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path

from gdd_site import is_picture, md, media_tag
from gk import append_jsonl, judge_of, main_checkout, read_jsonl, who

E = html.escape
SHOWN = 6  # decisions in sight; the rest unfolds
FIRST_LOOK = timedelta(days=1)  # no marker yet: this far back
PLAYTEST = 5  # questions at most, about 4 minutes each
MINUTES = 4
KEY = re.compile(r"^[a-z]+:[\w.:-]{1,160}$")
AI_LINE = re.compile(r"\(AI,\s*(\d{4}-\d{2}-\d{2}),\s*#(\d+)\)")
ISSUES = re.compile(r"(?:closes|fixes|resolves|refs?)\s+#(\d+)", re.I)
STATE_WORD = {"accepted": "accepted", "rejected": "rejected", "selected": "liked"}
lock = threading.Lock()


def state_dir() -> Path:
    return Path(os.environ.get("GK_DIRECTOR_STATE") or main_checkout() / ".gk")


def when(text: str) -> datetime | None:
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).astimezone()
    except ValueError:
        return None


# ---------------------------------------------------------------- the marker

def seen() -> dict:
    try:
        got = json.loads((state_dir() / "director.json").read_text(encoding="utf-8"))
        return got if isinstance(got, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def mark_seen(upto: str = "", keys: list | None = None, undo: bool = False) -> dict:
    """Move the marker to `upto`, the newest timed thing the page showed, never backwards; except by Undo.
    `keys`: what has only a day (an AI line without its pull request), seen by its key."""
    with lock:
        old = seen()
        if undo:
            new = {"seen": old.get("before", ""), "keys": old.get("before_keys", [])}
        else:
            at, cur = when(upto) if upto else None, when(old.get("seen", ""))
            if upto and not at:
                raise ValueError("bad time")
            at = min(at, datetime.now().astimezone()) if at else None
            if cur and (not at or cur > at):
                at = cur
            got = [k for k in keys or [] if isinstance(k, str) and KEY.match(k)]
            if at == cur and set(got) <= set(old.get("keys", [])):
                return old  # an older page: nothing new was seen
            new = {"seen": at.isoformat(timespec="seconds") if at else "", "keys": list(dict.fromkeys(old.get("keys", []) + got))[-500:],
                   "before": old.get("seen", ""), "before_keys": old.get("keys", [])}
        path = state_dir() / "director.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(new), encoding="utf-8")
        return new


def since(items: list[dict], mark: dict, now: datetime | None = None) -> list[dict]:
    after = when(mark.get("seen", "")) or (now or datetime.now().astimezone()) - FIRST_LOOK
    known = set(mark.get("keys", []))
    return [i for i in items if i["key"] not in known and (i["at"].date() >= after.date() if i["kind"] == "rule" else i["at"] > after)]


# ---------------------------------------------------------------- what AI decided

def reason(body: str, title: str) -> str:
    """The one line of why: `Decided: ...` in the pull request text; older ones give their first sentence."""
    body = (body or "").replace("\r", "")
    if m := re.search(r"^\s*Decided:\s*(.+)$", body, re.M):
        return m[1].strip()
    keep = [line for line in body.splitlines() if line.strip() and not re.match(
        r"\s*(closes|fixes|resolves|refs?|part of)\s+#|\s*stacked on|.*Generated with \[Claude Code\]|\s*https?://|\s*Co-Authored-By:|\s*[#`|>*-]|.*\b\d+/\d+\b", line, re.I)]
    text = " ".join(" ".join(keep[:2]).split())
    first = re.match(r"(.+?[.!?])(?:\s|$)", text)
    line = first[1] if first else text
    return (line[:200].rsplit(" ", 1)[0] + "...") if len(line) > 200 else line or title


def commits(root: Path) -> dict[int, str]:
    """Squash commits on main by the number of their pull request, for a page built without GitHub."""
    for ref in ("origin/main", "main"):
        r = subprocess.run(["git", "log", ref, "--first-parent", "--format=%H%x1f%s", "-n", "400"], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            break
    out: dict[int, str] = {}
    for line in r.stdout.splitlines():
        sha, _, subject = line.partition("\x1f")
        if m := re.search(r"\(#(\d+)\)$", subject):
            out.setdefault(int(m[1]), sha)
    return out


def pictures(rows: list[dict]) -> tuple[dict | None, dict | None]:
    """Before and after of one issue's snapshots: its first `before` (else the first), its last `after` (else the last)."""
    rows = sorted(rows, key=lambda r: r.get("at", ""))
    if not rows:
        return None, None
    after = next((r for r in reversed(rows) if r.get("stage") == "after"), rows[-1])
    before = next((r for r in rows if r.get("stage") == "before"), rows[0])
    return (before if before is not after else None), after


def gather(data: dict, root: Path) -> list[dict]:
    """Every decision, newest first. `key` names it for the veto."""
    shas = commits(root)
    shots: dict[str, list] = {}
    for r in data.get("devlog", []):
        shots.setdefault(str(r.get("issue", "")), []).append(r)
    docs = ([(f'design/sections/{s["file"]}', s["title"], f'#s-{s["slug"]}', s["body"]) for s in data.get("sections", [])]
            + [(f'design/style/{s["slug"]}.md', f'{s["title"]} rules', f'#g-{s["slug"]}', s["body"]) for s in data.get("styles", [])]
            + [(f'design/compendium/{e["slug"]}.md', e["title"], f'#e-{e["slug"]}', e["body"]) for e in data.get("entities", [])])
    lines: dict[str, list] = {}
    for path, title, href, body in docs:
        for line in body.splitlines():
            for day, n in AI_LINE.findall(line):
                lines.setdefault(n, []).append({"file": path, "title": title, "href": href, "day": day,
                                                "text": " ".join(re.sub(r"^[-*]\s+", "", line.strip()).split())})
    out: list[dict] = []
    used: set[str] = set()
    for p in data.get("pulls", []):
        at = when(p.get("mergedAt") or "")
        if not at:
            continue
        issues = sorted({int(n) for n in re.findall(r"#(\d+)", p["title"]) + ISSUES.findall(p.get("body") or "")})
        snaps = max((shots.get(str(n), []) for n in issues), key=lambda rows: max((r.get("at", "") for r in rows), default=""), default=[])  # one issue's pair
        before, after = pictures(snaps)
        rules = [r for n in issues for r in lines.get(str(n), [])]
        used |= {str(n) for n in issues}
        out.append({"key": f'pr:{p["number"]}', "kind": "landed", "at": at, "title": p["title"], "url": p.get("url", ""),
                    "pr": p["number"], "commit": ((p.get("mergeCommit") or {}).get("oid") or shas.get(p["number"], "")),
                    "issues": issues, "reason": reason(p.get("body") or "", p["title"]), "before": before, "after": after, "rules": rules})
    for n, rows in lines.items():  # an AI line without a merged pull request of its own
        if n in used:
            continue
        for r in rows:
            at = when(r["day"] + "T23:59:59")
            if at:
                digest = hashlib.sha1(r["text"].encode()).hexdigest()[:12]
                out.append({"key": f"rule:{digest}", "kind": "rule", "at": at, "title": r["title"], "url": r["href"], "issues": [int(n)],
                            "reason": r["text"], "file": r["file"], "before": None, "after": None, "rules": []})
    titles = {e["slug"]: e["title"] for e in data.get("entities", [])}
    for s in data.get("sections", []) + data.get("styles", []):
        ids = {r["id"]: r for r in s["refs"]}
        for r in s["refs"]:
            if judge_of(r) != "ai" or r["state"] not in STATE_WORD:
                continue
            at = when(r.get("decided_at") or r.get("at") or "")
            if not at:
                continue
            where = titles.get(r.get("entity", ""), s["title"])
            href = f'#e-{r["entity"]}' if r.get("entity") in titles else ""
            out.append({"key": f'ref:{r["_ledger"]}:{r["id"]}', "kind": "verdict", "at": at, "url": href,
                        "title": f'{where}: AI {STATE_WORD[r["state"]]} {r["id"]}', "ledger": r["_ledger"], "id": r["id"], "state": r["state"],
                        "reason": str(r.get("reason") or "").removeprefix("Agent check: ") or "no reason written",
                        "before": ids.get(r.get("parent", "")), "after": r, "rules": [], "issues": []})
    return sorted(out, key=lambda i: i["at"], reverse=True)


def save_index(items: list[dict], out_dir: Path) -> None:
    """What the server needs to write a veto issue, so the page sends only a key and their words."""
    keep = ("kind", "title", "url", "pr", "commit", "issues", "reason", "file", "ledger", "id", "state")
    index = {i["key"]: {k: i[k] for k in keep if k in i} for i in items}
    (out_dir / "decided.json").write_text(json.dumps(index), encoding="utf-8")


# ---------------------------------------------------------------- veto

def vetoes() -> dict[str, dict]:
    return read_jsonl(state_dir() / "vetoes.jsonl", "key")


def issue_text(item: dict, why: str, by: str) -> tuple[str, str]:
    day = datetime.now().astimezone().strftime("%Y-%m-%d")
    quote = "\n".join("> " + line for line in why.splitlines())
    if item["kind"] == "landed":
        sha = item.get("commit") or ""
        what = (f'Revert or redo pull request #{item["pr"]} "{item["title"]}"'
                + (f", merged as commit `{sha}`" if sha else "") + "." + (f'\n{item["url"]}' if item.get("url") else ""))
        what += "".join(f"\nIts issue: #{n}." for n in item.get("issues", []))
        how = (f"- Revert: `git revert {sha or '<squash commit>'}` in a pull request of its own (`done` skill, Gotchas), "
               "then reopen its issue with the reason. Or redo it, so that the reason holds.")
        title = f'Veto: {item["title"]} (#{item["pr"]})'
    elif item["kind"] == "verdict":
        what = (f'Redo the AI verdict on take `{item["id"]}` in `design/refs/{item["ledger"]}.jsonl`: '
                f'AI {item["state"]} it ("{item["reason"]}").')
        how = (f'- Overrule it with `gk ref set {item["ledger"]} {item["id"]} <state> --director --reason "<their words>"`, '
               "or make a new take that meets the reason.")
        title = f'Veto: {item["title"]}'
    else:
        what = f'Rewrite or drop this AI line in `{item.get("file", "")}`:\n\n> {item["reason"]}'
        how = "- Change the line and what was built on it."
        title = f'Veto: an AI line in {item["title"]}'
    body = (f"The director vetoed this in the GDD page.\n\n{what}\n\nTheir words:\n\n{quote}\n\n"
            f"{how}\n- Write the reason down as a rule where the next session reads it (`gdd` skill, Verdicts), in these words: "
            f"`- <rule> ({by}, {day}, #<this issue>)`.\n- Look for the same mistake elsewhere (`design/direction.md`).\n")
    return title[:200], body


def gh_command() -> list[str]:
    gh = os.environ.get("GK_GH") or "gh"
    return [sys.executable, gh] if gh.endswith(".py") else [gh]


def veto(root: Path, key: str, why: str) -> dict:
    """One issue per key. His words are saved before gh runs."""
    why = (why or "").strip()
    if not KEY.match(key or ""):
        return {"ok": False, "msg": "bad veto"}
    if not why:
        return {"ok": False, "msg": "A word of why first."}
    why = why[:2000]
    try:
        index = json.loads((root / "design" / ".site" / "decided.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        index = {}
    item = index.get(key)
    if not item:
        return {"ok": False, "msg": "This decision is not on the page any more. Reload."}
    log = state_dir() / "vetoes.jsonl"
    with lock:
        old = vetoes().get(key)
        if old and old.get("issue"):
            return {"ok": True, "issue": old["issue"], "number": old.get("number"), "msg": "already vetoed"}
        by = who()
        row = {"key": key, "why": why, "by": by, "at": datetime.now().astimezone().isoformat(timespec="seconds"), "title": item["title"]}
        append_jsonl(log, row)
        title, body = issue_text(item, why, by)
        cmd = gh_command() + ["issue", "create", "--title", title, "--body-file", "-", "--label", "P0", "--label", "ticket"]
        try:
            r = subprocess.run(cmd, cwd=root, input=body, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            url = next((w for w in reversed(r.stdout.split()) if re.match(r"https?://\S+/issues/\d+$", w)), "") if r.returncode == 0 else ""
            error = "" if url else (r.stderr or r.stdout or "gh said nothing").strip()[-300:]
        except (OSError, subprocess.TimeoutExpired) as e:
            url, error = "", str(e)
        if not url:
            append_jsonl(log, dict(row, error=error))
            return {"ok": False, "msg": f"Saved, but no issue yet: {error}"}
        number = int(url.rsplit("/", 1)[1])
        append_jsonl(log, dict(row, issue=url, number=number))
        return {"ok": True, "issue": url, "number": number, "msg": f"made #{number}"}


def answer(root: Path, path: str, body: dict) -> tuple[int, dict]:
    """POST /api/seen and /api/veto."""
    if path == "/api/seen":
        try:
            keys = body.get("keys") if isinstance(body.get("keys"), list) else []
            mark_seen(str(body.get("upto", "")), keys[:200], undo=bool(body.get("undo")))
        except ValueError:
            return 400, {"ok": False, "msg": "bad time"}
        return 200, {"ok": True, "msg": "seen"}
    got = veto(root, str(body.get("key", "")), str(body.get("why", "")))
    return (200 if got["ok"] or got["msg"].startswith("Saved") else 400), got


# ---------------------------------------------------------------- the page

def inline(text: str) -> str:
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", E(text))


def card(i: dict, cache: Path, vetoed: dict | None) -> str:
    pics = "".join(f'<figure class="dpic"><span>{word}</span>{media_tag(r, cache)}</figure>'
                   for word, r in (("before", i["before"]), ("after", i["after"])) if r and (is_picture(r) or r.get("kind") == "video"))
    url = i.get("url") or ""
    name = f'<a href="{E(url)}"{"" if url.startswith("#") else " target=_blank"}>{E(i["title"])}</a>' if url else E(i["title"])
    meta = [f'#{i["pr"]}' if i.get("pr") else "", f'<code>{E(i["commit"][:8])}</code>' if i.get("commit") else "", f'{i["at"]:%d %b %H:%M}']
    rules = "".join(f'<li>{md(E(r["text"]))}</li>' for r in i["rules"][:3])
    if vetoed and vetoed.get("issue"):
        act = f'<span class="vetoed">Vetoed: <a href="{E(vetoed["issue"])}" target="_blank">#{vetoed.get("number", "")}</a></span>'
    else:
        note = f'Saved, not sent yet: {E(vetoed.get("error", ""))}' if vetoed else ""
        act = (f'<button class="veto-open" title="Revert or redo this, with a word of why">Veto</button>'
               f'<div class="veto-f" data-key="{E(i["key"])}"{"" if vetoed else " hidden"}><input placeholder="why? (needed)" value="{E(vetoed.get("why", "")) if vetoed else ""}">'
               f'<button class="veto-go">{"Send again" if vetoed else "Make the issue"}</button><span class="vmsg{" err" if note else ""}">{note}</span></div>')
    return (f'<li class="dec k-{i["kind"]}">{f"<div class=dpics>{pics}</div>" if pics else ""}<div class="dtext"><b>{name}</b>'
            f'{f"<p class=why>{inline(i['reason'])}</p>" if i["reason"] != i["title"] else ""}{f"<ul class=drules>{rules}</ul>" if rules else ""}'
            f'<span class="meta">{" · ".join(m for m in meta if m)}</span></div><div class="dact">{act}</div></li>')


def section(items: list[dict], cache: Path, mark: dict | None = None, gone: dict | None = None, now: datetime | None = None) -> str:
    """The block on Now. `items`: every decision, newest first."""
    mark = seen() if mark is None else mark
    gone = vetoes() if gone is None else gone
    new = since(items, mark, now)
    at = when(mark.get("seen", ""))
    head = f"since you looked {at:%d %b %H:%M}" if at else "in the last day"
    undo = '<button class="unseen" title="Show them again">Undo</button>' if "before" in mark else ""
    if not new:
        return (f'<div class="decided"><h3>AI decided <span class="meta">nothing new {head}</span> {undo}</h3>'
                f'<span class="vmsg dmsg"></span><p class="meta"><a href="#feed">The whole feed</a></p></div>')
    cards = [card(i, cache, gone.get(i["key"])) for i in new]
    more = f'<details><summary>{len(cards) - SHOWN} more</summary><ul class="decs">{"".join(cards[SHOWN:])}</ul></details>' if len(cards) > SHOWN + 1 else ""
    shown = cards if not more else cards[:SHOWN]
    upto = max((i["at"] for i in new if i["kind"] != "rule"), default=None)
    days = " ".join(i["key"] for i in new if i["kind"] == "rule")
    return (f'<div class="decided"><h3>AI decided <em>{len(new)}</em> <span class="meta">{head}. Veto what is wrong: it becomes an issue to revert or redo.</span></h3>'
            f'<ul class="decs">{"".join(shown)}</ul>{more}<p class="dfoot"><button class="seen" data-upto="{upto.isoformat(timespec='seconds') if upto else ''}" data-keys="{E(days)}" title="Hide these until something new lands">Seen all {len(new)}</button>'
            f'{undo}<span class="vmsg dmsg"></span> <a href="#feed">The whole feed</a></p></div>')


def question(texts: list[str], title: str) -> str:
    """The question the issue asks the director: the newest text with a `?` sentence, else one made from the title."""
    for text in reversed(texts):
        plain = re.sub(r"`[^`]*`|\*\*|__", " ", text or "")
        if m := re.search(r"([A-Z][^.!?\n]{3,160}\?)", plain):
            return " ".join(m[1].split())
    return f"{title}: how does it feel?"


def playtest(play: list[dict], said: dict[int, list[str]]) -> list[dict]:
    """The most useful questions, about 20 minutes: priority, feel-critical, one with a command, the newest."""
    def useful(p: dict) -> tuple:
        names = {l["name"] for l in p["issue"].get("labels") or []}
        prio = next((n for n in ("P0", "P1", "P2", "P3") if n in names), "P9")
        return (prio, "feel-critical" not in names, not p["run"], -p["issue"]["number"])

    picked = sorted(play, key=useful)[:PLAYTEST]
    return [dict(p, question=question([p["issue"].get("body") or "", *said.get(p["issue"]["number"], [])], p["issue"]["title"])) for p in picked]


def scene_name(run: str) -> str:
    """`... playtest demo/door_try.tscn -- --x` -> `door try`."""
    m = re.search(r"([\w]+)\.tscn", run)
    return m[1].replace("_", " ") if m else "the game"


def playtest_html(play: list[dict], said: dict[int, list[str]]) -> str:
    picked = playtest(play, said)
    if not picked:
        return "<h3>Playtest</h3><p class=meta>Nothing to play.</p>"
    rest = len(play) - len(picked)
    items = "".join(
        f'<li class="ask"><span class="q-t">{E(p["question"])}</span>'
        + ("".join(f'<button class="play" data-run="{E(r)}">Play {E(scene_name(r))}</button><span class="vmsg"></span><button class="copy small" title="Copy">{E(r)}</button>' for r in p["run"][:1]) or '<span class="meta">No run command in the issue.</span>')
        + f'<a class="meta" href="{E(p["issue"].get("url", ""))}" target="_blank">#{p["issue"]["number"]} {E(p["issue"]["title"])}</a></li>' for p in picked)
    return (f'<h3>Playtest <em>{len(picked)}</em> <span class="meta">about {len(picked) * MINUTES} minutes'
            f'{f", {rest} more wait" if rest > 0 else ""}</span></h3><ol class="asks playtest">{items}</ol>')


CSS = """
.decided{margin:26px 0 6px;padding-top:6px;border-top:1px solid var(--edge)}.decided h3 .meta{font-family:var(--body);font-weight:400;margin-left:6px}
.decs{list-style:none;padding:0;margin:0}.dec{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:14px;align-items:start;padding:10px 0;border-bottom:1px solid #0007}
.dec:last-child{border:0}.dpics{display:flex;gap:6px}.dpic{margin:0;width:120px;position:relative}.dpic img,.dpic video{width:120px;height:78px;object-fit:cover;display:block;cursor:zoom-in;background:var(--deep)}
.dpic span{position:absolute;left:0;top:0;background:#000a;color:var(--dim);font-size:13px;padding:0 5px}.dpic .missing{width:120px;height:78px;padding:8px 4px;font-size:12px;overflow:hidden}
.dtext{grid-column:2}.dtext b a{color:var(--text);text-decoration:none;font-size:18px}.dtext b a:hover{text-decoration:underline}.why{margin:2px 0 4px;max-width:52em}
.dtext>.meta{display:block}.why code{background:var(--deep);padding:1px 6px;border-radius:3px;font-size:.84em;color:var(--dim)}.decided details>summary{cursor:pointer;color:var(--dim);padding:8px 0}
.drules{margin:0 0 4px;padding-left:18px;font-size:15px;color:var(--dim)}.drules p{margin:0}.dact{grid-column:3;min-width:96px;text-align:right}
.dact>button,.dfoot button,.decided h3 button{background:var(--edge);border:0;color:var(--text);font:700 15px var(--body);padding:6px 14px 7px;cursor:pointer}.dact>button:hover,.dfoot button:hover{filter:brightness(1.4)}
.veto-f{display:flex;flex-direction:column;gap:5px;margin-top:6px;width:260px}.veto-f input{background:var(--deep);border:1px solid var(--edge);border-radius:3px;color:var(--text);padding:6px 8px;font:inherit;font-size:15px}
.veto-f button{background:var(--rust);border:0;color:#fff3e0;font:700 15px var(--body);padding:6px 10px 7px;cursor:pointer}.veto-f button:disabled{opacity:.5}
.vetoed{color:var(--acc);font-weight:700}.dfoot{display:flex;gap:12px;align-items:center;margin:10px 0 0}
.dact>button,.veto-f,.dfoot button,.decided h3 button{display:none}.live .dact>button,.live .dfoot button,.live .decided h3 button{display:inline-block}.live .veto-f{display:flex}.live .veto-f[hidden]{display:none}
#now .cols{grid-template-columns:repeat(2,minmax(0,1fr))}@media(max-width:1000px){#now .cols{grid-template-columns:minmax(0,1fr)}.dec{grid-template-columns:minmax(0,1fr)}.dpics,.dtext,.dact{grid-column:1;text-align:left}}
.playtest{counter-reset:q}.playtest .ask{counter-increment:q}.q-t{display:block;font-size:19px;font-weight:700;margin-bottom:6px}.q-t::before{content:counter(q) ". ";color:var(--acc)}
"""

JS = """
(function(){var d=document.querySelector('.decided');if(!d)return;
function post(url,body,msg,done){msg.className='vmsg';msg.textContent='saving...';
fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json()})
.then(function(j){if(!j.ok){msg.className='vmsg err';msg.textContent=j.msg}else{msg.textContent=j.msg}done(j)})
.catch(function(e){msg.className='vmsg err';msg.textContent='not sent: '+e;done({ok:false})})}
d.querySelectorAll('.veto-f').forEach(function(f){var i=f.querySelector('input'),k='veto:'+f.dataset.key,v=sessionStorage.getItem(k);
if(v){i.value=v;f.hidden=false}i.addEventListener('input',function(){sessionStorage.setItem(k,i.value)})});
d.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
if(b.classList.contains('veto-open')){var f=b.parentNode.querySelector('.veto-f');f.hidden=!f.hidden;if(!f.hidden)f.querySelector('input').focus();return}
if(b.classList.contains('veto-go')){var f=b.closest('.veto-f'),i=f.querySelector('input'),m=f.querySelector('.vmsg');
if(!i.value.trim()){m.className='vmsg err';m.textContent='A word of why first.';i.focus();return}if(b.disabled)return;b.disabled=true;
post('/api/veto',{key:f.dataset.key,why:i.value},m,function(j){if(j.ok){sessionStorage.removeItem('veto:'+f.dataset.key);
m.innerHTML='Vetoed: <a target="_blank"></a>';m.firstElementChild.href=j.issue;m.firstElementChild.textContent='#'+j.number}else{b.disabled=false;b.textContent='Send again'}});return}
if(b.classList.contains('seen')||b.classList.contains('unseen')){b.disabled=true;
post('/api/seen',b.classList.contains('seen')?{upto:b.dataset.upto,keys:b.dataset.keys.split(' ').filter(Boolean)}:{undo:true},d.querySelector('.dmsg'),function(){b.disabled=false})}})})();
"""
