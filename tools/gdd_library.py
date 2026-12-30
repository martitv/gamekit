"""The Library: concept art, reference material and other things worth keeping, in one place, also when they belong to nothing in the game yet.

One system with the references: an entry is a row in `design/refs/library.jsonl` (union-merged like every ledger) and its file
goes into `design/media/refs/library/` through `gk.into_media`, shared with `gk media push`. A row:

    id, state "candidate" (adding is not a verdict), kind image|video|audio|link, title, caption (why it is good), tags,
    source (where it came from), file or url, entity (compendium slug, optional, also later: `gk lib tag`),
    by (login), added ("director" when the person added it in the page or said so, else "ai"), at

The Library tab shows these and, from the other ledgers, what is worth seeing again: accepted references and outside
material (`inspiration`, `sketch`) nobody rejected. Liked, open and rejected takes stay on their own page.

Ways in: `gk lib add` for agents, and POST /api/library from the page (drop, paste or pick a file, or paste a link).
The page route trusts only this page on this machine (gdd_serve checks Host and Origin), takes at most LIMIT bytes,
only the file types in TYPES with matching content, names files itself and never fetches a link.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import secrets
import subprocess
import threading
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import gk

LEDGER = "library"
LIMIT = 40 * 1024 * 1024  # a clip of a few seconds, a big painting
JSON_LIMIT = 64 * 1024
E = html.escape
WORD = {"image": "picture", "video": "clip", "audio": "sound", "link": "link"}
OUTSIDE = {"inspiration", "sketch"}  # material from outside, kept also before anyone judged it
lock = threading.Lock()


def _riff(form: bytes):
    return lambda h: h[:4] == b"RIFF" and h[8:12] == form


def _mp3(h: bytes) -> bool:
    return h[:3] == b"ID3" or (len(h) > 1 and h[0] == 0xFF and h[1] & 0xE0 == 0xE0)


# extension -> (kind, does the content look like it). No svg, html, pdf or anything else a browser could run.
TYPES = {
    ".png": ("image", lambda h: h[:8] == b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image", lambda h: h[:3] == b"\xff\xd8\xff"),
    ".jpeg": ("image", lambda h: h[:3] == b"\xff\xd8\xff"),
    ".gif": ("image", lambda h: h[:6] in (b"GIF87a", b"GIF89a")),
    ".webp": ("image", _riff(b"WEBP")),
    ".mp4": ("video", lambda h: h[4:8] == b"ftyp"),
    ".mov": ("video", lambda h: h[4:8] == b"ftyp" or h[4:8] in (b"moov", b"mdat", b"wide", b"free")),
    ".webm": ("video", lambda h: h[:4] == b"\x1a\x45\xdf\xa3"),
    ".wav": ("audio", _riff(b"WAVE")),
    ".ogg": ("audio", lambda h: h[:4] == b"OggS"),
    ".mp3": ("audio", _mp3),
}


def ledger(design: Path) -> Path:
    return design / "refs" / f"{LEDGER}.jsonl"


def slug(text: str, most: int = 40) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:most].strip("-")


def tags_of(text: str | list) -> list[str]:
    words = text if isinstance(text, list) else re.split(r"[,;\s]+", text or "")
    return list(dict.fromkeys(t for w in words if (t := slug(str(w), 30))))[:12]


def one_line(text: str, most: int) -> str:
    return " ".join(str(text or "").split())[:most]


def link_ok(url: str) -> str:
    """The link as it is kept, or ValueError. Only http(s): it is shown as a link and never fetched."""
    url = str(url or "").strip()
    if not url or len(url) > 2000 or re.search(r"[\s\x00-\x1f\x7f<>\"]", url):
        raise ValueError("not a link")
    parts = urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise ValueError("only http and https links")
    return url


def kind_of(path: Path, ext: str) -> str:
    """The kind of a file, or ValueError: its extension must be allowed and its first bytes must match it."""
    ext = ext.lower()
    if ext not in TYPES:
        raise ValueError(f"not a picture, clip or sound the page can show ({ext or 'no extension'}). Allowed: {' '.join(TYPES)}")
    with open(path, "rb") as fh:
        head = fh.read(16)
    kind, looks = TYPES[ext]
    if not looks(head):
        raise ValueError(f"the file is not a real {ext[1:]}")
    return kind


def entities(design: Path) -> dict[str, str]:
    """Compendium slugs and titles."""
    out = {}
    for f in sorted((design / "compendium").glob("*.md")):
        if f.name.startswith("_"):
            continue
        m = re.search(r"^title:\s*(.+)$", f.read_text(encoding="utf-8").split("\n---", 1)[0], re.M)
        out[f.stem] = m[1].strip() if m else f.stem.replace("-", " ").title()
    return out


def taken_ids(design: Path) -> set[str]:
    return {i for p in (design / "refs").glob("*.jsonl") for i in gk.read_jsonl(p, "id")}


def add(source: str, why: str, *, title: str = "", tags: str | list = "", where: str = "", entity: str = "",
        director: bool = False, ext: str = "", design: Path | None = None) -> dict:
    """Add one entry. `source` is a file or an http(s) link. `ext` names the type of a file whose own name says nothing (an upload).
    ValueError when something is not right; nothing is written then."""
    design = design or gk.DESIGN
    why = one_line(why, 400)
    if not why:
        raise ValueError("say in one line why it is good")
    title, where = one_line(title, 120), str(where or "").strip()
    if where:
        where = link_ok(where)
    if entity and entity not in entities(design):
        raise ValueError(f"no compendium entry '{entity}'")
    row: dict = {"state": "candidate", "caption": why, "tags": tags_of(tags), "by": gk.who(), "added": "director" if director else "ai"}
    is_link = str(source).strip().lower().startswith(("http://", "https://", "javascript:", "data:", "file:", "ftp:"))
    if is_link:
        row["url"], row["kind"] = link_ok(source), "link"
        title = title or urlsplit(row["url"]).hostname or "link"
    else:
        src = Path(source)
        if not src.is_file():
            raise ValueError(f"no such file: {source}")
        if gk.media_cache().resolve() in src.resolve().parents:
            raise ValueError("this file is a reference already: file it under a thing with `gk ref tag`, or add a copy")
        if src.stat().st_size > LIMIT:
            raise ValueError(f"larger than {LIMIT // 2**20} MB: cut it shorter")
        row["kind"] = kind_of(src, ext or src.suffix)
        title = title or one_line(Path(src.name).stem.replace("_", " ").replace("-", " "), 120)
    if where:
        row["source"] = where
    if entity:
        row["entity"] = entity
    row["title"] = title or "untitled"
    with lock:
        taken = taken_ids(design)
        base = slug(row["title"]) or "entry"
        rid = base if base not in taken else next(f"{base}-{n}" for n in range(2, 10**6) if f"{base}-{n}" not in taken)
        row["id"], row["at"] = rid, gk.now()
        if not is_link:
            row["file"] = gk.into_media(src, f"refs/{LEDGER}", rid)
        gk.append_jsonl(ledger(design), row)
    return row


def tag(entity: str, ids: list[str], design: Path | None = None) -> int:
    """File library entries under a compendium entry. The entry's page then shows them."""
    design = design or gk.DESIGN
    if entity not in entities(design):
        raise ValueError(f"no compendium entry '{entity}'")
    rows = gk.read_jsonl(ledger(design), "id")
    missing = [i for i in ids if i not in rows]
    if missing:
        raise ValueError(f"not in the library: {', '.join(missing)}")
    for i in ids:
        gk.append_jsonl(ledger(design), dict(rows[i], entity=entity))
    return len(ids)


