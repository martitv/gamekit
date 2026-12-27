"""What needs a person, what is being built and what comes next: the Now page, and `gk gdd now` as text for a session.

Nobody keeps this list. It is worked out from issue labels, the reference ledgers and the open questions in the sections.
"""
from __future__ import annotations

import re

NOT_WORK = {"spec", "wayfinder:map", "wayfinder:grilling", "blocked", "in-progress"}


def labels(issue: dict) -> set[str]:
    return {l["name"] for l in issue.get("labels") or []}


def priority(issue: dict) -> str:
    return next((p for p in ("P0", "P1", "P2", "P3") if p in labels(issue)), "P9")


def sort_takes(refs: list[dict]) -> dict[str, list[dict]]:
    """Takes without a final verdict. `settled`: one of the same kind was accepted later, so nothing waits for this one."""
    out: dict[str, list[dict]] = {"new": [], "liked": [], "settled": []}
    for r in refs:
        if r["state"] not in ("candidate", "selected"):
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
    """The `gk run` commands of the newest text that has any."""
    for text in reversed(texts):
        if runs := re.findall(r"`(gk run [^`]+)`", text):
            return list(dict.fromkeys(runs))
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
    return {
        "play": [{"issue": i, "run": how_to_try([i.get("body") or "", *said.get(i["number"], [])])}
                 for i in todo if "needs-playtest" in labels(i)],
        "pick": sorted(({"entity": e, "takes": t["new"]} for e in data["entities"] if (t := sort_takes(e["refs"]))["new"]),
                       key=lambda p: p["takes"][0].get("at", ""), reverse=True),
        "decide": [i for i in todo if "wayfinder:grilling" in labels(i)],
        "asked": [{"section": s, "question": q} for s in data["sections"] for q in questions(s["body"])],
        "building": [i for i in todo if "in-progress" in labels(i) and "needs-playtest" not in labels(i)],
        "pulls": data["open_pulls"],
        "next": [i for i in todo if not labels(i) & NOT_WORK and i["number"] not in done],
        "aimless": [e for e in data["entities"] if not any(r["state"] == "accepted" for r in e["refs"])],
    }


def as_text(now: dict[str, list]) -> str:
    def line(i: dict) -> str:
        return f'  #{i["number"]} {priority(i)} {i["title"]}'

    out = ["NEEDS A PERSON", " Play and judge:"]
    out += [line(p["issue"]) + (f'  -> {p["run"][0]}' if p["run"] else "  (no `gk run` line in the issue: add one)") for p in now["play"]] or ["  nothing"]
    out += [" Pick a take:"] + ([f'  {p["entity"]["title"]}: {len(p["takes"])} without a verdict' for p in now["pick"]] or ["  nothing"])
    out += [" Decide:"] + ([line(i) for i in now["decide"]] + [f'  ({q["section"]["title"]}) {q["question"]}' for q in now["asked"]] or ["  nothing"])
    out += ["BEING BUILT"] + ([line(i) for i in now["building"]] + [f'  PR #{p["number"]} {p["title"]}' for p in now["pulls"]] or ["  nothing"])
    out += ["NEXT, FREE TO CLAIM"] + ([line(i) for i in now["next"][:12]] or ["  nothing"])
    out += ["NO ACCEPTED REFERENCE YET (T0 only, or /reference first)", "  " + (", ".join(e["title"] for e in now["aimless"]) or "none")]
    return "\n".join(out)
