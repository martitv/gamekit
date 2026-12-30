"""What needs the director, what is being built and what comes next: the Now page, and `gk gdd now` as text for a session.

Nobody keeps this list. It is worked out from issue labels, the reference ledgers and the open questions in the sections.
Who decides what: `design/direction.md`.
"""
from __future__ import annotations

import re

PLAY = {"play", "needs-playtest"}  # the second is the old name
# wayfinder:*: labels of an older kit, still on the issues of games made with it.
NOT_WORK = {"spec", "wayfinder:map", "wayfinder:grilling", "blocked", "in-progress", "director", *PLAY}


def labels(issue: dict) -> set[str]:
    return {l["name"] for l in issue.get("labels") or []}


def priority(issue: dict) -> str:
    return next((p for p in ("P0", "P1", "P2", "P3") if p in labels(issue)), "P9")


def sort_takes(refs: list[dict]) -> dict[str, list[dict]]:
    """Takes without a final verdict. `settled`: one of the same kind was accepted later, so nothing waits for this one. `past`: it belongs to its page's History."""
    out: dict[str, list[dict]] = {"new": [], "liked": [], "settled": [], "past": []}
    for r in refs:
        if r["state"] not in ("candidate", "selected"):
            continue
        if r.get("_past"):
            out["past"].append(r)
            continue
        kind = r.get("kind", "image")
        later = any(a["state"] == "accepted" and a.get("kind", "image") == kind and a.get("decided_at", "") > r.get("at", "") for a in refs)
        out["settled" if later else "liked" if r["state"] == "selected" else "new"].append(r)
    for rows in out.values():
        rows.sort(key=lambda r: r.get("at", ""), reverse=True)
    return out


def questions(body: str) -> list[str]:
    """The bullets under `## Open questions`, wrapped lines joined."""
    m = re.search(r"^## Open questions\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    found = re.split(r"^- ", m[1], flags=re.M)[1:] if m else []
    return [text for q in found if (text := " ".join(q.split()))]


def how_to_try(texts: list[str]) -> list[str]:
    """The commands to play it of the newest text that has any, so that they can be pasted as they are."""
    for text in reversed(texts):
        if runs := re.findall(r"`(?:uv run tools/gk\.py|gk) ((?:run|playtest)\b[^`]*)`", text):
            return [f"uv run tools/gk.py playtest{r.removeprefix('run').removeprefix('playtest')}" for r in dict.fromkeys(runs)]  # that has F11 and F12
    return []


def covered(pulls: list[dict]) -> set[int]:
    """Issues an open pull request takes care of: `(#12, #14-#16)` in its title, `Closes #12` in its text."""
    out: set[int] = set()
    for p in pulls:
        for a, b in re.findall(r"#(\d+)(?:\s*-\s*#(\d+))?", p["title"]):
            out |= set(range(int(a), int(b or a) + 1))
        out |= {int(n) for n in re.findall(r"(?:closes|fixes|resolves)\s+#(\d+)", p.get("body") or "", re.I)}
    return out


def gather(data: dict) -> dict[str, list]:
    todo = sorted((i for i in data["issues"] if i["state"] == "OPEN"), key=lambda i: (priority(i), -i["number"]))
    said = {p["number"]: [c.get("body", "") for c in p.get("comments") or []] for p in data["playtests"]}
    done = covered(data["open_pulls"])
    waiting = [{"entity": e, "takes": t["new"]} for e in data["entities"] if (t := sort_takes(e["refs"]))["new"]]

    # sounds never wait on the page: the director says what they think of one in a playtest
    seen = [{"entity": w["entity"], "takes": [r for r in w["takes"] if r.get("kind") != "audio"]} for w in waiting]
    pick = sorted((w for w in seen if w["takes"]), key=lambda w: w["takes"][0].get("at", ""), reverse=True)

    return {
        "play": [{"issue": i, "run": how_to_try([i.get("body") or "", *said.get(i["number"], [])])}
                 for i in todo if PLAY & labels(i)],
        "decide": [i for i in todo if "director" in labels(i)],
        "settle": [i for i in todo if "wayfinder:grilling" in labels(i) and not labels(i) & {"director", "in-progress"}],
        "pick": pick,
        "asked": [{"section": s, "question": q} for s in data["sections"] for q in questions(s["body"])],
        "building": [i for i in todo if "in-progress" in labels(i) and not PLAY & labels(i)],
        "pulls": data["open_pulls"],
        "next": [i for i in todo if not labels(i) & NOT_WORK and i["number"] not in done],
        "aimless": [e for e in data["entities"] if not any(r["state"] == "accepted" for r in e["refs"])],
    }


def as_text(now: dict[str, list]) -> str:
    def line(i: dict) -> str:
        return f'  #{i["number"]} {priority(i)} {i["title"]}'

    out = ["NEEDS THE DIRECTOR", " Play and judge (gk playtest: all feedback comes in the game):"]
    out += [line(p["issue"]) + (f'  -> {p["run"][0]}' if p["run"] else "  (no `gk playtest` line in the issue: add one)") for p in now["play"]] or ["  nothing"]
    def takes(rows: list[dict]) -> list[str]:
        return [f'  {p["entity"]["title"]}: {len(p["takes"])} without a verdict' for p in rows]

    out += [" Decide:"] + ([line(i) for i in now["decide"]] or ["  nothing"])
    out += ["AI SETTLES (inside the rules, with the reason written down)"]
    out += ([line(i) for i in now["settle"]] + [f'  ({q["section"]["title"]}) {q["question"]}' for q in now["asked"]] + takes(now["pick"])) or ["  nothing"]
    out += ["BEING BUILT"] + ([line(i) for i in now["building"]] + [f'  PR #{p["number"]} {p["title"]}' for p in now["pulls"]] or ["  nothing"])
    out += ["NEXT, FREE TO CLAIM"] + ([line(i) for i in now["next"][:12]] or ["  nothing"])
    out += ["NO ACCEPTED REFERENCE YET (T0 only, or /reference first)", "  " + (", ".join(e["title"] for e in now["aimless"]) or "none")]
    return "\n".join(out)