# ----------------------------------------------------------------- what the tab shows


def catalogue(design: Path) -> list[dict]:
    """Library entries, newest first, then the references worth seeing again."""
    names = entities(design)
    lib, takes = [], []
    for p in sorted((design / "refs").glob("*.jsonl")):
        own = p.stem == LEDGER
        for r in gk.read_jsonl(p, "id").values():
            if not own and not (r.get("state") == "accepted" or (r.get("kind") in OUTSIDE and r.get("state") != "rejected")):
                continue
            ent = r.get("entity", "")
            kind = r.get("kind", "")
            if kind not in WORD:
                ext = Path(r.get("file", "")).suffix.lower()
                kind = TYPES[ext][0] if ext in TYPES else "link" if r.get("url") else "file"
            home = (f"#e-{ent}" if ent in names else f"#g-{p.stem[6:]}" if p.stem.startswith("style-") else
                    "" if own else f"#s-{p.stem}")
            item = dict(r, _ledger=p.stem, _kind=kind, _home=home, _home_title=names.get(ent, "" if own else p.stem.replace("-", " ")),
                        _title=r.get("title") or names.get(ent, "") or r["id"],
                        _tags=list(dict.fromkeys((r.get("tags") or []) + ([ent] if ent else []) + ([] if own else [p.stem]))),
                        _who=("AI" if r.get("added") == "ai" else r.get("by", "")) if own else r.get("by", ""))
            (lib if own else takes).append(item)
    lib.sort(key=lambda r: r.get("at", ""), reverse=True)
    takes.sort(key=lambda r: r.get("decided_at") or r.get("at", ""), reverse=True)
    takes.sort(key=lambda r: r["_kind"] != "image")  # pictures first, newest first
    return lib + takes


