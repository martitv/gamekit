"""gk release --rough: what a player sees in the game that is still rough: plain boxes, balls and tubes, and bodies or Items without a model or picture.

Two ways to find them. tools/release/rough.gd opens every scene of the folders that kit.json names (`rough`: a kind and its folders under game/, e.g.
{"level": ["scenes/levels"], "item": ["scenes/items"], "body": ["scenes/actors"]}) and looks for plain shapes in one colour. What code only makes when
something happens (a shot, an effect) is in none of those: that is found in the scripts, without any setting.
Not seen: a plain shape in a MultiMesh or a particle of a scene, and a new one in a script that rough.json already excuses as a whole. Those take
eyes: stills of the real level (coordinator skill, Report).
tools/release/rough.json is the one place that says of a thing what it is, which ticket mends it, or why it is meant to be plain.
"""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import kit
import turns

HERE = Path(__file__).resolve().parent
KNOWN = HERE / "release/rough.json"
SOLID = re.compile(r"\b(Box|Capsule|Sphere|Cylinder|Prism|Torus)Mesh\.new")
OTHER_PAINT = re.compile(r"StandardMaterial3D\.new|\.tres\"")
SOLID_SCENE = re.compile(r'type="(Box|Capsule|Sphere|Cylinder|Prism|Torus)Mesh"')
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
SECONDS = 300
FLAWS = {"play": "landed, not judged", "blocked": "blocked", "in-progress": "being built"}
IN_CODE = "code"


@dataclass
class Thing:
    """One line of the list. `key`: how rough.json names it."""
    key: str
    kind: str
    wrong: str
    places: list[str] = field(default_factory=list)


def key_of(name: str) -> str:
    return CAMEL.sub("_", name).lower()


def seen(log: str) -> list[Thing]:
    """What the walk through the game told. The same thing in several places is one Thing."""
    found: dict[str, Thing] = {}
    for row in (json.loads(line[9:]) for line in log.splitlines() if line.startswith("GK_ROUGH {")):
        key = key_of(row["name"]) if row["kind"] == "level" else row["scene"]
        wrong = "plain shapes"
        thing = found.setdefault(key, Thing(key, row["kind"], wrong))
        if wrong not in thing.wrong:
            thing.wrong += f", {wrong}"
        if "at" in row:
            place = f"{row['scene']} {row['at'][0]:g},{row['at'][1]:g}"
            if place not in thing.places:
                thing.places.append(place)
    return list(found.values())


def in_code(game: Path) -> list[Thing]:
    """Scripts and effects that make solid shapes themselves. One that only gives its shape to a shader is none: the shader draws there."""
    out = []
    for file in sorted((game / "scripts").rglob("*.gd")):
        text = file.read_text(encoding="utf-8")
        shader_only = "ShaderMaterial.new()" in text and not OTHER_PAINT.search(text)
        if SOLID.search(text) and not shader_only:
            out.append(Thing(file.relative_to(game).as_posix(), "code", "plain shapes"))
    for file in sorted((game / "assets").rglob("*.tscn")):
        if SOLID_SCENE.search(file.read_text(encoding="utf-8")):
            out.append(Thing(file.relative_to(game).as_posix(), "code", "plain shapes"))
    return out


def rough(things: list[Thing], known: dict[str, dict]) -> list[Thing]:
    """Without what is meant to be plain. Two that are the same thing by another name (`same_as`) are one."""
    out: dict[str, Thing] = {}
    for thing in things:
        says = known.get(thing.key, {})
        if "meant" in says:
            continue
        key = says.get("same_as", thing.key)
        if key in out:
            out[key].places += [p for p in thing.places if p not in out[key].places]
        else:
            out[key] = Thing(key, thing.kind, thing.wrong, list(thing.places))
    return list(out.values())


def lines(things: list[Thing], known: dict[str, dict], still_open: set[int] | None) -> list[str]:
    """The list as it is read. `still_open`: numbers of all open tickets. None: GitHub did not answer."""
    out: list[str] = []
    for kind in sorted({t.kind for t in things}, key=lambda k: (k == IN_CODE, k != "level", k)):
        of_kind = [t for t in things if t.kind == kind]
        out.append("ONLY WHEN IT HAPPENS (made in code)" if kind == IN_CODE else kind.upper())
        for thing in of_kind:
            says = known.get(thing.key, {})
            ticket = says.get("ticket")
            state = "NO TICKET" if ticket is None else f"#{ticket}" + ("" if still_open is None or ticket in still_open else " IS CLOSED, and it is still rough")
            where = f"  at {'; '.join(thing.places[:4])}{' ...' if len(thing.places) > 4 else ''}" if thing.places else ""
            out.append(f"  {says.get('is', thing.key.replace('_', ' '))}: {thing.wrong}  {state}{where}")
    return out


def flaws(issues: list[dict]) -> list[str]:
    """Open tickets for this release that are landed but not judged, blocked or being built. Work on tools is in no release."""
    out = []
    for issue in issues:
        labels = {label["name"] for label in issue["labels"]}
        if labels & {"P0", "P1"} and labels & set(FLAWS) and "area:tooling" not in labels:
            out.append(f"  #{issue['number']} {', '.join(FLAWS[l] for l in FLAWS if l in labels)}: {issue['title']}")
    return out


def open_issues(root: Path) -> list[dict] | None:
    r = subprocess.run(["gh", "issue", "list", "--state", "open", "--limit", "1000", "--json", "number,title,labels"], cwd=root, capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else None


def show(gk, shared: Path) -> list[Thing]:
    """Prints the whole list. `gk`: a release.Gk. `shared`: .gk of the main checkout. Exits when the walk did not get to its end: half a list is none."""
    with turns.turn(shared, lambda line: print(line, flush=True)):
        folders = [f"{kind}=res://{folder}" for kind, some in kit.load(gk.root)["rough"].items() for folder in some]
        log, errors = gk.run_godot(["-s", str(HERE / "release/rough.gd"), "--", *folders], "rough", timeout=SECONDS)
    text = log.read_text(encoding="utf-8", errors="replace")
    if "GK_ROUGH_DONE" not in text:
        raise SystemExit("\n".join([f"FAIL the walk through the game went wrong, no list. log: {log}"] + [f"  {e[:300]}" for e in errors[:10]]))
    early = [e for e in errors if e in text.split("GK_ROUGH_DONE")[0]]  # what Godot says of its own objects as it quits is none
    if early:
        print("\n".join([f"note: errors on the way, the list may be too short. log: {log}"] + [f"  {e[:300]}" for e in early[:10]]))
    known = json.loads(KNOWN.read_text(encoding="utf-8"))
    things = rough(seen(text) + in_code(gk.game), known)
    issues = open_issues(gk.root)
    print(f"STILL ROUGH: {len(things)}" + (" (what is meant to be plain has its reason in tools/release/rough.json)" if things else ""))
    print("\n".join(lines(things, known, None if issues is None else {i["number"] for i in issues})))
    if issues is None:
        print("GitHub did not answer: tickets not checked")
    elif told := flaws(issues):
        print(f"\nTICKETS OF THIS RELEASE NOT DONE: {len(told)} (P0 and P1; they stop no build)")
        print("\n".join(told))
    return things
