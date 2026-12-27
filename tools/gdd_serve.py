"""Local GDD server: serves design/ and takes the person's votes on references.

`gk gdd open` starts it in the background on 127.0.0.1 and opens the page. A vote runs
`gk ref set <ledger> <id> <state> --reason <text>` and rebuilds the page offline, so the ledger stays
the only record and a session sees votes with `gk ref list`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design"
sys.path.insert(0, str(ROOT / "tools"))
from gk import media_cache  # noqa: E402

MEDIA = media_cache()  # in the main checkout: a task worktree has no media of its own
PORT = 8765
STATES = {"candidate", "selected", "accepted", "rejected"}
SAFE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
SITE = DESIGN / ".site" / "index.html"
TICK = 0.5  # seconds between build checks on a live page connection
CODE = tuple(Path(__file__).resolve().parent / n for n in ("gdd_serve.py", "gdd_site.py", "gdd_feed.py", "gdd_now.py",
                                                        "gdd_page/page.html", "gdd_page/page.css", "gdd_page/page.js"))
tabs = 0  # open pages, counted by live connection: browsers throttle polling in hidden tabs
tabs_lock = threading.Lock()


def code_version() -> list[int]:
    return [p.stat().st_mtime_ns for p in CODE]


STARTED_WITH = code_version()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:  # quiet
        pass

    def translate_path(self, path: str) -> str:
        """Files under design/, except /media/, which comes from the shared cache."""
        full = Path(super().translate_path(path))
        local = DESIGN / "media"
        return str(MEDIA / full.relative_to(local)) if full.is_relative_to(local) else str(full)

    def _json(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/.site/index.html")
            self.end_headers()
            return
        if self.path == "/api/ping":
            stale = code_version() != STARTED_WITH
            self._json(200, {"ok": True, "tabs": tabs, "stale": stale})
            if stale:  # step aside; `gk gdd open` starts a server with the new code
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path == "/api/live":
            self._live()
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
        if self.path != "/api/vote":
            self._json(404, {"ok": False, "msg": "unknown endpoint"})
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except json.JSONDecodeError:
            self._json(400, {"ok": False, "msg": "bad json"})
            return
        ledger, rid, state = body.get("ledger", ""), body.get("id", ""), body.get("state", "")
        reason = str(body.get("reason", "")).strip()[:500]
        if not (SAFE.match(ledger) and SAFE.match(rid) and state in STATES):
            self._json(400, {"ok": False, "msg": "bad vote"})
            return
        if not reason and _current_state(ledger, rid) == state:
            self._json(200, {"ok": True, "msg": f"already {state}"})
            return
        if state == "rejected" and not reason:
            reason = "Thumbs down in the GDD page (no reason given)"
        cmd = [sys.executable, str(ROOT / "tools" / "gk.py"), "ref", "set", ledger, rid, state]
        if reason:
            cmd += ["--reason", f"Human (GDD page): {reason}"]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            self._json(400, {"ok": False, "msg": (r.stderr or r.stdout).strip()[-300:]})
            return
        import gdd_site
        try:
            gdd_site.build(ROOT, MEDIA, use_gh=False)
        except Exception as e:  # the vote is saved; a failed rebuild only means a stale page
            self._json(200, {"ok": True, "msg": f"saved; rebuild failed: {e}"})
            return
        self._json(200, {"ok": True, "msg": r.stdout.strip()})


def _current_state(ledger: str, rid: str) -> str:
    """Latest state of one take in a ledger (last line wins)."""
    path = DESIGN / "refs" / f"{ledger}.jsonl"
    state = ""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("id") == rid:
                state = row.get("state", state)
    return state


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=str(DESIGN)))
    server.serve_forever()


if __name__ == "__main__":
    main()
