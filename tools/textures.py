# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""The pictures of the game, small and with nothing lost that one sees. `gk import` runs this first, on everything, so a new asset gets it by itself:

- A picture that several glbs carry is one file beside them that they all name; a glb with one of its own keeps it inside, and Godot takes it out.
- A roughness and metal map that says the same all over becomes that one number.
- What is painted for a model or a surface (`game/assets/models`, `game/assets/textures`) is stored as WebP at QUALITY, not lossless.
  Not what kit.json names in `lossless` (how a path in game/ begins): numbers for a shader, and pictures where somebody saw a difference.
  Never lossless from a JPG: that is five times the JPG. UI and effects stay lossless: small files, soft edges.

    uv run tools/textures.py            does it, says what it changed
    uv run tools/textures.py --check    only says what is not so yet
    uv run tools/textures.py --looks <folder> <folder>    how far two sets of stills with the same names are apart
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

import kit

GAME = Path(__file__).resolve().parent.parent / "game"
QUALITY = "0.95"
PAINTED = ("assets/models/", "assets/textures/")
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
FLAT_SPREAD, NO_METAL = 25.0, 8.0  # of 255: how much the roughness may differ over the map, how much metal it may have


# ------------------------------------------------------------------- glb

def read_glb(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    magic, _, _, long, kind = struct.unpack_from("<4sIII4s", data)
    if magic != b"glTF" or kind != b"JSON":
        raise ValueError(f"{path}: not a glb")
    at = 20 + long
    return json.loads(data[20:at]), data[at + 8:at + 8 + struct.unpack_from("<I", data, at)[0]] if at < len(data) else b""


def write_glb(path: Path, doc: dict, blob: bytes) -> None:
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    blob += b"\0" * (-len(blob) % 4)
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(text) + len(blob), len(text), b"JSON") + text
                     + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def inside(doc: dict, blob: bytes, image: dict) -> bytes | None:
    """The picture's own file, as it lies in the glb. None: it only names a file."""
    if "bufferView" not in image:
        return None
    view = doc["bufferViews"][image["bufferView"]]
    at = view.get("byteOffset", 0)
    return blob[at:at + view["byteLength"]]


def _keep(items: list, used: set[int]) -> tuple[list, dict[int, int]]:
    order = sorted(used)
    return [items[i] for i in order], {old: new for new, old in enumerate(order)}


def _texture_slots(node: object) -> list[dict]:
    """Every {"index": <texture>} of a material, also those of extensions."""
    out: list[dict] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key.endswith("Texture") and isinstance(value, dict) and "index" in value:
                out.append(value)
            out += _texture_slots(value)
    elif isinstance(node, list):
        for value in node:
            out += _texture_slots(value)
    return out


def _view_users(doc: dict) -> list[dict]:
    """Everything that names a bufferView."""
    out = [x for x in doc.get("accessors", []) + doc.get("images", []) if "bufferView" in x]
    for accessor in doc.get("accessors", []):
        if "sparse" in accessor:
            out += [accessor["sparse"]["indices"], accessor["sparse"]["values"]]
    return out


def tidy(doc: dict, blob: bytes) -> bytes:
    """Takes textures, images and bytes out that nothing names any more. The other bytes stay as they are."""
    slots = _texture_slots(doc.get("materials", []))
    if "textures" in doc:
        doc["textures"], to = _keep(doc["textures"], {s["index"] for s in slots})
        for slot in slots:
            slot["index"] = to[slot["index"]]
        named = [holder for t in doc["textures"] for holder in [t, *t.get("extensions", {}).values()] if "source" in holder]
        doc["images"], to = _keep(doc["images"], {h["source"] for h in named})
        for holder in named:
            holder["source"] = to[holder["source"]]
        for key in ("textures", "images"):
            if not doc[key]:
                del doc[key]
    users = _view_users(doc)
    doc["bufferViews"], to = _keep(doc["bufferViews"], {u["bufferView"] for u in users})
    for user in users:
        user["bufferView"] = to[user["bufferView"]]
    out = bytearray()
    for view in doc["bufferViews"]:
        at = view.get("byteOffset", 0)
        out += b"\0" * (-len(out) % 4)
        view["byteOffset"], piece = len(out), blob[at:at + view["byteLength"]]
        out += piece
    doc["buffers"] = [{"byteLength": len(out)}]
    return bytes(out)