def find(items: list[dict], words: list[str], tag_: str = "", kind: str = "") -> list[dict]:
    want = [w.lower() for w in words]
    out = []
    for r in items:
        text = " ".join([r["id"], r["_title"], r.get("caption", ""), " ".join(r["_tags"]), r["_home_title"]]).lower()
        if all(w in text for w in want) and (not tag_ or slug(tag_) in r["_tags"]) and (not kind or kind in (r["_kind"], WORD.get(r["_kind"]))):
            out.append(r)
    return out


def anchor(url: str, text: str) -> str:
    try:
        url = link_ok(url)
    except ValueError:
        return E(text)
    return f'<a class="linkref" href="{E(url)}" target="_blank" rel="noopener noreferrer">{E(text)}</a>'


def card(r: dict, cache: Path) -> str:
    import gdd_site
    if r.get("file"):
        shown = gdd_site.media_tag(r, cache)
    else:
        host = urlsplit(r.get("url", "")).hostname or ""
        shown = f'<div class="lib-link">{anchor(r.get("url", ""), host or "link")}</div>'
    text = " ".join([r["id"], r["_title"], r.get("caption", ""), " ".join(r["_tags"]), r["_home_title"]]).lower()
    meta = [WORD.get(r["_kind"], r["_kind"]), r["_who"], (r.get("at") or "")[:10]]
    where = anchor(r["source"], "source") if r.get("source") else ""
    home = f'<a href="{E(r["_home"])}">{E(r["_home_title"] or "its page")}</a>' if r["_home"] else ""
    tags = "".join(f'<button class="lib-tag" data-tag="{E(t)}">{E(t)}</button>' for t in r["_tags"])
    by_ai = r["_ledger"] == LEDGER and r.get("added") == "ai"
    return (f'<figure class="ref lib-card" data-q="{E(text)}" data-tags="{E(" ".join(r["_tags"]))}" data-kind="{E(r["_kind"])}" '
            f'data-from="{"lib" if r["_ledger"] == LEDGER else "take"}" id="l-{E(r["_ledger"])}-{E(r["id"])}">{shown}<figcaption>'
            f'<b>{E(r["_title"])}</b>{" <span class=chip>AI added</span>" if by_ai else ""}'
            f'{f"<div class=cap>{E(r["caption"])}</div>" if r.get("caption") else ""}<div class="lib-tags">{tags}</div>'
            f'<div class="meta">{" · ".join(E(m) for m in meta if m)}{" · " + where if where else ""}{" · " + home if home else ""}'
            f' · <code>{E(r["id"])}</code></div></figcaption></figure>')


def page(items: list[dict], design: Path, cache: Path) -> str:
    lib = sum(r["_ledger"] == LEDGER for r in items)
    count = Counter(t for r in items for t in r["_tags"])
    tags = "".join(f'<button data-tag="{E(t)}">{E(t)} <em>{n}</em></button>' for t, n in count.most_common(18))
    kinds = "".join(f'<button data-kind="{k}">{w}s</button>' for k, w in WORD.items() if any(r["_kind"] == k for r in items))
    pick = "".join(f'<option value="{E(s)}">{E(t)}</option>' for s, t in entities(design).items())
    accept = ",".join(TYPES) + ",image/*,video/*,audio/*"
    return f'''<h1>Library</h1><p class="lead">Concept art, reference material and anything worth keeping, also for nothing in the game yet. Then the accepted references of every page.</p>
<div class="lib-add frame"><div class="lib-drop" tabindex="0" role="button">Drop a picture, clip or sound here, paste one (Ctrl+V), paste a link, or <u>choose a file</u>
<input type="file" accept="{accept}" hidden></div><div class="lib-got"></div>
<div class="lib-row"><input name="why" placeholder="Why is it good? One line" maxlength="400"><button class="lib-save">Add</button></div>
<div class="lib-row more"><input name="link" placeholder="Link: https://... (or where the file comes from)"><input name="title" placeholder="Title (optional)" maxlength="120">
<input name="tags" placeholder="tags, comma between"><select name="entity"><option value="">Belongs to: nothing yet</option>{pick}</select></div><span class="vmsg"></span></div>
<div class="lib-find"><input id="lib-q" type="search" placeholder="Search the library" aria-label="Search the library">
<div class="filter"><button data-from="lib">Library <em>{lib}</em></button><button data-from="take">From the pages <em>{len(items) - lib}</em></button>{kinds}</div>
<div class="filter lib-tags-all">{tags}</div><p class="meta lib-n"></p></div>
<div class="gallery lib-grid">{"".join(card(r, cache) for r in items) or ""}</div>
<p class="meta">Agents: <code>gk lib find &lt;words&gt;</code>, <code>gk lib add &lt;file-or-url&gt; --why "..."</code>, <code>gk lib tag &lt;entity&gt; &lt;ids&gt;</code>.</p>'''


