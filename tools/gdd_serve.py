"""Local GDD server: serves design/, takes the director's veto on what AI decided and what they add to the Library, and starts a playtest.

`gk gdd open` starts it in the background on 127.0.0.1 and opens the page. It has no votes: the director judges in the game.

Every checkout has a server of its own, so a page shows, and changes, the files of one folder:
the main checkout takes port 8765, a task worktree (or another game) the next free one.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
import urllib.request
from functools import partial
from http.client import HTTPException
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design"
sys.path.insert(0, str(ROOT / "tools"))
from gk import media_cache  # noqa: E402

MEDIA = media_cache()  # in the main checkout: a task worktree has no media of its own
PORT = 8765
PORTS = range(PORT, PORT + 30)
SITE = DESIGN / ".site" / "index.html"
TICK = 0.5  # seconds between build checks on a live page connection
CODE = tuple(Path(__file__).resolve().parent / n for n in ("gdd_serve.py", "gdd_site.py", "gdd_feed.py", "gdd_now.py", "gdd_show.py", "gdd_decided.py", "gdd_play.py",
                                                        "gdd_page/page.html", "gdd_page/page.css", "gdd_page/page.js", "gdd_page/stage.js",
                                                        "gdd_library.py", "gdd_page/library.js", "gdd_page/library.css"))
tabs = 0  # open pages, counted by live connection: browsers throttle polling in hidden tabs
tabs_lock = threading.Lock()


def code_version() -> list[int]:
    """0 for a file that is gone: a server whose own code was removed is old, and has to live to say so."""
    return [p.stat().st_mtime_ns if p.exists() else 0 for p in CODE]


STARTED_WITH = code_version()


class Server(ThreadingHTTPServer):
    # On Windows "reuse" lets two servers share one port, and either may answer.
    allow_reuse_address = os.name != "nt"


def ping(port: int, root: Path = ROOT) -> dict | None:
    """What the server on a port says about itself. A server of `root` that runs old code then stops."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping?for={quote(str(root))}", timeout=1) as r:
            state = json.loads(r.read())
        return state if isinstance(state, dict) else None
    except (OSError, ValueError, HTTPException):
        return None


def is_free(port: int) -> bool:
    with socket.socket() as s:
        if os.name != "nt":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def is_old(port: int) -> bool:
    """A server from before `root` holds the port. One whose own code changed steps aside when asked."""
    if is_free(port) or ping(port):
        return False
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=1) as r:
            state = json.loads(r.read())
    except (OSError, ValueError, HTTPException):
        return False
    if not isinstance(state, dict) or "tabs" not in state:
        return False
    for _ in range(30 if state.get("stale") else 0):
        if is_free(port):
            return False
        time.sleep(0.1)
    return True


def serves(state: dict | None, root: Path) -> bool:
    return bool(state and state.get("root") and Path(state["root"]) == root)


def find(root: Path = ROOT) -> tuple[int, dict] | None:
    """The port and state of the server that serves this folder."""
    for port in PORTS:
        if not is_free(port):
            state = ping(port, root)
            if serves(state, root):
                return port, state
    return None


def free_port(is_main: bool) -> int:
    """The main checkout gets the first port; a worktree leaves it free."""
    for port in PORTS if is_main else PORTS[1:]:
        if is_free(port):
            return port
    raise SystemExit(f"No free port between {PORTS[0]} and {PORTS[-1]} for the GDD page.")


