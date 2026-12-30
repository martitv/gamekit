"""Pictures are stored once and small, and nothing else in a model changes. Run: uv run tools/test_textures.py"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.1"]
# ///
import io
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import textures  # noqa: E402

SETTINGS = 'importer="texture"\n{more}\ncompress/mode={mode}\ncompress/lossy_quality=0.7\ndetect_3d/compress_to=1\n'
TAKEN_OUT = 'generator_parameters={\n"md5": "x"\n}'
MESH = bytes(range(36))


def png(*color: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(out, "png")
    return out.getvalue()


SKIN, FLAT = png(200, 90, 40), png(255, 204, 2)


class TexturesTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name)
        self.folder = self.game / "assets/models"
        self.folder.mkdir(parents=True)

    def glb(self, name: str, *images: bytes, rough: int | None = None) -> None:
        """Each picture on a material of its own, before the mesh in the file. `rough`: which of them is the roughness map of the first."""
        blob, views = b"", []
        for data in (*images, MESH):
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
            blob += data + b"\0" * (-len(data) % 4)
        materials = [{"pbrMetallicRoughness": {"baseColorTexture": {"index": i}}} for i in range(len(images)) if i != rough]
        if rough is not None:
            materials[0]["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": rough}
        textures.write_glb(self.folder / name, {
            "asset": {"version": "2.0"}, "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "materials": materials,
            "textures": [{"source": i} for i in range(len(images))], "images": [{"bufferView": i, "mimeType": "image/png", "name": str(i)} for i in range(len(images))],
            "accessors": [{"bufferView": len(images), "componentType": 5126, "count": 3, "type": "VEC3"}]}, blob)

    def picture(self, name: str, data: bytes, mode: int = 0, more: str = "") -> Path:
        path = self.game / "assets" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        Path(f"{path}.import").write_text(SETTINGS.format(mode=mode, more=more))
        return path

    def mesh_of(self, name: str) -> bytes:
        doc, blob = textures.read_glb(self.folder / name)
        return textures.inside(doc, blob, doc["accessors"][0])

    def test_two_models_name_one_file(self) -> None:
        for name in ("shut", "open"):
            self.glb(f"{name}.glb", SKIN)
            self.picture(f"models/{name}_0.png", SKIN, more=TAKEN_OUT)
        textures.run(self.game)
        for name in ("shut.glb", "open.glb"):
            self.assertEqual(textures.read_glb(self.folder / name)[0]["images"], [{"name": "0", "uri": "open_0.png"}])
            self.assertEqual(self.mesh_of(name), MESH)
        self.assertEqual([p.name for p in textures.pictures(self.game)], ["open_0.png"])
        self.assertEqual(textures.run(self.game), [])

    def test_one_that_comes_later_joins_them(self) -> None:
        self.test_two_models_name_one_file()
        self.glb("ajar.glb", SKIN)
        self.picture("models/ajar_0.png", SKIN, more=TAKEN_OUT)
        textures.run(self.game)
        self.assertEqual(textures.read_glb(self.folder / "ajar.glb")[0]["images"][0]["uri"], "open_0.png")
        self.assertEqual([p.name for p in textures.pictures(self.game)], ["open_0.png"])

    def test_a_picture_of_its_own_stays_inside(self) -> None:
        self.glb("bus.glb", SKIN)
        self.picture("models/bus_0.png", SKIN, more=TAKEN_OUT)
        before = (self.folder / "bus.glb").read_bytes()
        textures.run(self.game)
        self.assertEqual((self.folder / "bus.glb").read_bytes(), before)
        self.assertTrue((self.folder / "bus_0.png").exists())

    def test_a_flat_roughness_map_is_a_number(self) -> None:
        self.glb("doc.glb", SKIN, FLAT, rough=1)
        self.picture("models/doc_0.png", SKIN, more=TAKEN_OUT)
        self.picture("models/doc_1.png", FLAT, more=TAKEN_OUT)
        textures.run(self.game)
        doc, _ = textures.read_glb(self.folder / "doc.glb")
        self.assertEqual(doc["materials"], [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 0.8}}])
        self.assertEqual((len(doc["images"]), self.mesh_of("doc.glb")), (1, MESH))
        self.assertEqual([p.name for p in textures.pictures(self.game)], ["doc_0.png"])

    def test_a_map_with_metal_in_it_stays(self) -> None:
        self.glb("lid.glb", SKIN, png(255, 204, 200), rough=1)
        textures.run(self.game)
        self.assertEqual(len(textures.read_glb(self.folder / "lid.glb")[0]["images"]), 2)

    def test_only_painted_ones_nobody_chose_for_are_made_smaller(self) -> None:
        paint, icon, chosen = self.picture("models/rat.png", SKIN), self.picture("ui/fist.png", FLAT), self.picture("models/rock.png", png(1, 2, 3), mode=2)
        numbers = self.picture("models/data/numbers.png", png(9, 9, 9))
        (self.game.parent / "kit.json").write_text('{"lossless": ["assets/models/data/"]}', encoding="utf-8")
        textures.run(self.game)
        said = {p.name: Path(f"{p}.import").read_text() for p in (paint, icon, chosen, numbers)}
        self.assertIn("compress/mode=1\ncompress/lossy_quality=0.95\ndetect_3d/compress_to=0", said["rat.png"])
        for name, mode in (("fist.png", 0), ("rock.png", 2), ("numbers.png", 0)):
            self.assertEqual(said[name], SETTINGS.format(mode=mode, more=""))

    def test_the_game_has_it_done(self) -> None:
        self.assertEqual(textures.run(really=False), [], "run gk import and commit what it changed")


if __name__ == "__main__":
    unittest.main()
