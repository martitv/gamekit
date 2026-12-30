"""What a commit needs before it is merged or published, and what GitHub's free minutes are used for.

- The whole suite runs on this computer. `gk test` writes the result on the commit as a GitHub status (SUITE), and nobody else does:
  only for a folder with nothing uncommitted, before and after, on that commit, with the newest main in it and every test file counted.
- CI runs one short job for a pull request (.github/workflows/ci.yml).
- `gk land` merges the pull request of this branch when both are green. Anything it cannot read counts as not green.
- Work one sees or hears needs the review gate (gate_check.py).
- Work on speed, memory, size or structure needs its line for "Under the hood" (gdd_hood.py).
- When GitHub has no minutes left, it refuses to start the job and says so on it. Then the suite here is enough.

Standard library only.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ci_scope
import brief_check
import gate_check
import gdd_hood

SUITE = "gk test"  # the name of the status on the commit
FREE_MINUTES = 2000  # a month, private repos on GitHub's free plan
WARN_AT = 0.8
CI_APPEARS = 120.0  # seconds; GitHub makes the run of a pull request a moment after the push
CI_TAKES = 1200.0

Git = Callable[..., str]


class No(Exception):
    """Why it is not merged."""


def run(cmd: list[str], cwd: Path) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise No(f"{' '.join(cmd[:4])}: {(r.stderr or r.stdout).strip()[:400]}")
    return r.stdout.strip()


def api(root: Path, path: str, *args: str) -> dict | list:
    text = run(["gh", "api", f"repos/{{owner}}/{{repo}}/{path}", *args], root)
    return json.loads(text) if text else {}


# ----------------------------------------------------------------- the suite here

def is_ancestor(root: Path, a: str, b: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=root, capture_output=True).returncode == 0


def commit_to_judge(root: Path) -> tuple[str, str]:
    """(commit, ""), or ("", why the result of a suite started now says nothing about a commit)."""
    try:
        if run(["git", "status", "--porcelain"], root):
            return "", "there are changes that are not committed"
        run(["git", "fetch", "-q", "origin", "main"], root)
        head = run(["git", "rev-parse", "HEAD"], root)
    except (No, OSError) as e:
        return "", str(e)
    if not is_ancestor(root, "origin/main", head) and not is_ancestor(root, head, "origin/main"):
        return "", "main has moved on: git merge origin/main"
    return head, ""


def unchanged(root: Path, commit: str) -> bool:
    try:
        return run(["git", "rev-parse", "HEAD"], root) == commit and not run(["git", "status", "--porcelain"], root)
    except (No, OSError):
        return False


def record(shared: Path, commit: str) -> Path:
    return shared / "suite" / f"{commit}.json"


def keep(shared: Path, commit: str, ok: bool, what: str) -> None:
    """The result stays here too: GitHub takes a status only for a commit that was pushed."""
    file = record(shared, commit)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({"state": "success" if ok else "failure", "description": what[:140]}), encoding="utf-8")


def send(root: Path, shared: Path, commit: str) -> bool:
    """Write the kept result on the commit. False: there is none, or GitHub does not have the commit yet."""
    file = record(shared, commit)
    if not file.exists():
        return False
    result = json.loads(file.read_text(encoding="utf-8"))
    try:
        api(root, f"statuses/{commit}", "-f", f"state={result['state']}", "-f", f"context={SUITE}", "-f", f"description={result['description']}")
    except (No, OSError):
        return False
    file.unlink()
    return True


def suite_trouble(root: Path, commit: str) -> str:
    """"" when the whole suite was green on exactly this commit."""
    found = [s for s in api(root, f"commits/{commit}/status?per_page=100").get("statuses", []) if s["context"] == SUITE]
    if not found:
        return f"the whole suite did not run on {commit[:7]}: gk test, with everything committed"
    if found[0]["state"] != "success":
        return f"the suite is red on {commit[:7]}: {found[0].get('description') or ''}"
    return ""


# ----------------------------------------------------------------- CI

def never_started(jobs: list[dict], notes: Callable[[dict], list[str]]) -> bool:
    """GitHub had no minutes for it: every job failed without one step, and GitHub says that it was not started."""
    return bool(jobs) and all(
        j["conclusion"] == "failure" and not j.get("steps") and any("job was not started because" in n for n in notes(j)) for j in jobs)


def wait_for_ci(root: Path, commit: str, say: Callable[[str], None] = print, look: float = 10.0) -> str:
    """"green", or "no minutes". Raises No for everything else."""
    start = time.monotonic()
    while True:
        spent = time.monotonic() - start
        runs = api(root, f"actions/workflows/ci.yml/runs?head_sha={commit}&event=pull_request&per_page=1").get("workflow_runs", [])
        if not runs and spent > CI_APPEARS:
            raise No("CI has no run for this commit. A conflict with main? git merge origin/main, gk test, git push")
        if runs and runs[0]["status"] == "completed":
            break
        if spent > CI_TAKES:
            raise No(f"CI is not done after {CI_TAKES / 60:.0f} minutes: {runs[0]['html_url']}")
        if spent < look:
            say("waiting for CI")
        time.sleep(look)
    last = runs[0]
    if last["conclusion"] == "success":
        return "green"
    jobs = api(root, f"actions/runs/{last['id']}/jobs").get("jobs", [])
    if never_started(jobs, lambda j: [n.get("message") or "" for n in api(root, f"check-runs/{j['id']}/annotations")]):
        return "no minutes"
    raise No(f"CI is {last['conclusion']}: {last['html_url']}")


def gate(root: Path, shared: Path, pull: dict, branch: str) -> int:
    """Raises No when work one sees or hears was judged by nobody but its maker. The ticket whose sound the director has yet to judge, or 0."""
    def git(*args: str) -> str:
        return run(["git", "-c", "core.quotepath=off", *args], root)

    events = gate_check.table_events(root)
    files = gate_check.shown(git, events, "origin/main...HEAD")
    if not files:
        return 0
    tickets = {}
    for n in gate_check.tickets_of(branch, pull["body"]):
        found = json.loads(run(["gh", "issue", "view", str(n), "--json", "labels,comments"], root))
        tickets[n] = {"labels": [label["name"] for label in found["labels"]], "comments": found["comments"]}
    for n in tickets:
        brief = brief_check.brief_of(root, n)
        if brief.exists() and (wrong := brief_check.missing(root, shared.parent / "design" / "media", brief)):
            raise No(f"the reviewer of #{n} could not open what the brief names: {'; '.join(wrong[:3])}. Correct it, then one more round of /review-gate")
        if brief.exists() and (off := brief_check.off_level(root, brief)):
            raise No(f"#{n}: {off}")
    changed = gate_check.last_change(git, events, "origin/main", "HEAD")
    trouble = gate_check.trouble(files, changed, tickets, gate_check.director(git, root, "origin/main", "HEAD", [*tickets, pull["number"]]))
    if trouble:
        raise No(trouble)
    above = gate_check.above_t0(tickets)
    if above and (bare := gate_check.models_without_concept(git, root, "origin/main...HEAD")):
        raise No(f"no concept art behind {', '.join(bare[:4])}: draw it first (/reference), and name its id in the CREDITS.md row, `like-this`. "
                 "A render of our own model is no concept (design/direction.md)")
    if n := gate_check.needs_motion(root, tickets, pull["body"]):
        raise No(f"#{n} is animation: name the footage it was made from in the pull request, `like-this`: real or generated, registered with "
                 "`gk ref add --kind video`, not rejected, no capture of our own (.claude/skills/reference/motion.md)")
    return above[0] if above and any(f.startswith(gate_check.SOUND) for f in files) else 0


def land(root: Path, shared: Path, say: Callable[[str], None] = print) -> None:
    """Merge the pull request of this branch, or raise No."""
    if run(["git", "status", "--porcelain"], root):
        raise No("there are changes that are not committed")
    commit = run(["git", "rev-parse", "HEAD"], root)
    branch = run(["git", "branch", "--show-current"], root)
    if branch in ("", "main"):
        raise No("this is not a task branch")
    pull = json.loads(run(["gh", "pr", "view", branch, "--json", "number,state,headRefOid,baseRefName,title,body"], root))
    if pull["state"] != "OPEN" or pull["baseRefName"] != "main":
        raise No(f"pull request {pull['number']} is {pull['state'].lower()}, into {pull['baseRefName']}")
    if pull["headRefOid"] != commit:
        raise No("the pull request has another commit than this folder: git push")
    run(["git", "fetch", "-q", "origin", "main"], root)
    files = run(["git", "diff", "--name-only", "--no-renames", "origin/main...HEAD"], root).splitlines()
    if trouble := gdd_hood.missing(pull["title"], pull["body"], files):
        raise No(trouble)
    to_hear = gate(root, shared, pull, branch)
    say("review gate: passed, or not needed")
    needs_suite = ci_scope.needs_game(files)
    if needs_suite:
        send(root, shared, commit)
        trouble = suite_trouble(root, commit)
        if trouble:
            raise No(trouble)
        say("suite here: green")
    else:
        say("suite here: not needed, no game test reads what changed")
    ci = wait_for_ci(root, commit, say)
    if ci == "no minutes" and not needs_suite:
        # Nothing at all has looked at this commit.
        send(root, shared, commit)
        trouble = suite_trouble(root, commit)
        if trouble:
            raise No(f"GitHub has no minutes left for CI, and {trouble}")
    say("CI: skipped, GitHub has no minutes left this month. The suite here is enough" if ci == "no minutes" else "CI: green")
    run(["gh", "pr", "merge", str(pull["number"]), "--squash", "--match-head-commit", commit], root)
    state = json.loads(run(["gh", "pr", "view", str(pull["number"]), "--json", "state"], root))["state"]
    if state != "MERGED":
        raise No(f"GitHub did not merge it, it is {state.lower()}")
    say(f"merged: #{pull['number']}")
    if to_hear:
        try:
            run(["gh", "issue", "edit", str(to_hear), "--add-label", "play"], root)
            say(f"#{to_hear} has the label play: how it sounds is the director's to judge")
        except No as e:
            say(f"#{to_hear} needs the label play: {e}")
    try:
        run(["git", "push", "-q", "origin", "--delete", branch], root)
    except No as e:
        say(f"the branch on GitHub is still there: {e}")


# ----------------------------------------------------------------- minutes

def when(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def billed(jobs: list[dict]) -> int:
    """GitHub bills each job by the started minute. One that never ran has no steps."""
    return sum(max(1, math.ceil((when(j["completed_at"]) - when(j["started_at"])).total_seconds() / 60))
               for j in jobs if j.get("steps") and j.get("started_at") and j.get("completed_at"))


def minutes(root: Path, shared: Path, today: dt.date | None = None) -> int:
    """Used this month, worked out from the times of the jobs: GitHub's own number needs a right our login does not have.
    A finished run never changes, so it is asked for once."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    file = shared / "ci_minutes.json"
    try:
        known: dict[str, int] = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}

    def runs_of(day: int) -> list[dict]:  # by the day: GitHub lists no more than 1000 for one question
        out: list[dict] = []
        page = 1
        while True:
            got = api(root, f"actions/runs?created={today.replace(day=day).isoformat()}&per_page=100&page={page}").get("workflow_runs", [])
            out += got
            if len(got) < 100:
                return out
            page += 1

    def cost(r: dict) -> tuple[str, int, bool]:
        key = f"{r['id']}.{r['run_attempt']}"
        if key in known:
            return key, known[key], True
        done = r["status"] == "completed"
        return key, billed(api(root, f"actions/runs/{r['id']}/jobs?filter=all&per_page=100").get("jobs", [])), done

    with ThreadPoolExecutor(8) as pool:
        runs = [r for day in pool.map(runs_of, range(1, today.day + 1)) for r in day]
        costs = list(pool.map(cost, runs))
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({key: n for key, n, done in costs if done}), encoding="utf-8")
    return sum(n for _, n, _ in costs)


def minutes_line(used: int) -> str:
    share = used / FREE_MINUTES
    line = f"CI minutes this month: about {used} of {FREE_MINUTES} ({share:.0%})"
    if share >= 1:
        return f"WARNING {line}. None are left: GitHub does not start CI, `gk land` goes by the suite here"
    return f"WARNING {line}" if share >= WARN_AT else line