def _can_change(doc: dict) -> bool:
    return len(doc.get("buffers", [])) == 1 and not any("EXT_meshopt_compression" in v.get("extensions", {}) for v in doc.get("bufferViews", []))


def even_out(doc: dict, blob: bytes, folder: Path) -> list[str]:
    """A roughness and metal map with nothing in it -> its one roughness, no metal. Godot reads no shade out of it for these materials."""
    from PIL import Image, ImageStat
    out = []
    for material in doc.get("materials", []):
        paint = material.get("pbrMetallicRoughness", {})
        if "metallicRoughnessTexture" not in paint:
            continue
        image = doc["images"][doc["textures"][paint["metallicRoughnessTexture"]["index"]]["source"]]
        data = inside(doc, blob, image) or (folder / image["uri"]).read_bytes()
        said = ImageStat.Stat(Image.open(io.BytesIO(data)).convert("RGB"))
        if said.mean[2] * paint.get("metallicFactor", 1.0) > NO_METAL or said.stddev[1] > FLAT_SPREAD:
            continue
        shade = material.get("occlusionTexture")
        if shade is not None and shade["index"] == paint["metallicRoughnessTexture"]["index"] and said.mean[0] > 250:
            del material["occlusionTexture"]
        del paint["metallicRoughnessTexture"]
        paint["metallicFactor"] = 0.0
        paint["roughnessFactor"] = round(said.mean[1] / 255 * paint.get("roughnessFactor", 1.0), 3)
        out.append(f"{material.get('name', 'material')}: roughness {paint['roughnessFactor']} for its map")
    return out


# --------------------------------------------------------------- the rules

def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def pictures(game: Path) -> list[Path]:
    return sorted(p for p in (game / "assets").rglob("*") if p.suffix.lower() in PICTURES)


def copies(paths: list[Path], least: int = 0) -> list[list[Path]]:
    """Groups of files with the same bytes. `least`: smaller ones do not count."""
    by_size: dict[int, list[Path]] = defaultdict(list)
    for path in paths:
        by_size[path.stat().st_size].append(path)
    by_sum: dict[str, list[Path]] = defaultdict(list)
    for size, some in by_size.items():
        if len(some) > 1 and size >= least:
            for path in some:
                by_sum[md5(path.read_bytes())].append(path)
    return [sorted(some) for some in by_sum.values() if len(some) > 1]


def _taken_out(path: Path) -> bool:
    """Godot took it out of a glb by itself: its .import says so."""
    note = Path(f"{path}.import")
    return note.exists() and "generator_parameters={" in note.read_text(encoding="utf-8")


