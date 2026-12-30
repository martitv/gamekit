"""Who judged a take, what waits for the director, and what AI decided with its veto. Run: uv run tools/test_director.py"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown>=3.5", "pillow>=10.1"]
# ///
import argparse
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from unittest import mock
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gdd_decided  # noqa: E402
import gdd_now  # noqa: E402
import gdd_play  # noqa: E402
import gdd_serve  # noqa: E402
import gk  # noqa: E402


class JudgeTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        design, gk.DESIGN = gk.DESIGN, Path(tmp.name)
        self.addCleanup(setattr, gk, "DESIGN", design)
        who, gk.who = gk.who, lambda: "somebody"
        self.addCleanup(setattr, gk, "who", who)
        self.ledger = gk.DESIGN / "refs" / "boss.jsonl"
        self.ledger.parent.mkdir()

    def have(self, **row: str) -> None:
        gk.append_jsonl(self.ledger, {"id": "a", **row})

    def judge(self, state: str, director: bool = False, reason: str | None = None) -> dict:
        with contextlib.redirect_stdout(io.StringIO()):
            gk.cmd_ref(argparse.Namespace(action="set", section="boss", id="a", state=state, reason=reason, director=director))
        return gk.read_jsonl(self.ledger, "id")["a"]

    def test_a_verdict_is_ai_unless_said_otherwise(self) -> None:
        self.have(state="candidate")
        self.assertEqual(gk.judge_of(self.judge("accepted")), "ai")
        self.assertEqual(gk.judge_of(self.judge("rejected", director=True, reason="no")), "director")

    def test_ai_cannot_overturn_the_director(self) -> None:
        self.have(state="candidate")
        self.judge("rejected", director=True, reason="too shiny")
        with self.assertRaises(SystemExit):
            self.judge("accepted")
        self.assertEqual(gk.read_jsonl(self.ledger, "id")["a"]["reason"], "too shiny")

    def test_old_verdicts_count_as_the_directors(self) -> None:
        self.assertEqual(gk.judge_of({"state": "accepted"}), "director")
        self.assertEqual(gk.judge_of({"state": "rejected", "reason": "Agent check: reads as a hood"}), "ai")
        self.assertEqual(gk.judge_of({"state": "candidate"}), "")

    def test_a_new_verdict_drops_the_old_reason(self) -> None:
        self.have(state="rejected", reason="Agent check: blurry")
        self.assertNotIn("reason", self.judge("accepted", director=True))


def issue(number: int, *names: str) -> dict:
    return {"number": number, "title": f"issue {number}", "state": "OPEN", "body": "", "labels": [{"name": n} for n in names]}


class NowTest(unittest.TestCase):
    def test_only_the_directors_questions_wait_for_the_director(self) -> None:
        refs = [{"id": "snd", "state": "candidate", "kind": "audio", "at": "2026-03-28"},
                {"id": "pic", "state": "candidate", "kind": "image", "at": "2026-03-28"}]
        now = gdd_now.gather({
            "issues": [issue(1, "play"), issue(2, "director", "wayfinder:grilling"), issue(3, "wayfinder:grilling"), issue(4, "ticket")],
            "playtests": [{"number": 1, "comments": [{"body": "`gk run demo/a.tscn`"}]}],
            "open_pulls": [], "sections": [], "entities": [{"title": "Boss", "refs": refs}]})
        numbers = {k: [i["number"] for i in now[k]] for k in ("decide", "settle", "next")}
        self.assertEqual(numbers, {"decide": [2], "settle": [3], "next": [4]})
        self.assertEqual((now["play"][0]["issue"]["number"], now["play"][0]["run"]), (1, ["uv run tools/gk.py playtest demo/a.tscn"]))  # to be pasted as it is, with F11 and F12
        self.assertEqual([[t["id"] for t in p["takes"]] for p in now["pick"]], [["pic"]], "a sound waits for a playtest, not for a vote on the page")
        self.assertNotIn("listen", now)

    def test_a_veto_comes_first(self) -> None:
        now = gdd_now.gather({"issues": [issue(5, "P1", "ticket"), issue(9, "P0", "ticket")], "playtests": [], "open_pulls": [], "sections": [], "entities": []})
        self.assertEqual([i["number"] for i in now["next"]], [9, 5])


FAKE_GH = """import json, os, sys
log = os.environ["FAKE_GH_LOG"]
calls = json.load(open(log)) if os.path.exists(log) else []
calls.append({"argv": sys.argv[1:], "stdin": sys.stdin.read()})
json.dump(calls, open(log, "w"))
if os.environ.get("FAKE_GH_FAIL"):
    sys.exit("error connecting to api.github.com")
