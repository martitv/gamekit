"""The Library takes only what it should, from whom it should, and shows what is worth seeing. Run: uv run tools/test_library.py"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown>=3.5", "pillow>=10.1"]
# ///
import http.client
import json
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from functools import partial
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import gdd_library as lib  # noqa: E402
import gdd_serve  # noqa: E402
import gdd_site  # noqa: E402
import gk  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 40
JPG = b"\xff\xd8\xff\xe0" + b"\0" * 40


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.design, self.cache = self.root / "design", self.root / "design" / "media"
        (self.design / "refs").mkdir(parents=True)
        (self.design / "compendium").mkdir()
        (self.design / "compendium" / "rat.md").write_text("---\ntitle: Rat\ngroup: Enemies\n---\nVermin.\n", encoding="utf-8")
        self.cache.mkdir()
        fakes = {"ROOT": self.root, "DESIGN": self.design, "WORK": self.root / ".gk", "media_cache": lambda: self.cache,
                 "main_checkout": lambda: self.root, "who": lambda: "director-1"}
        for name, fake in fakes.items():
            self.addCleanup(setattr, gk, name, getattr(gk, name))
            setattr(gk, name, fake)
        # the real ledgers are never touched: every path above is in the temporary folder
        self.assertNotIn(Path(__file__).resolve().parent.parent, self.root.parents)

    def file(self, name: str, data: bytes) -> str:
        p = self.root / "in" / name
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(data)
        return str(p)

    def rows(self) -> dict:
        return gk.read_jsonl(lib.ledger(self.design), "id")


class AddTest(Base):
    def test_a_picture_goes_into_the_media_and_the_ledger(self) -> None:
        row = lib.add(self.file("Rat Sketch.png", PNG), "the hunch reads at any size", tags="rat, Silhouette", entity="rat")
        self.assertEqual((row["kind"], row["state"], row["added"], row["tags"], row["entity"]), ("image", "candidate", "ai", ["rat", "silhouette"], "rat"))
        self.assertTrue(row["file"].startswith("refs/library/rat-sketch-"))
        self.assertEqual((self.cache / row["file"]).read_bytes(), PNG)
        self.assertEqual(self.rows()[row["id"]]["caption"], "the hunch reads at any size")

    def test_adding_is_not_a_verdict_and_the_director_is_named_only_when_said(self) -> None:
        row = lib.add(self.file("a.png", PNG), "good", director=True)
        self.assertEqual((row["added"], row["state"]), ("director", "candidate"))
        self.assertNotIn("judge", row)
        self.assertEqual(gk.judge_of(row), "")

    def test_refused_files_write_nothing(self) -> None:
        bad = {"x.svg": b"<svg onload=alert(1)>", "x.html": b"<script>alert(1)</script>", "x.png": b"<script>alert(1)</script>",
               "fake.jpg": PNG, "noext": PNG, "x.exe": b"MZ"}
        for name, data in bad.items():
            with self.subTest(name), self.assertRaises(ValueError):
                lib.add(self.file(name, data), "why")
        with self.assertRaises(ValueError):
            lib.add(self.file("a.png", PNG), "   ")
        with self.assertRaises(ValueError):
            lib.add(self.file("a.png", PNG), "why", entity="no-such-thing")
        with mock.patch.object(lib, "LIMIT", 10), self.assertRaises(ValueError):
            lib.add(self.file("a.png", PNG), "why")
        self.assertEqual((self.rows(), list(self.cache.rglob("*.*"))), ({}, []))

    def test_a_link_is_kept_as_a_link_and_never_fetched(self) -> None:
        def no_net(*a, **k):
            raise AssertionError("the library fetched something")
        with mock.patch.object(urllib.request, "urlopen", no_net), mock.patch.object(socket, "create_connection", no_net), \
                mock.patch.object(socket.socket, "connect", no_net):
            row = lib.add("https://10.0.0.1/admin", "inspiration for the harbour")
        self.assertEqual((row["kind"], row["url"], "file" in row), ("link", "https://10.0.0.1/admin", False))
        for url in ("javascript:alert(1)", "file:///C:/Windows/win.ini", "data:text/html,<b>", "https://", "http://a b"):
            with self.subTest(url), self.assertRaises(ValueError):
                lib.add(url, "why")
        with self.assertRaises(ValueError):
            lib.add(self.file("a.png", PNG), "why", where="javascript:alert(1)")

    def test_ids_are_unique_across_all_ledgers(self) -> None:
        gk.append_jsonl(self.design / "refs" / "combat.jsonl", {"id": "swing", "state": "accepted"})
        self.assertEqual([lib.add(self.file("swing.png", PNG), "why")["id"] for _ in range(2)], ["swing-2", "swing-3"])

    def test_tag_later_files_it_under_a_thing(self) -> None:
        rid = lib.add("https://example.com/rats", "pack behaviour")["id"]
        lib.tag("rat", [rid])
        items = lib.catalogue(self.design)
        self.assertEqual(items[0]["entity"], "rat")
        self.assertIn("From the library", lib.on_entity(items, "rat", self.cache))
        with self.assertRaises(ValueError):
            lib.tag("rat", ["nope"])


class ShowTest(Base):
    def test_the_tab_shows_the_library_and_what_is_worth_seeing_again(self) -> None:
        ledger = self.design / "refs" / "enemies.jsonl"
        for rid, state, kind in (("ok", "accepted", "image"), ("open", "candidate", "image"), ("liked", "selected", "image"),
                                 ("no", "rejected", "image"), ("film", "candidate", "inspiration"), ("bad-film", "rejected", "inspiration")):
            gk.append_jsonl(ledger, {"id": rid, "state": state, "kind": kind, "entity": "rat", "caption": f"{rid} caption"})
        lib.add("https://example.com/x", "kept for later", tags="mood")
        items = lib.catalogue(self.design)
        self.assertEqual([r["id"] for r in items], ["example-com", "ok", "film"])
        self.assertEqual(items[1]["_home"], "#e-rat")
        self.assertEqual([r["id"] for r in lib.find(items, ["caption"], tag_="rat")], ["ok", "film"])
        self.assertEqual([r["id"] for r in lib.find(items, [], kind="link")], ["example-com"])
        html = lib.page(items, self.design, self.cache)
        self.assertIn("AI added", html)

    def test_text_cannot_become_markup(self) -> None:
        row = lib.add("https://example.com/p?a=1&b=2", "<img src=x onerror=alert(1)>", title="<b>x</b>", tags="<i>")
        page = lib.page(lib.catalogue(self.design), self.design, self.cache)
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("<b>x</b>", page)
        self.assertIn('href="https://example.com/p?a=1&amp;b=2"', page)
        self.assertIn('rel="noopener noreferrer"', page)
        gk.append_jsonl(lib.ledger(self.design), dict(row, id="hand", url="javascript:alert(1)"))  # edited by hand
        self.assertNotIn("javascript:", lib.page(lib.catalogue(self.design), self.design, self.cache))


class RouteTest(Base):
    def setUp(self) -> None:
        super().setUp()
        for name, value in {"DESIGN": self.design, "ROOT": self.root, "MEDIA": self.cache}.items():
            self.addCleanup(setattr, gdd_serve, name, getattr(gdd_serve, name))
            setattr(gdd_serve, name, value)
        build, gdd_site.build = gdd_site.build, lambda *a, **k: None
        self.addCleanup(setattr, gdd_site, "build", build)
        self.server = gdd_serve.Server(("127.0.0.1", 0), partial(gdd_serve.Handler, directory=str(self.design)))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, path: str, body: bytes, ctype: str, origin: str | None = "same", host: str | None = None,
             length: int | None = None) -> tuple[int, dict]:
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.putrequest("POST", path, skip_host=True)
        c.putheader("Host", host or f"127.0.0.1:{self.port}")
        if origin:
            c.putheader("Origin", f"http://127.0.0.1:{self.port}" if origin == "same" else origin)
        c.putheader("Content-Type", ctype)
        c.putheader("Content-Length", str(len(body) if length is None else length))
        c.endheaders()
        try:
            c.send(body)
        except OSError:
            pass
        r = c.getresponse()
        out = (r.status, json.loads(r.read() or b"{}"))
        c.close()
        return out

    def upload(self, name: str, data: bytes, **kw) -> tuple[int, dict]:
        return self.post(f"/api/library?name={name}&why=good+light&tags=dusk", data, "application/octet-stream", **kw)

    def test_a_drop_from_the_page_is_the_directors(self) -> None:
        code, j = self.upload("shot.png", PNG)
        self.assertEqual(code, 200, j)
        row = self.rows()[j["id"]]
        self.assertEqual((row["added"], row["kind"], row["tags"]), ("director", "image", ["dusk"]))
        self.assertEqual(list((self.root / ".gk" / "uploads").iterdir()), [])  # the upload is cleaned away

    def test_a_link_from_the_page(self) -> None:
        code, j = self.post("/api/library", json.dumps({"url": "https://example.com/a", "why": "mood"}).encode(), "application/json")
        self.assertEqual((code, self.rows()[j["id"]]["kind"]), (200, "link"))
        code, _ = self.post("/api/library", json.dumps({"url": "javascript:alert(1)", "why": "x"}).encode(), "application/json")
        self.assertEqual(code, 400)

    def test_only_this_page_on_this_machine_may_post(self) -> None:
        self.assertEqual(self.upload("a.png", PNG, origin="https://evil.example")[0], 403)
        self.assertEqual(self.upload("a.png", PNG, origin=None)[0], 403)
        self.assertEqual(self.upload("a.png", PNG, host="evil.example")[0], 403)  # a name that points here
        self.assertEqual(self.post("/api/veto", b"{}", "text/plain", origin="https://evil.example")[0], 403)
        self.assertEqual(self.post("/api/vote", b"{}", "application/json")[0], 404, "there are no votes")
        self.assertEqual(self.post("/api/stop", b"", "text/plain", origin="https://evil.example")[0], 403)
        self.assertEqual(self.rows(), {})

    def test_bad_uploads_are_refused(self) -> None:
        for name, data in (("a.svg", b"<svg onload=alert(1)>"), ("a.html", b"<script>"), ("a.png", b"<script>alert(1)</script>"),
                           ("a.php", b"<?php"), ("", PNG)):
            with self.subTest(name):
                self.assertEqual(self.upload(name, data)[0], 400)
        self.assertEqual(self.upload("a.png", PNG, length=lib.LIMIT + 1)[0], 413)
        self.assertEqual(self.post("/api/library", PNG, "multipart/form-data")[0], 415)
        self.assertEqual(self.rows(), {})

    def test_a_name_cannot_leave_the_library_folder(self) -> None:
        code, j = self.upload("..%2F..%2F..%2Fevil.png", PNG)
        self.assertEqual(code, 200, j)
        self.assertTrue(self.rows()[j["id"]]["file"].startswith("refs/library/evil-"))
        self.assertEqual([p.relative_to(self.cache).parts[:2] for p in self.cache.rglob("*.png")], [("refs", "library")])

    def test_media_is_never_run_as_a_page(self) -> None:
        (self.cache / "refs").mkdir()
        (self.cache / "refs" / "a.png").write_bytes(PNG)
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/media/refs/a.png", timeout=5) as r:
            self.assertEqual((r.headers["X-Content-Type-Options"], r.headers["Content-Security-Policy"]), ("nosniff", "sandbox"))


class UnlandedTest(Base):
    def test_lines_added_in_a_folder_are_named_until_committed(self) -> None:
        git = partial(subprocess.run, cwd=self.root, capture_output=True, check=True)
        git(["git", "init", "-q"])
        git(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "start"])
        self.assertEqual(lib.unlanded(self.root), [])
        lib.add("https://example.com/a", "mood")
        self.assertIn("1 library line(s) not committed", lib.unlanded(self.root)[0])
        git(["git", "add", "-A"])
        git(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "lib"])
        lib.add("https://example.com/b", "mood")
        self.assertIn("1 library line(s)", lib.unlanded(self.root)[0])


if __name__ == "__main__":
    unittest.main()