def fix_models(game: Path, really: bool) -> list[str]:
    """Models of one folder share: a glb names a file beside it, so that a folder can still be moved."""
    said: list[str] = []
    for folder in sorted({p.parent for p in (game / "assets").rglob("*.glb")}):
        docs = {p: read_glb(p) for p in sorted(folder.glob("*.glb"))}
        changed: dict[Path, bytes] = {}
        for path, (doc, blob) in docs.items():
            if _can_change(doc) and (even := even_out(doc, blob, folder)):
                said += [f"{path.name}: {line}" for line in even]
                blob = changed[path] = tidy(doc, blob)
                docs[path] = doc, blob
        # The same picture in two of them, or in one that lies here as a file of its own.
        carried: dict[str, set[Path]] = defaultdict(set)
        named: set[str] = set()
        for path, (doc, blob) in docs.items():
            for image in doc.get("images", []):
                if (data := inside(doc, blob, image)) is not None:
                    carried[md5(data)].add(path)
                elif not image["uri"].startswith("data:"):
                    named.add(image["uri"])
        files: dict[str, list[Path]] = defaultdict(list)
        for picture in sorted(p for p in folder.iterdir() if p.suffix.lower() in PICTURES):
            files[md5(picture.read_bytes())].append(picture)
        one: dict[str, Path] = {}
        for what, by in carried.items():
            here = files.get(what, [])
            first = next((p for p in here if p.name in named), None) or next((p for p in here if not _taken_out(p)), None)
            if here and (first or len(by) > 1):
                one[what] = first or here[0]
        for path, (doc, blob) in docs.items():
            hits = [(i, one[md5(d)]) for i in doc.get("images", []) if (d := inside(doc, blob, i)) is not None and md5(d) in one]
            if not hits or not _can_change(doc):
                continue
            for image, file in hits:
                said.append(f"{path.name}: {file.name} is a file they share")
                del image["bufferView"]
                image.pop("mimeType", None)
                image["uri"] = file.name
                named.add(file.name)
            changed[path] = tidy(doc, blob)
        # What Godot took out of them before, and nothing names now: a copy, or of a map that is gone.
        still = {md5(d) for p, (doc, blob) in docs.items() for i in doc.get("images", []) if (d := inside(doc, changed.get(p, blob), i)) is not None}
        for what, here in files.items():
            for picture in here:
                if picture.name in named or not _taken_out(picture):
                    continue
                is_copy = any(other != picture and (other.name in named or other < picture) for other in here)
                if is_copy or (what in _gone(changed) and what not in still):
                    said.append(f"{picture.name}: gone, {'a copy' if is_copy else 'no model has it now'}")
                    if really:
                        picture.unlink()
                        Path(f"{picture}.import").unlink()
        if really:
            for path, blob in changed.items():
                write_glb(path, docs[path][0], blob)
    return said


def _gone(changed: dict[Path, bytes]) -> set[str]:
    """The pictures the files on disk still have, of glbs about to be written."""
    out: set[str] = set()
    for path in changed:
        doc, blob = read_glb(path)
        out |= {md5(d) for i in doc.get("images", []) if (d := inside(doc, blob, i)) is not None}
    return out


def fix_settings(game: Path, really: bool) -> list[str]:
    """Only what is still stored lossless: a way of storing that somebody chose stays."""
    said, lossless = [], tuple(kit.load(game.parent)["lossless"])
    for picture in pictures(game):
        name, note = picture.relative_to(game).as_posix(), Path(f"{picture}.import")
        if not name.startswith(PAINTED) or name.startswith(lossless) or not note.exists():
            continue
        text = note.read_text(encoding="utf-8")
        if 'importer="texture"' not in text or "\ncompress/mode=0\n" not in text:
            continue
        # detect_3d: the editor would turn it into something coarser the first time it sees it on a model.
        for key, value in (("compress/mode", "1"), ("compress/lossy_quality", QUALITY), ("detect_3d/compress_to", "0")):
            text = re.sub(rf"^{key}=.*$", f"{key}={value}", text, flags=re.M)
        said.append(f"{name}: WebP {QUALITY}")
        if really:
            note.write_text(text, encoding="utf-8", newline="\n")
    return said


def run(game: Path = GAME, really: bool = True) -> list[str]:
    said = fix_models(game, really) + fix_settings(game, really)
    return said + [f"the same picture: {', '.join(p.relative_to(game).as_posix() for p in some)}" for some in copies(pictures(game))]


def looks(one: Path, other: Path) -> None:
    from PIL import Image, ImageChops
    for path in sorted(other.glob("*.png")):
        with Image.open(one / path.name) as a, Image.open(path) as b:
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        many = ImageChops.lighter(ImageChops.lighter(red, green), blue).histogram()
        total = sum(many)
        print(f"{path.stem:24} mean {sum(i * n for i, n in enumerate(many)) / total:.3f} of 255, more than 8: {sum(many[9:]) / total:.3%}, more than 24: {sum(many[25:]) / total:.3%}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--looks" in sys.argv:
        looks(Path(sys.argv[-2]), Path(sys.argv[-1]))
        sys.exit()
    lines = run(really="--check" not in sys.argv)
    print("\n".join(lines) if lines else "pictures ok")
    sys.exit(1 if lines and "--check" in sys.argv else 0)