def on_entity(items: list[dict], entity: str, cache: Path) -> str:
    """Library entries filed under one compendium entry, for its page."""
    mine = [r for r in items if r["_ledger"] == LEDGER and r.get("entity") == entity]
    return f'<h2>From the library</h2><div class="gallery">{"".join(card(r, cache) for r in mine)}</div>' if mine else ""


# ----------------------------------------------------------------- the page's way in


def handle(h, design: Path, root: Path) -> None:
    """POST /api/library from the page: a JSON link entry, or the raw bytes of one file with its details in the query.
    gdd_serve has already checked that the request comes from this page on this machine."""
    ctype = h.headers.get("Content-Type", "").split(";")[0].strip().lower()
    try:
        length = int(h.headers.get("Content-Length", ""))
    except ValueError:
        h._json(411, {"ok": False, "msg": "no length"})
        return
    if length <= 0 or length > LIMIT:
        h._json(413, {"ok": False, "msg": f"too large: at most {LIMIT // 2**20} MB"})
        return
    tmp = None
    try:
        if ctype == "application/json":
            if length > JSON_LIMIT:
                raise ValueError("too large")
            meta = json.loads(h.rfile.read(length) or b"{}")
            if not isinstance(meta, dict):
                raise ValueError("bad json")
            source, ext = str(meta.get("url", "")), ""
            link_ok(source)
        elif ctype == "application/octet-stream":
            meta = {k: v[0] for k, v in parse_qs(urlsplit(h.path).query).items()}
            ext = Path(str(meta.get("name", ""))).suffix.lower()
            if ext not in TYPES:
                raise ValueError(f"not a picture, clip or sound the page can show ({ext or 'no extension'})")
            tmp = gk.WORK / "uploads" / f"{secrets.token_hex(8)}{ext}"
            tmp.parent.mkdir(parents=True, exist_ok=True)
            left = length
            with open(tmp, "wb") as fh:
                while left > 0:
                    chunk = h.rfile.read(min(left, 1 << 20))
                    if not chunk:
                        raise ValueError("the upload broke off")
                    fh.write(chunk)
                    left -= len(chunk)
            source = str(tmp)
        else:
            h._json(415, {"ok": False, "msg": "send a file or a link"})
            return
        named = Path(str(meta.get("name", "")).replace("\\", "/")).stem.replace("_", " ").replace("-", " ")
        row = add(source, str(meta.get("why", "")), title=str(meta.get("title", "")) or (named if tmp else ""), tags=str(meta.get("tags", "")),
                  where=str(meta.get("link", "") if ctype != "application/json" else meta.get("source", "")),
                  entity=str(meta.get("entity", "")), director=True, ext=ext, design=design)
    except (ValueError, json.JSONDecodeError, SystemExit) as e:
        h._json(400, {"ok": False, "msg": str(e) or "not saved"})
        return
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
    try:
        import gdd_site
        gdd_site.build(root, gk.media_cache(), use_gh=False)
    except Exception as e:  # saved; a failed rebuild only means a stale page
        h._json(200, {"ok": True, "msg": f"saved as {row['id']}; rebuild failed: {e}"})
        return
    h._json(200, {"ok": True, "msg": f"saved as {row['id']}", "id": row["id"]})


# ----------------------------------------------------------------- not committed yet