def stop(root: Path) -> bool:
    """Stop the server of a folder, for example before its worktree is removed."""
    found = find(root)
    if not found:
        return False
    request = urllib.request.Request(f"http://127.0.0.1:{found[0]}/api/stop", data=b"", method="POST")
    try:
        urllib.request.urlopen(request, timeout=2).close()
    except (OSError, HTTPException):
        pass
    for _ in range(30):
        if is_free(found[0]):
            return True
        time.sleep(0.1)
    return False


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:  # quiet
        pass

    def translate_path(self, path: str) -> str:
        """Files under design/, except /media/, which comes from the shared cache."""
        full = Path(super().translate_path(path))
        local = DESIGN / "media"
        return str(MEDIA / full.relative_to(local)) if full.is_relative_to(local) else str(full)

    def end_headers(self) -> None:
        if getattr(self, "path", "").startswith("/media/"):  # files people dropped in: shown as what their name says, never run as a page
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "sandbox")
        super().end_headers()

    def _foreign(self, need_origin: bool) -> bool:
        """A request that does not come from this page on this machine: another site in the browser, or a name that points here."""
        port = self.server.server_address[1]
        ours = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host", "") not in ours or (origin is None and need_origin) or (
            origin is not None and origin not in {f"http://{h}" for h in ours})

    def _json(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        if code >= 400:
            self._linger()

    def _linger(self) -> None:
        """Refused before its body was read: closing now resets the connection, and the page never sees why. Let it finish."""
        try:
            self.wfile.flush()
            self.connection.shutdown(socket.SHUT_WR)
            self.connection.settimeout(1)
            for _ in range(64):
                if not self.connection.recv(1 << 16):
                    break
        except OSError:
            pass

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/.site/index.html")
            self.end_headers()
            return
        url = urlsplit(self.path)
        if url.path == "/api/ping":
            stale = code_version() != STARTED_WITH
            self._json(200, {"ok": True, "tabs": tabs, "stale": stale, "root": str(ROOT)})
            asker = parse_qs(url.query).get("for", [""])[0]
            # Step aside for `gk gdd open` in this folder, which starts the new code. Other folders only look.
            if stale and asker and Path(asker) == ROOT:
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path == "/api/live":
            self._live()
            return
        if self.path == "/api/play":
            import gdd_play
            self._json(200, gdd_play.state(ROOT))
            return
        super().do_GET()

    def _live(self) -> None:
        """Server-sent events: the build version, again on every change. The page reloads on a new one."""
        global tabs
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with tabs_lock:
            tabs += 1
        try:
            self.wfile.write(b"retry: 1000\n\n")
            sent = None
            while True:
                v = str(SITE.stat().st_mtime_ns) if SITE.exists() else sent
                # The comment line is a heartbeat: writing fails once the tab is closed.
                self.wfile.write(f"data: {v}\n\n".encode() if v != sent else b":\n\n")
                sent = v
                time.sleep(TICK)
        except OSError:
            pass
        finally:
            with tabs_lock:
                tabs -= 1

    def do_POST(self) -> None:
        if self._foreign(need_origin=self.path != "/api/stop"):  # gk stops a server without a page
            self._json(403, {"ok": False, "msg": "only this page, on this machine, changes files"})
            return
        if self.path in ("/api/seen", "/api/veto"):
            self._decided()
            return
        if self.path == "/api/play":
            import gdd_play
            if (body := self._body()) is not None:
                self._json(*gdd_play.start(ROOT, body.get("run")))
            return
        if self.path == "/api/stop":
            self._json(200, {"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if urlsplit(self.path).path == "/api/library":
            import gdd_library
            gdd_library.handle(self, DESIGN, ROOT)
            return
        self._json(404, {"ok": False, "msg": "unknown endpoint"})

    def _body(self) -> dict | None:
        """The JSON the page sent. None: it was not that, and has been refused."""
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000)) or b"{}")
        except (json.JSONDecodeError, ValueError):
            body = None
        if not isinstance(body, dict) or not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(400, {"ok": False, "msg": "bad request"})
            return None
        return body

    def _decided(self) -> None:
        """The Seen button and the veto (gdd_decided.py); then the page is built again."""
        import gdd_decided
        import gdd_site
        body = self._body()
        if body is None:
            return
        code, got = gdd_decided.answer(ROOT, self.path, body)
        try:
            gdd_site.build(ROOT, MEDIA, use_gh=False)
        except Exception as e:  # what was asked is done; a failed rebuild only means a stale page
            got["msg"] = f'{got.get("msg", "")}; rebuild failed: {e}'
        self._json(code, got)


def main(port: int = PORT) -> None:
    server = Server(("127.0.0.1", port), partial(Handler, directory=str(DESIGN)))
    server.serve_forever()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else PORT)
