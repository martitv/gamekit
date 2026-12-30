"""gk cost: what the paid jobs in the receipts cost, per week, model and ticket. Reads files only, asks nobody anything.

A receipt is a folder with `job.json` and mostly `result.json`, in `.gk` of the main checkout and of every worktree. Receipts hold signed
links and prompts: only endpoints, folder names, counts and dollars are printed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

LOOKED_UP = "2026-12-30"  # the price sentence on https://fal.ai/models/<endpoint>
KINDS = {"picture": "pictures", "voice": "voices", "sound": "sounds", "model": "3D models", "video": "video", "other": "other"}


@dataclass
class Job:
    endpoint: str
    given: dict
    result: dict | None
    at: dt.datetime
    ticket: str

    @property
    def pictures(self) -> int:
        made = (self.result or {}).get("images")
        return len(made) if isinstance(made, list) and made else int(self.given.get("num_images") or 1)

    def seconds(self, field: str = "duration") -> float | None:
        value = self.given.get(field)
        return float(value) if value else None

    def characters(self) -> int:
        return len(self.given.get("text") or (self.result or {}).get("text") or "")

    def large(self) -> bool:
        """More than 1K: the comparison jobs give a size in pixels instead of a resolution."""
        size = self.given.get("image_size")
        return isinstance(size, dict) and size.get("width", 0) * size.get("height", 0) > 2_601_123

    def inputs(self) -> int:
        return len(self.given.get("image_urls") or [])


Price = Callable[[Job], "float | None"]


def per_picture(**by_resolution: float) -> Price:
    """k1=0.03 is the price at 1K, which also stands for a job that names no resolution."""
    def price(j: Job) -> float | None:
        resolution = str(j.given.get("resolution") or "1K").upper()
        each = by_resolution.get("k" + resolution.removesuffix("K").replace(".", "_"))
        return None if each is None else each * j.pictures
    return price


def per_second(rate: float, field: str = "duration", samples: bool = False) -> Price:
    def price(j: Job) -> float | None:
        length = j.seconds(field)
        return None if length is None else rate * length * (int(j.given.get("num_samples") or 1) if samples else 1)
    return price


def tripo(j: Job) -> float:
    each = 0.20 if j.given.get("texture") is False else 0.40 if j.given.get("texture_quality") == "detailed" else 0.30
    return each + (0.20 if j.given.get("geometry_quality") == "detailed" else 0) + (0.05 if j.given.get("quad") else 0)


def kling_v3(j: Job) -> float:
    return (j.seconds() or 5) * (0.084 if j.given.get("generate_audio") is False else 0.126)


# Endpoint: kind, price of one job in dollars (None: the receipt does not say how long it was).
PRICES: dict[str, tuple[str, Price]] = {
    "fal-ai/nano-banana-pro/edit": ("picture", per_picture(k1=0.15, k2=0.15, k4=0.30)),
    "google/nano-banana-3/edit": ("picture", per_picture(k1=0.055, k2=0.075)),  # by token; `usage.cost` goes first
    "google/nano-banana-lite/edit": ("picture", per_picture(k1=0.042)),  # by token; 1120 tokens for a picture
    "fal-ai/nano-banana-2/edit": ("picture", per_picture(k1=0.08, k2=0.12, k4=0.16)),
    "fal-ai/nano-banana/edit": ("picture", per_picture(k1=0.0398)),
    "blackforestlabs/flux-3.1/edit-image": ("picture", per_picture(k1=0.03, k2=0.06, k4=0.28)),
    "blackforestlabs/flux-3/klein/edit-image": ("picture", lambda j: (0.014 if j.large() else 0.011) * j.pictures),
    "fal-ai/kling-image/o3/image-to-image": ("picture", per_picture(k1=0.028, k2=0.028, k4=0.056)),
    "alibaba/qwen-image-3.5/edit": ("picture", lambda j: 0.008 * j.inputs() + (0.024 if j.large() else 0.012) * j.pictures),
    "bytedance/seedream/v5.5/edit": ("picture", lambda j: (0.012 * j.inputs() + (0.0525 if j.large() else 0.03)) * j.pictures),
    "fal-ai/elevenlabs/tts/eleven-v3": ("voice", lambda j: j.characters() / 1000 * 0.10),
    "fal-ai/elevenlabs/text-to-voice/design/eleven-v3": (
        "voice", lambda j: len((j.result or {}).get("text") or j.given.get("text") or "") / 1000 * 0.10 * len((j.result or {}).get("previews") or [1])),
    "fal-ai/elevenlabs/voice-changer": ("voice", lambda j: None),  # 0.30 a minute
    "fal-ai/elevenlabs/sound-effects/v3": ("sound", per_second(0.002, "duration_seconds")),
    "fal-ai/elevenlabs/sound-effects/v2": ("sound", per_second(0.002, "duration_seconds")),
    "mirelo-ai/sfx2.1/video-to-audio/mono": ("sound", per_second(0.015, samples=True)),
    "mirelo-ai/sfx2.1/text-to-audio/mono": ("sound", per_second(0.015, samples=True)),
    "sonilo/v1.1/text-to-sound-effects": ("sound", per_second(0.0018, samples=True)),
    "tripo3d/h3.1/multiview-to-3d": ("model", tripo),
    "tripo3d/h3.1/image-to-3d": ("model", tripo),
    "fal-ai/trellis-2": ("model", lambda j: {"512": 0.25, "1536": 0.35}.get(str(j.given.get("resolution")), 0.30)),
    "fal-ai/kling-video/v3/standard/image-to-video": ("video", kling_v3),
    "fal-ai/kling-video/v2.5-turbo/pro/image-to-video": ("video", lambda j: 0.35 + 0.07 * max(0, (j.seconds() or 5) - 5)),
    "fal-ai/audio-understanding": ("other", lambda j: None),  # 0.01 per 5 seconds heard
}
# Jobs through Tripo's own API: the receipt has neither a price nor a date.
TRIPO_PICTURE, TRIPO_MODEL = "Tripo's own API, pictures", "Tripo's own API, 3D models"


def kind_of(endpoint: str) -> str:
    if endpoint in (TRIPO_PICTURE, TRIPO_MODEL):
        return "picture" if endpoint == TRIPO_PICTURE else "model"
    return PRICES[endpoint][0] if endpoint in PRICES else "other"


def dollars(job: Job) -> tuple[float | None, bool]:
    """What it cost, and whether that is from the bill (`usage.cost`) and not from the price list."""
    usage = (job.result or {}).get("usage")
    if isinstance(usage, dict) and isinstance(usage.get("cost"), (int, float)):
        return float(usage["cost"]), True
    return (PRICES[job.endpoint][1](job) if job.endpoint in PRICES else None), False


def ticket_of(folder: Path, work: Path) -> str:
    """`#12` from the innermost folder that names a ticket, the checkout last; else the group the job lies in."""
    inside = [p for p in folder.relative_to(work).parts if p not in ("jobs", "job", "fal", "kept", "voices")]
    for part in [*reversed(inside), work.parent.name]:
        # "12-hero", "714", "art-116-town", "snd209d"; not "tree-v3", "design-a-424" (a seed) or an id with digits in it.
        found = re.match(r"(\d{2,4})(?:-|$)|art-(\d{2,4})(?:-|$)|[a-z]+(\d{3})[a-z]?$", part)
        if found:
            return "#" + next(filter(None, found.groups()))
    return "no ticket: " + (re.split(r"[-_]", inside[0])[0] if inside else "?")


def receipts(work: Path) -> list[Path]:
    """Every folder below `.gk` with a job.json. Side by side: captures make these folders large."""
    def walk(top: Path) -> list[Path]:
        return [Path(at) for at, _, files in os.walk(top) if "job.json" in files]
    if not work.is_dir():
        return []
    tops = [Path(e.path) for e in os.scandir(work) if e.is_dir(follow_symlinks=False)]
    with ThreadPoolExecutor(8) as pool:
        return sorted(f for found in pool.map(walk, tops) for f in found)


@dataclass
class Count:
    jobs: list[Job]
    unfinished: list[Job]
    unreadable: list[str]
    copies: int


def read(works: Iterable[Path]) -> Count:
    count = Count([], [], [], 0)
    found: dict[str, tuple[Job, bool]] = {}
    for work in works:
        for folder in receipts(work):
            try:
                raw = json.loads((folder / "job.json").read_text(encoding="utf-8"))
                saved = folder / "result.json"
                result = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else None
                own = "endpoint_id" not in raw
                stamp = raw.get("created_at")
                at = dt.datetime.fromisoformat(stamp) if stamp else dt.datetime.fromtimestamp((folder / "job.json").stat().st_mtime, dt.timezone.utc)
                tripo_own = TRIPO_PICTURE if own and "banana" in str(raw["request"].get("model")) else TRIPO_MODEL
                job = Job(tripo_own if own else raw["endpoint_id"], raw.get("input") or {}, result if isinstance(result, dict) else None,
                          at.astimezone(), ticket_of(folder, work))
                failed = bool(job.result and (job.result.get("error") or job.result.get("error_type")))
                done = own or (result is not None and not failed)
                key = raw.get("request_id") or raw.get("task_id") or str(folder)
            except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
                count.unreadable.append(f"{folder} ({type(error).__name__})")
                continue
            if key in found:
                count.copies += 1
                if found[key][1] or not done:
                    continue
            found[key] = (job, done)
    for job, done in found.values():
        (count.jobs if done else count.unfinished).append(job)
    return count


def week_of(job: Job) -> str:
    day = job.at.date()
    return (day - dt.timedelta(days=day.weekday())).isoformat()


def total(jobs: list[Job]) -> float:
    return sum(dollars(j)[0] or 0 for j in jobs)


def without_price(jobs: list[Job]) -> str:
    unknown = sum(dollars(j)[0] is None for j in jobs)
    return f" ({unknown} jobs without a price)" if unknown else ""


def table(jobs: list[Job], name: Callable[[Job], str], by_name: bool = False) -> list[str]:
    groups: dict[str, list[Job]] = defaultdict(list)
    for job in jobs:
        groups[name(job)].append(job)
    rows = [(total(g), sum(j.pictures for j in g), n + without_price(g)) for n, g in groups.items()]
    rows.sort(key=(lambda r: r[2]) if by_name else (lambda r: (-r[0], r[2])))
    return [f"  {money:8.2f}  {pictures:4d}  {n}" for money, pictures, n in rows]


def report(count: Count) -> str:
    pictures = [j for j in count.jobs if kind_of(j.endpoint) == "picture"]
    billed = sum(dollars(j)[1] for j in pictures)
    out = [f"Pictures: {sum(j.pictures for j in pictures)} in {len(pictures)} jobs, {total(pictures):.2f} dollars{without_price(pictures)}"]
    for title, name, by_name in (("week from Monday", week_of, True), ("model", lambda j: j.endpoint, False), ("ticket", lambda j: j.ticket, False)):
        out += ["", f"   dollars  pics  {title}", *table(pictures, name, by_name)]
    out += ["", "The rest, per week from Monday"]
    for kind, label in KINDS.items():
        rest = [j for j in count.jobs if kind_of(j.endpoint) == kind]
        if kind == "picture" or not rest:
            continue
        weeks: dict[str, float] = defaultdict(float)
        for j in rest:
            weeks[week_of(j)] += dollars(j)[0] or 0
        out.append(f"  {sum(weeks.values()):8.2f}  {label}, {len(rest)} jobs{without_price(rest)} ({', '.join(f'{w}: {m:.2f}' for w, m in sorted(weeks.items()))})")
    out += ["", f"All together {total(count.jobs):.2f} dollars. {billed} picture jobs from the bill (`usage.cost`), "
            f"the rest from the list prices of {LOOKED_UP}.", "", "Not in these sums:"]
    unpriced: dict[str, int] = defaultdict(int)
    for j in count.jobs:
        if dollars(j)[0] is None:
            unpriced[j.endpoint] += 1
    for endpoint, n in sorted(unpriced.items()):
        why = ("no price and no date in the receipt; its week is the date of the file" if endpoint in (TRIPO_PICTURE, TRIPO_MODEL)
               else "the receipt lacks what the price depends on" if endpoint in PRICES else "not in the price list, tools/cost.py")
        out.append(f"  - {n} jobs of {endpoint}: {why}")
    if count.unfinished:
        out.append(f"  - {len(count.unfinished)} jobs without a saved result (refused, failed or never fetched): at most {total(count.unfinished):.2f} dollars")
    out += [f"  - unreadable: {line}" for line in count.unreadable]
    out += ["  - receipts that went with a removed folder, jobs of other computers, jobs whose receipt was never saved",
            f"  ({count.copies} copies of the same job counted once)"]
    return "\n".join(out)


def main(argv: list[str], checkouts: list[Path]) -> int:
    argparse.ArgumentParser(prog="gk cost", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    print(report(read(c / ".gk" for c in checkouts)))
    return 0
