"""Put new animation clips into a finished glb without touching its mesh, skin and paint."""
import json
import struct

import numpy as np


def read_glb(path):
    data = open(path, "rb").read()
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + n]), bytearray(data[28 + n:])


def splice(finished, fresh, out):
    """The animations of `fresh` into `finished`, by the names of clips and bones."""
    (g, blob), (new, more) = read_glb(finished), read_glb(fresh)
    bone = {q["name"]: i for i, q in enumerate(g["nodes"])}
    for q in new["nodes"]:  # the same skeleton, or the clips would twist it
        old = g["nodes"][bone[q["name"]]]
        for key, rest in (("translation", (0, 0, 0)), ("rotation", (0, 0, 0, 1))):
            assert np.allclose(q.get(key, rest), old.get(key, rest), atol=1e-3), (q["name"], key)
    copied = {}

    def copy(i):
        if i not in copied:
            a = dict(new["accessors"][i])
            view = dict(new["bufferViews"][a["bufferView"]])
            start = view.get("byteOffset", 0)
            blob.extend(b"\0" * (-len(blob) % 4))
            g["bufferViews"].append({**view, "buffer": 0, "byteOffset": len(blob)})
            blob.extend(more[start:start + view["byteLength"]])
            a["bufferView"] = len(g["bufferViews"]) - 1
            g["accessors"].append(a)
            copied[i] = len(g["accessors"]) - 1
        return copied[i]

    for clip in new["animations"]:
        for c in clip["channels"]:
            c["target"]["node"] = bone[new["nodes"][c["target"]["node"]]["name"]]
        for c in clip["samplers"]:
            c["input"], c["output"] = copy(c["input"]), copy(c["output"])
        g["animations"] = [q for q in g.get("animations", []) if q["name"] != clip["name"]] + [clip]
    blob.extend(b"\0" * (-len(blob) % 4))
    g["buffers"][0]["byteLength"] = len(blob)
    text = json.dumps(g, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(out, "wb") as f:
        f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(blob), len(text), 0x4E4F534A) + text)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + blob)