def unlanded(root: Path) -> list[str]:
    """Library lines that are in a folder but in no commit: added in the page of main or of a task folder."""
    out = []
    for folder in dict.fromkeys([root, gk.main_checkout()]):
        rel = f"design/refs/{LEDGER}.jsonl"
        if not (folder / rel).exists():
            continue
        r = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=folder, capture_output=True, text=True)
        if not r.stdout.strip():
            continue
        d = subprocess.run(["git", "diff", "--numstat", "--", rel], cwd=folder, capture_output=True, text=True).stdout.split()
        n = int(d[0]) if d and d[0].isdigit() else len((folder / rel).read_text(encoding="utf-8").splitlines())
        out.append(f"  {n} library line(s) not committed in {folder.name}: run `gk lib land` there")
    return out


def land(root: Path) -> int:
    """Commit what the page added to the library: push its files first, then the ledger and the media manifest. On main also push."""
    rel = f"design/refs/{LEDGER}.jsonl"
    if not subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=root, capture_output=True, text=True).stdout.strip():
        print("Nothing to land: the library is committed.")
        return 0
    paths = [rel]
    if gk.load_env().get("MEDIA_REMOTE"):
        if gk.cmd_media(argparse.Namespace(action="push")) != 0:
            print("Some media did not push; the ledger is committed anyway, run `gk media push` again.")
        paths.append("design/media.jsonl")
    else:
        print("MEDIA_REMOTE is not set: the files stay on this machine until `gk media push`.")
    paths = [p for p in paths if subprocess.run(["git", "status", "--porcelain", "--", p], cwd=root, capture_output=True, text=True).stdout.strip()]
    subprocess.run(["git", "add", "--", *paths], cwd=root, check=True)
    r = subprocess.run(["git", "commit", "-m", "Library: entries added in the GDD page", "--only", "--", *paths], cwd=root, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout + r.stderr)
        return 1
    print(f"committed {', '.join(paths)}")
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=root, capture_output=True, text=True).stdout.strip()
    if branch == "main":  # ledger lines only, merge=union: nothing to review
        for cmd in (["git", "pull", "--no-rebase", "--no-edit", "-q"], ["git", "push", "-q"]):
            r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
            if r.returncode:
                print(f"{' '.join(cmd)} failed; the commit is safe here. {r.stderr.strip()}")
                return 1
        print("pushed to main")
    return 0


# ----------------------------------------------------------------- gk lib


def cli(sub) -> None:
    s = sub.add_parser("lib", help="the Library: concept art and reference material, also for nothing in the game yet")
    ls = s.add_subparsers(dest="action", required=True)
    r = ls.add_parser("add", help="add a file (picture, clip, sound) or an http(s) link")
    r.add_argument("source")
    r.add_argument("--why", required=True, help="one line: why it is good")
    r.add_argument("--title", default="")
    r.add_argument("--tags", default="", help="comma separated")
    r.add_argument("--source", dest="where", default="", help="link to where a file comes from")
    r.add_argument("--entity", default="", help="compendium entry slug it belongs to")
    r.add_argument("--director", action="store_true", help="the director added it (their own pick), not AI")
    r = ls.add_parser("find", help="search the library and the accepted references, before you make something new")
    r.add_argument("words", nargs="*")
    r.add_argument("--tag", default="")
    r.add_argument("--kind", default="", help="image|video|audio|link (or picture|clip|sound)")
    r = ls.add_parser("tag", help="file library entries under a compendium entry")
    r.add_argument("entity")
    r.add_argument("ids", nargs="+")
    ls.add_parser("land", help="commit (and on main push) library entries added in the page")
    s.set_defaults(fn=run)


def run(a: argparse.Namespace) -> int:
    try:
        if a.action == "add":
            row = add(a.source, a.why, title=a.title, tags=a.tags, where=a.where, entity=a.entity, director=a.director)
            print(f"added {row['id']} ({row['kind']}) to design/refs/{LEDGER}.jsonl. Shared after `gk media push`; commit the ledger.")
        elif a.action == "tag":
            print(f"{tag(a.entity, a.ids)} entr(ies) -> compendium entry '{a.entity}'")
        elif a.action == "land":
            return land(gk.ROOT)
        else:
            hits = find(catalogue(gk.DESIGN), a.words, a.tag, a.kind)
            for r in hits:
                where = r.get("url") or str(gk.media_cache() / r["file"]) if r.get("url") or r.get("file") else ""
                print(f"{r['id']}  [{r['_ledger']}, {WORD.get(r['_kind'], r['_kind'])}, {r.get('state')}] {r['_title']}: {r.get('caption', '')[:160]}"
                      f"\n    {where}  tags: {' '.join(r['_tags'])}")
            print(f"{len(hits)} found")
    except ValueError as e:
        print(f"Not done: {e}")
        return 1
    return 0