print("https://github.com/o/r/issues/%d" % (900 + len(calls)))
"""


def pull(number: int, at: str, body: str = "", title: str = "") -> dict:
    return {"number": number, "title": title or f"pull {number}", "body": body, "url": f"https://github.com/o/r/pull/{number}",
            "mergedAt": at, "mergeCommit": {"oid": f"{number:040d}"}}


class DecidedTest(unittest.TestCase):
    """Now: what AI decided since the director looked, the Seen marker, the veto and the playtest list."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "design" / ".site").mkdir(parents=True)
        self.gh_log = self.dir / "gh.json"
        (self.dir / "gh.py").write_text(FAKE_GH, encoding="utf-8")
        env = {"GK_DIRECTOR_STATE": str(self.dir / "state"), "GK_GH": str(self.dir / "gh.py"), "FAKE_GH_LOG": str(self.gh_log)}
        old = {k: os.environ.get(k) for k in [*env, "FAKE_GH_FAIL"]}
        os.environ.update(env)
        os.environ.pop("FAKE_GH_FAIL", None)
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in old.items()])
        who, gk.who = gk.who, lambda: "director-1"
        self.addCleanup(setattr, gk, "who", who)
        gdd_decided.who = gk.who
        self.addCleanup(setattr, gdd_decided, "who", who)

    def data(self) -> dict:
        shots = [{"id": "b", "issue": "40", "stage": "before", "at": "2026-03-28T10:00:00+01:00", "file": "devlog/40/b.png"},
                 {"id": "d", "issue": "40", "stage": "during", "at": "2026-03-28T11:00:00+01:00", "file": "devlog/40/d.png"},
                 {"id": "a", "issue": "40", "stage": "after", "at": "2026-03-28T12:00:00+01:00", "file": "devlog/40/a.png"}]
        refs = [{"id": "fog", "_ledger": "levels", "state": "rejected", "judge": "ai", "reason": "Agent check: reads as wet ground",
                 "decided_at": "2026-03-28T09:00:00+01:00", "file": "refs/fog.png"},
                {"id": "sky", "_ledger": "levels", "state": "accepted", "judge": "director", "decided_at": "2026-03-28T09:00:00+01:00"}]
        section = {"file": "03-items.md", "title": "Items", "slug": "items", "refs": refs,
                   "body": "A line.\n- Esc closes the page at once (AI, 2026-03-28, #40).\n- Old idea (AI, 2026-03-20, #7)."}
        return {"pulls": [pull(41, "2026-03-28T13:00:00Z", "Closes #40\n\nDecided: Esc closes it, because the card was in the way.\n"),
                          pull(30, "2026-03-20T13:00:00Z", "Part of #29.\n\n`gk test` 10/10.\nThe bar is wider. It fits ten.\n\n🤖 Generated with [Claude Code](x)")],
                "devlog": shots, "sections": [section], "styles": [], "entities": []}

    def items(self) -> dict[str, dict]:
        return {i["key"]: i for i in gdd_decided.gather(self.data(), self.dir)}

    def test_what_ai_decided_comes_from_what_exists(self) -> None:
        got = self.items()
        landed = got["pr:41"]
        self.assertEqual(landed["reason"], "Esc closes it, because the card was in the way.")
        self.assertEqual((landed["before"]["id"], landed["after"]["id"]), ("b", "a"))
        self.assertEqual(landed["commit"], f"{41:040d}")
        self.assertEqual([r["text"] for r in landed["rules"]], ["Esc closes the page at once (AI, 2026-03-28, #40)."])
        self.assertEqual(got["pr:30"]["reason"], "The bar is wider.")  # an older one without a Decided line
        self.assertIn("rule:", " ".join(got))  # #7 has no pull request: its line stands alone
        self.assertEqual(got["ref:levels:fog"]["reason"], "reads as wet ground")
        self.assertNotIn("ref:levels:sky", got)  # the director's own verdict is not AI's

    def test_only_seen_moves_the_marker(self) -> None:
        items = list(self.items().values())
        later = datetime.fromisoformat("2026-03-29T00:00:00+01:00")
        self.assertEqual({i["key"] for i in gdd_decided.since(items, {}, later)}, {"pr:41", "ref:levels:fog"})  # no marker yet: the last day
        html = gdd_decided.section(items, self.dir, gdd_decided.seen(), {}, later)  # building the page leaves the marker alone
        self.assertEqual(gdd_decided.seen(), {})
        self.assertEqual(gdd_decided.when(re.search(r'data-upto="([^"]*)"', html)[1]), gdd_decided.when("2026-03-28T14:00:00+01:00"))
        gdd_decided.mark_seen("2026-03-28T14:00:00+01:00")  # what the page showed, in another time zone than GitHub's
        self.assertEqual(gdd_decided.since(items, gdd_decided.seen()), [])
        gdd_decided.mark_seen("2026-03-28T08:00:00+01:00")  # an old page does not move it back
        self.assertEqual(gdd_decided.when(gdd_decided.seen()["seen"]), gdd_decided.when("2026-03-28T14:00:00+01:00"))
        gdd_decided.mark_seen(undo=True)
        self.assertFalse(gdd_decided.seen()["seen"])
        with self.assertRaises(ValueError):
            gdd_decided.mark_seen("yesterday")

    def test_a_line_with_only_a_day_is_seen_by_its_key(self) -> None:
        today = datetime.now().astimezone()
        data = {"pulls": [], "devlog": [], "styles": [], "entities": [],
                "sections": [{"file": "01-a.md", "title": "A", "slug": "a", "refs": [], "body": f"- Wider (AI, {today:%Y-%m-%d}, #5)."}]}
        items = gdd_decided.gather(data, self.dir)
        html = gdd_decided.section(items, self.dir, {}, {})
        keys = re.search(r'data-keys="([^"]*)"', html)[1].split()
        self.assertEqual(keys, [items[0]["key"]])
        gdd_decided.mark_seen(re.search(r'data-upto="([^"]*)"', html)[1], keys)
        self.assertEqual(gdd_decided.since(items, gdd_decided.seen()), [])
        data["sections"][0]["body"] += f"\n- Taller (AI, {today:%Y-%m-%d}, #6)."  # later that day
        self.assertEqual(len(gdd_decided.since(gdd_decided.gather(data, self.dir), gdd_decided.seen())), 1)

    def calls(self) -> list[dict]:
        return json.loads(self.gh_log.read_text()) if self.gh_log.exists() else []

    def test_a_veto_makes_one_issue_with_his_words(self) -> None:
        gdd_decided.save_index(gdd_decided.gather(self.data(), self.dir), self.dir / "design" / ".site")
        words = 'Too dark; "rm -rf ." && $(whoami) `x` | %PATH%'
        self.assertFalse(gdd_decided.veto(self.dir, "pr:41", "  ")["ok"])
        self.assertFalse(gdd_decided.veto(self.dir, "pr:99", words)["ok"])
        got = gdd_decided.veto(self.dir, "pr:41", words)
        self.assertEqual((got["ok"], got["number"]), (True, 901))
        again = gdd_decided.veto(self.dir, "pr:41", words)
        self.assertEqual((again["ok"], again["number"]), (True, 901))
        (call,) = self.calls()
        argv = call["argv"]
        self.assertEqual(argv[:2], ["issue", "create"])
        self.assertEqual([argv[i + 1] for i, a in enumerate(argv) if a == "--label"], ["P0", "ticket"])
        self.assertEqual(argv[argv.index("--title") + 1], "Veto: pull 41 (#41)")
        for part in ("> " + words, "#41", f"{41:040d}", f"git revert {41:040d}", "#40", "(director-1, ", "`gdd` skill, Verdicts"):
            self.assertIn(part, call["stdin"])
        self.assertNotIn(words, " ".join(argv))  # their words go by stdin, never as an argument

    def test_a_failed_gh_keeps_his_words(self) -> None:
        gdd_decided.save_index(gdd_decided.gather(self.data(), self.dir), self.dir / "design" / ".site")
        os.environ["FAKE_GH_FAIL"] = "1"
        got = gdd_decided.veto(self.dir, "ref:levels:fog", "it was fog")
        self.assertFalse(got["ok"])
        self.assertIn("api.github.com", got["msg"])
        kept = gdd_decided.vetoes()["ref:levels:fog"]
        self.assertEqual((kept["why"], kept.get("issue")), ("it was fog", None))
        old = {"seen": "2026-03-01T00:00:00+01:00"}
        self.assertIn("it was fog", gdd_decided.section(list(self.items().values()), self.dir, old, gdd_decided.vetoes()))
        os.environ.pop("FAKE_GH_FAIL")
        self.assertTrue(gdd_decided.veto(self.dir, "ref:levels:fog", "it was fog")["ok"])
        self.assertIn("Vetoed:", gdd_decided.section(list(self.items().values()), self.dir, old, gdd_decided.vetoes()))
        self.assertEqual(len(self.calls()), 2)

    def test_a_server_whose_code_was_removed_is_old_not_broken(self) -> None:
        import gdd_serve
        with mock.patch.object(gdd_serve, "CODE", (*gdd_serve.CODE[1:], Path("gone.py"))):
            self.assertEqual(gdd_serve.code_version()[-1], 0)
            self.assertNotEqual(gdd_serve.code_version(), gdd_serve.STARTED_WITH)

    def test_the_playtest_list_is_short(self) -> None:
        play = [{"issue": dict(issue(n, "play", p), body=f"**Is {n} fun?** `gk run demo/{n}.tscn`"), "run": [f"gk run demo/{n}.tscn"]}
                for n, p in ((1, "P3"), (2, "P2"), (3, "P2"), (4, "P1"), (5, "P2"), (6, "P3"), (7, "P2"))]
        play[0]["issue"]["labels"].append({"name": "feel-critical"})
        picked = gdd_decided.playtest(play, {6: ["What about the jump? `gk run demo/6b.tscn`"]})
        self.assertEqual([p["issue"]["number"] for p in picked], [4, 7, 5, 3, 2])
        self.assertEqual(picked[0]["question"], "Is 4 fun?")
        self.assertIn("about 20 minutes", gdd_decided.playtest_html(play, {}))
        self.assertEqual(gdd_decided.question(["no question here"], "Dash"), "Dash: how does it feel?")


