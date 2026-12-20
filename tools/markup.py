"""Find what a person drew on an image: diff a marked copy against the original.

Used by `gk markup`. Writes crop-<n>.png (marked), crop-<n>-clean.png (original) and
overview.png (marked, numbered boxes) next to the marked file.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

CELL = 8          # grid cell size in px; strokes closer than ~2 cells merge into one region
THRESHOLD = 48    # per-channel difference that counts as a mark
MIN_PIXELS = 30   # changed pixels a region needs (drops compression noise)
PAD = 32          # px added around each region before cropping


def _regions(mask: Image.Image) -> list[tuple[int, int, int, int, int]]:
    """Connected changed regions as (x0, y0, x1, y1, pixel count), on a coarse grid."""
    w, h = mask.size
    gw, gh = (w + CELL - 1) // CELL, (h + CELL - 1) // CELL
    small = mask.resize((gw, gh), Image.BOX)  # mean per cell
    sp = small.load()
    count = [[round(sp[x, y] / 255 * CELL * CELL) for x in range(gw)] for y in range(gh)]
    seen = [[False] * gw for _ in range(gh)]
    out = []
    for gy in range(gh):
        for gx in range(gw):
            if not count[gy][gx] or seen[gy][gx]:
                continue
            q = deque([(gx, gy)])
            seen[gy][gx] = True
            x0, y0, x1, y1, n = gx, gy, gx, gy, 0
            while q:
                cx, cy = q.popleft()
                n += count[cy][cx]
                x0, y0, x1, y1 = min(x0, cx), min(y0, cy), max(x1, cx), max(y1, cy)
                for nx in range(cx - 2, cx + 3):       # 2-cell reach bridges gaps in a stroke
                    for ny in range(cy - 2, cy + 3):
                        if 0 <= nx < gw and 0 <= ny < gh and count[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            q.append((nx, ny))
            if n >= MIN_PIXELS:
                out.append((x0 * CELL, y0 * CELL, min(w, (x1 + 1) * CELL), min(h, (y1 + 1) * CELL), n))
    return out


def _pad_merge(boxes: list[tuple[int, int, int, int]], w: int, h: int) -> list[tuple[int, int, int, int]]:
    boxes = [(max(0, a - PAD), max(0, b - PAD), min(w, c + PAD), min(h, d + PAD)) for a, b, c, d in boxes]
    merged = True
    while merged:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    boxes[i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    del boxes[j]
                    merged = True
                    break
            if merged:
                break
    return sorted(boxes, key=lambda r: (r[1] // 64, r[0]))  # reading order


def diff(original: Path, marked: Path, out: Path) -> list[dict]:
    """Write crops and an overview into `out`. Returns one dict per region."""
    a = Image.open(original).convert("RGB")
    b = Image.open(marked).convert("RGB")
    if b.size != a.size:
        b = b.resize(a.size, Image.LANCZOS)
    d = ImageChops.difference(a, b).split()
    mask = ImageChops.lighter(ImageChops.lighter(d[0], d[1]), d[2]).point(lambda v: 255 if v >= THRESHOLD else 0)
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("crop-*.png")) + [out / "overview.png"]:
        old.unlink(missing_ok=True)
    boxes = _pad_merge([r[:4] for r in _regions(mask)], *a.size)
    regions = []
    over = b.copy()
    draw = ImageDraw.Draw(over)
    try:
        font = ImageFont.load_default(size=max(18, a.size[1] // 30))
    except TypeError:
        font = ImageFont.load_default()
    for i, (x0, y0, x1, y1) in enumerate(boxes, 1):
        b.crop((x0, y0, x1, y1)).save(out / f"crop-{i}.png")
        a.crop((x0, y0, x1, y1)).save(out / f"crop-{i}-clean.png")
        draw.rectangle((x0, y0, x1 - 1, y1 - 1), outline=(255, 0, 255), width=max(3, a.size[0] // 300))
        draw.text((x0 + 6, y0 + 4), str(i), fill=(255, 0, 255), font=font, stroke_width=3, stroke_fill=(0, 0, 0))
        regions.append({"n": i, "box": [x0, y0, x1 - x0, y1 - y0], "crop": out / f"crop-{i}.png",
                        "clean": out / f"crop-{i}-clean.png"})
    over.save(out / "overview.png")
    return regions
