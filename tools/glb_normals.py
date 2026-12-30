# /// script
# dependencies = ["numpy"]
# ///
"""Give a glb rounded normals, in place, where it has none. Corners that share a spot share a normal, also across a seam in
the painting, so the ink outline does not tear open there. Everything else in the file stays as it is.

    uv run tools/glb_normals.py <file.glb> ...
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

SAME_SPOT = 1e-4  # metres
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}


def rounded(v, f):
    """Each corner counts with its angle, so a flat side cut into many triangles does not weigh more."""
    _, spot = np.unique(np.round(v / SAME_SPOT).astype(np.int64), axis=0, return_inverse=True)
    spot = spot.ravel()
    p = v[f].astype(float)
    out = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    long = np.linalg.norm(out, axis=1)
    good = long > 1e-14
    f, p, out = f[good], p[good], out[good] / long[good, None]
    total = np.zeros((spot.max() + 1, 3))
    for i in range(3):
        a, b = p[:, (i + 1) % 3] - p[:, i], p[:, (i + 2) % 3] - p[:, i]
        cos = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        np.add.at(total, spot[f[:, i]], out * np.arccos(np.clip(cos, -1, 1))[:, None])
    size = np.linalg.norm(total, axis=1, keepdims=True)
    total = np.where(size > 1e-6, total / np.maximum(size, 1e-6), [0.0, 1.0, 0.0])
    return total[spot].astype("<f4")


def add_normals(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    blob = bytearray(data[28 + n:28 + n + struct.unpack_from("<I", data, 20 + n)[0]])

    def read(index, kind, wide):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        assert "byteStride" not in view or view["byteStride"] == np.dtype(kind).itemsize * wide, "interleaved: not supported"
        at = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        return np.frombuffer(bytes(blob), kind, acc["count"] * wide, at).reshape(-1, wide)

    added = 0
    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            if "NORMAL" in part["attributes"]:
                continue
            v = read(part["attributes"]["POSITION"], "<f4", 3)
            f = read(part["indices"], TYPES[doc["accessors"][part["indices"]]["componentType"]], 1).reshape(-1, 3).astype(int)
            normals = rounded(v, f)
            blob += b"\0" * (-len(blob) % 4)
            doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": normals.nbytes, "target": 34962})
            doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": 5126, "count": len(v), "type": "VEC3"})
            part["attributes"]["NORMAL"] = len(doc["accessors"]) - 1
            blob += normals.tobytes()
            added += 1
    if added:
        doc["buffers"][0]["byteLength"] = len(blob)
        head = json.dumps(doc, separators=(",", ":")).encode()
        head += b" " * (-len(head) % 4)
        blob += b"\0" * (-len(blob) % 4)
        Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(blob)) + struct.pack("<I4s", len(head), b"JSON") + head
            + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))
    return added


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(f"{name}: {add_normals(name)} parts given normals")