class PlayTest(unittest.TestCase):
    """The play button starts a playtest and nothing else."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "game" / "demo").mkdir(parents=True)
        (self.dir / "game" / "demo" / "a_try.tscn").write_text("")
        self.addCleanup(setattr, gdd_play, "_running", gdd_play._running)
        gdd_play._running = None
        env = mock.patch.dict(os.environ, {"GK_PLAYTEST_BASE": str(self.dir / "playtest")})
        env.start()
        self.addCleanup(env.stop)

    def test_what_it_runs(self) -> None:
        ours = "uv run tools/gk.py playtest"
        self.assertEqual(gdd_play.words(ours, self.dir), ["uv", "run", "tools/gk.py", "playtest"])
        self.assertEqual(gdd_play.words(f"{ours} demo/a_try.tscn -- --storm --move=leap", self.dir)[4:], ["demo/a_try.tscn", "--", "--storm", "--move=leap"])
        for bad in ("calc", f"{ours} demo/gone.tscn", f"{ours} ../a_try.tscn", f"{ours} demo/a_try.tscn & calc", f"{ours} close c1", f"{ours}\ncalc",
                    f"{ours} --fake-mic x.wav", f"{ours} demo/a_try.tscn -- --gk-playtest=C:/x", "uv run tools/gk.py publish 0.2"):
            self.assertIsNone(gdd_play.words(bad, self.dir), bad)

    def test_one_at_a_time_and_it_says_when_it_failed(self) -> None:
        run = "uv run tools/gk.py playtest demo/a_try.tscn"
        with mock.patch.object(gdd_play.subprocess, "Popen") as popen:
            popen.return_value.poll.return_value = None
            self.assertEqual(gdd_play.start(self.dir, "calc")[0], 400)
            popen.assert_not_called()
            self.assertEqual(gdd_play.start(self.dir, run)[0], 200)
            self.assertEqual(gdd_play.state(self.dir)["state"], "starting")
            self.assertEqual(gdd_play.start(self.dir, run)[0], 409)
            popen.return_value.poll.return_value = popen.return_value.returncode = 1
            gdd_play.log_of(self.dir).write_text("no playtest: the import failed\n\n", encoding="utf-8")
            self.assertIn("the import failed", gdd_play.state(self.dir)["msg"])
            (self.dir / "playtest" / "20261230-010101").mkdir(parents=True)  # started in a terminal
            self.assertEqual(gdd_play.start(self.dir, run)[0], 409)
            self.assertEqual(popen.call_count, 1)


class ServerTest(unittest.TestCase):
    """A veto goes only through this page: another web page, or another host name, is refused before anything runs."""

    def setUp(self) -> None:
        self.server = gdd_serve.Server(("127.0.0.1", 0), partial(gdd_serve.Handler, directory=str(gdd_serve.DESIGN)))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.asked: list = []
        answer, gdd_decided.answer = gdd_decided.answer, lambda root, path, body: self.asked.append(body) or (200, {"ok": True})
        self.addCleanup(setattr, gdd_decided, "answer", answer)
        import gdd_site
        build, gdd_site.build = gdd_site.build, lambda *a, **k: None
        self.addCleanup(setattr, gdd_site, "build", build)

    def post(self, headers: dict) -> int:
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/veto", data=b'{"key": "pr:1", "why": "no"}', method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_only_the_page_itself_may_start_a_playtest(self) -> None:
        def ask(origin: str) -> int:
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/play", data=b'{"run": "uv run tools/gk.py playtest"}', method="POST",
                                         headers={"Content-Type": "application/json", "Origin": origin})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                return e.code
        with mock.patch.object(gdd_play, "start", return_value=(200, {"ok": True})) as start:
            self.assertEqual(ask("https://evil.example"), 403)
            start.assert_not_called()
            self.assertEqual(ask(f"http://localhost:{self.port}"), 200)
            self.assertEqual(start.call_args.args[1], "uv run tools/gk.py playtest")

    def test_only_the_page_itself_may_veto(self) -> None:
        self.assertEqual(self.post({"Origin": "https://evil.example"}), 403)
        self.assertEqual(self.post({"Origin": "null"}), 403)
        self.assertEqual(self.post({"Host": "evil.example"}), 403)  # a name that points at 127.0.0.1
        self.assertEqual(self.post({"Content-Type": "text/plain", "Origin": f"http://127.0.0.1:{self.port}"}), 400)
        self.assertEqual(self.asked, [])
        self.assertEqual(self.post({"Origin": f"http://localhost:{self.port}"}), 200)
        self.assertEqual(self.asked, [{"key": "pr:1", "why": "no"}])


if __name__ == "__main__":
    unittest.main()
