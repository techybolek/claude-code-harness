#!/usr/bin/env python3
"""The deterministic half of /ralph:ship: everything that is not a Workflow call or prose.

  ship.py prepare [spec.md] [--confirm-base]   resolve the spec, resume or create the task, provision the worktree
  ship.py implemented <state> [result.json]    after ralph-flow: log friction, check the task is done, pick the review base
  ship.py reviewed <state> [result.json]       after review-flow-only: report, commit the reviewed state, PR gate
  ship.py pr <state> --title <title>           run the project's PR hook on the reviewed tip

A workflow result is read from the file argument, else from stdin. Each command
prints one JSON object whose "next" says what the caller does now: implement,
review, pr, report, ask or stop. Exit 1 only when the command itself could not
do its job ("error" is set). <state> is the ship.json path that prepare prints;
it carries everything between steps, so the caller retypes nothing.

The guarantees live here, not in the command's prose: review never runs on an
unfinished task, the branch tip equals what the panel judged, and a PR is opened
only for a passed review of exactly that tip.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC_DIRS = ["FEATURE-REQUEST", "BUG-REPORT", "CHORE", "TECHNICAL", "REQUIREMENTS"]
# Dev servers agents leave running in a worktree: they serve a pre-fix build and hold ports.
SERVERS = re.compile(r"ng serve|server_tp|next dev|next-server|next start")


def out(**kw):
    print(json.dumps(kw, indent=2))
    sys.exit(0)


def fail(msg, **kw):
    print(json.dumps({"next": "stop", "error": msg, **kw}, indent=2))
    sys.exit(1)


def run(cmd, cwd=None, stdin=None):
    return subprocess.run([str(c) for c in cmd], cwd=cwd, input=stdin, capture_output=True, text=True)


def git(cwd, *args, check=True):
    r = run(["git", "-C", cwd, *args])
    if check and r.returncode:
        fail(f"git {' '.join(args)} failed in {cwd}: {r.stderr.strip()}")
    return r.stdout.strip()


def load_state(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError) as e:
        fail(f"cannot read state file {path}: {e}. Run `ship.py prepare` first.")


def save_state(state):
    p = Path(state["state"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=2) + "\n")


def load_result(argv):
    """A workflow's result object, from a file or stdin; unwraps a task output file's {"result": {...}}."""
    text = Path(argv[0]).read_text() if argv else sys.stdin.read()
    dec, obj = json.JSONDecoder(), None
    for i, ch in enumerate(text):
        if ch == "{":
            try:
                obj, _ = dec.raw_decode(text[i:])
                break
            except ValueError:
                continue
    if not isinstance(obj, dict):
        fail("no JSON object in the workflow result")
    if isinstance(obj.get("result"), dict) and "outcome" not in obj and "status" not in obj:
        obj = obj["result"]
    return obj


def log_friction(state, entries):
    """Non-fatal: /harness:steward reads this log, a ship never fails over it."""
    entries = entries or []
    if entries:
        run([sys.executable, HERE.parent / "steward" / "friction-log.py", state["task"], state["projectRoot"]], stdin=json.dumps(entries))
    f = state.setdefault("friction", {"harness": 0, "project": 0})
    for e in entries:
        if e.get("scope") in f:
            f[e["scope"]] += 1


# ---------- prepare ----------

def find_task(root, spec_rel):
    """The task already started for this spec, in the main checkout or any linked worktree
    (with tracked SPEC/ a task lives only in its worktree until merged)."""
    checkouts = [l[len("worktree "):] for l in git(root, "worktree", "list", "--porcelain").splitlines() if l.startswith("worktree ")]
    for co in checkouts:
        for pat in ("SPEC/ACTIVE/*/tasks.md", "SPEC/ARCHIVE/*/tasks.md", "SPEC/ACTIVE/*/plan.md", "SPEC/ARCHIVE/*/plan.md"):
            for f in sorted(Path(co).glob(pat)):
                try:
                    if spec_rel in f.read_text(errors="replace"):
                        return Path(co), f.parent.parent.name, f.parent.name
                except OSError:
                    pass
    return None


def task_name(spec):
    stem = re.sub(r"[-_]\d{4}-\d{2}-\d{2}$", "", Path(spec).stem)
    words = [w for w in re.split(r"[^a-z0-9]+", stem.lower()) if w]
    return "-".join(words[:4]) or "task"


def prepare(argv):
    confirm = "--confirm-base" in argv
    arg = " ".join(a for a in argv if a != "--confirm-base").strip()
    cwd = Path.cwd()
    if git(cwd, "rev-parse", "--path-format=absolute", "--git-dir") != git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"):
        fail("Run /ralph:ship from the main checkout, not a worktree.")
    root = Path(git(cwd, "rev-parse", "--show-toplevel"))
    base = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if base == "HEAD":
        fail("The main checkout is on a detached HEAD; check out the branch to ship into.")
    default = git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", check=False).removeprefix("origin/")
    if default and base != default and not confirm:
        out(next="ask", question=f"The main checkout is on `{base}`, not the default branch `{default}`. Ship into `{base}`? The PR will target it.",
            onYes="re-run prepare with --confirm-base")

    # Spec: an explicit .md, else the newest under SPEC/. A description is never guessed into a spec.
    if arg:
        p = Path(arg).expanduser()
        p = p if p.is_absolute() else cwd / p
        if p.suffix != ".md":
            fail(f"No spec exists for: {arg}. Run /spec:refine on it first, then /ralph:ship <that .md>.")
    else:
        specs = [f for d in SPEC_DIRS for f in (root / "SPEC" / d).glob("*.md")]
        if not specs:
            fail("No spec found under SPEC/.")
        p = max(specs, key=lambda f: f.stat().st_mtime)
    try:
        spec_rel = str(p.resolve().relative_to(root.resolve())) if p.exists() else str(Path(os.path.abspath(p)).relative_to(root))
    except ValueError:
        fail(f"The spec must be inside {root}: {p}")

    setup = HERE / "worktree-setup.sh"
    tracked = bool(git(root, "ls-files", "SPEC").splitlines()[:1])
    hit = find_task(root, spec_rel)
    if hit and hit[1] == "ARCHIVE":
        fail(f"`{spec_rel}` already shipped as `{hit[2]}`.")
    if not hit and not p.exists():
        fail(f"No such spec: {spec_rel}")

    def provision(task):
        r = subprocess.run([str(setup), str(root), task], stdout=subprocess.PIPE, text=True)  # its log goes to stderr
        wt = (r.stdout.strip().splitlines() or [""])[-1]
        if r.returncode or not wt:
            fail(f"worktree-setup.sh failed for {task}")
        return Path(wt)

    if hit:
        docs, _, task = hit
        wt = provision(task)
    else:
        r = run([HERE.parent / "next-task-number.sh", root])
        num = (r.stdout.strip().splitlines() or [""])[-1]
        if r.returncode or not re.fullmatch(r"\d{4}", num):
            fail(f"next-task-number.sh failed: {r.stderr.strip() or r.stdout.strip()}")
        task = f"{num}-{task_name(spec_rel)}"
        wt = provision(task)
        # Tracked SPEC/: the docs live on the feature branch only. A commit on the base branch
        # could never fast-forward after a squash merge, and untracked task files in the main
        # checkout would block the pull that brings the merged folder.
        docs = wt if tracked else root
        folder = docs / "SPEC" / "ACTIVE" / task
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "tasks.md").write_text(f"# Tasks — {task}\n\n**Source spec:** `{spec_rel}`\n")
        if tracked:
            if run(["git", "-C", root, "ls-files", "--error-unmatch", spec_rel]).returncode:
                (wt / spec_rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / spec_rel, wt / spec_rel)
                (root / spec_rel).unlink()
            git(wt, "add", f"SPEC/ACTIVE/{task}", spec_rel)
            git(wt, "commit", "-q", "-m", f"docs(spec): start {task}")

    state = {
        "state": str(wt / ".runs" / task / "ship.json"),
        "projectRoot": str(root), "baseBranch": base, "specRel": spec_rel, "task": task,
        "branch": f"ralph/{task}", "worktree": str(wt), "docsRoot": str(docs), "resumed": bool(hit),
    }
    save_state(state)
    spec_file = wt / spec_rel if (wt / spec_rel).exists() else root / spec_rel
    mtime = datetime.fromtimestamp(spec_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if spec_file.exists() else "?"
    out(next="implement",
        say=f"Resuming: {task} ({spec_rel}) from {base}" if hit else f"Shipping: {spec_rel} (modified {mtime}) from {base}",
        workflow="ralph-flow",
        args={"projectRoot": str(root), "docsRoot": str(docs), "taskDir": task, "worktreePath": str(wt), "maxIterations": 20},
        state=state["state"], worktree=str(wt))


# ---------- implemented ----------

def implemented(argv):
    state = load_state(argv[0])
    res = load_result(argv[1:])
    outcome = res.get("outcome")
    if not outcome:
        fail(f"not a ralph-flow result: {res.get('reason') or 'no outcome field'}")
    log_friction(state, res.get("friction"))
    state["implement"] = {"outcome": outcome, "iterations": res.get("iterations")}
    save_state(state)
    resume = f"/ralph:ship {state['specRel']}"
    if outcome != "all_done":
        out(next="stop", outcome=outcome, blockedReason=res.get("blockedReason"), tell=res.get("next"), resume=resume,
            history=[f"iter {h.get('iteration')}: {h.get('status')} — {h.get('summary')}" for h in res.get("history", [])])

    wt = state["worktree"]
    # The tree can change between the workflow's own done check and now, so check again before review.
    r = run([HERE / "check-done.sh", wt, state["docsRoot"], state["task"]])
    if r.returncode:
        try:
            problems = json.loads(r.stdout)["problems"]
        except (ValueError, KeyError):
            problems = [r.stderr.strip() or r.stdout.strip() or "check-done.sh gave no result"]
        out(next="stop", outcome="not_done", problems=problems, resume=resume)
    # Ralph commits every iteration, so the review must cover the branch since it left the base;
    # without a base the panel would pass on an empty uncommitted diff.
    base_ref = git(wt, "merge-base", state["baseBranch"], "HEAD", check=False)
    if not base_ref:
        fail(f"no merge-base between {state['baseBranch']} and {state['branch']}: nothing to review against")
    spec = Path(wt) / state["specRel"]
    if not spec.exists():
        spec = Path(state["projectRoot"]) / state["specRel"]
    state.update(baseRef=base_ref, specPath=str(spec))
    save_state(state)
    out(next="review", workflow="review-flow-only",
        args={"specPath": str(spec), "repoRoot": wt, "baseRef": base_ref, "validate": "off"})


# ---------- reviewed ----------

def kill_servers(wt):
    for p in Path("/proc").glob("[0-9]*"):
        pid = int(p.name)
        if pid in (os.getpid(), os.getppid()):
            continue
        try:
            cwd = os.readlink(p / "cwd")
            cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            if (cwd == wt or cwd.startswith(wt + "/")) and SERVERS.search(cmd):
                os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def find_hook(state):
    root = state["projectRoot"]
    for h in (Path(root) / ".claude" / "scripts" / "ralph-pr-hook.sh", HERE / "pr-hooks" / (root.replace("/", "-") + ".sh")):
        if h.is_file() and os.access(h, os.X_OK):
            return str(h)
    return None


def summary(state, pr):
    rv, im = state.get("review", {}), state.get("implement", {})
    wt, fr = state["worktree"], state.get("friction", {})
    commits = git(wt, "rev-list", "--count", f"{state['baseRef']}..HEAD", check=False) if state.get("baseRef") else "?"

    def lst(xs):
        return "".join(f"\n  - {x}" for x in xs) if xs else " None"
    n = rv.get("counts", {})
    return "\n".join([
        "## Ship summary",
        f"- Spec: {state['specRel']}",
        f"- Task: {state['task']}  ·  Branch: {state['branch']}  ·  Worktree: {wt}",
        f"- Implement: {im.get('iterations', '?')} iterations, {commits} commits",
        f"- Review: {rv.get('review', 'not run')}  (fixed {n.get('fixed', 0)} · rejected {n.get('rejected', 0)} · declined {n.get('declined', 0)})  ·  Re-test: {rv.get('retest', 'n/a')}",
        f"- Declined (real, left unfixed):{lst(rv.get('declined'))}",
        f"- Plan deviations — HUMAN RULING REQUIRED:{lst(rv.get('planDeviations'))}",
        f"- Unresolved:{lst(rv.get('unresolved'))}",
        *([f"- Re-test issues: {rv['retestIssues']}"] if rv.get("retestIssues") else []),
        f"- Friction: {fr.get('harness', 0) + fr.get('project', 0)} logged ({fr.get('harness', 0)} harness · {fr.get('project', 0)} project) — ~/.claude/state/friction.jsonl",
        f"- Findings report: {rv.get('report') or 'not written'}",
        f"- PR: {pr}",
        f"- Next: review and merge the PR (no PR → inspect and merge `{state['branch']}` from the main checkout), then",
        f"  `~/.claude/scripts/ralph/cleanup-merged.sh {state['projectRoot']}`: for every merged ralph PR it removes the",
        "  worktree and branches and archives the task folder (commit + push with tracked `SPEC/`).",
    ])


def reviewed(argv):
    state = load_state(argv[0])
    if not state.get("baseRef"):
        fail("no review base recorded: run `ship.py implemented` first")
    res = load_result(argv[1:])
    if "review" not in res or "status" not in res:
        fail(f"not a review-flow-only result: {res.get('reason') or 'no review field'}")
    log_friction(state, res.get("friction"))
    wt, task = state["worktree"], state["task"]

    # Report first so that, with tracked SPEC/, it is committed with the reviewed state. Non-fatal.
    report = Path(state["docsRoot"]) / "SPEC" / "ACTIVE" / task / "review-findings.md"
    r = run([sys.executable, HERE / "write-review-report.py", report, task, state["branch"], state["baseBranch"], state["baseRef"],
             datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")], stdin="REVIEW_VERDICT: " + json.dumps(res))

    # The panel judged the whole diff vs baseRef, tracked and untracked alike, so the tip must equal it.
    run(["git", "-C", wt, "add", "-A", "--", ":!.runs"])  # exits 1 when .runs is ignored; the add still happens
    if run(["git", "-C", wt, "diff", "--cached", "--quiet"]).returncode:
        git(wt, "commit", "-q", "-m", "fix(review): apply review-flow-only panel findings")
    dirty = git(wt, "status", "--porcelain")
    kill_servers(wt)

    passed = res["status"] == "COMPLETE" and str(res["review"]).startswith("PASS")
    state["review"] = {
        "status": res["status"], "review": res["review"], "retest": res.get("retest"), "retestIssues": res.get("retestIssues"),
        "passed": passed and not dirty, "sha": git(wt, "rev-parse", "HEAD"), "report": str(report) if r.returncode == 0 else None,
        "counts": {k: len(res.get(k) or []) for k in ("fixed", "rejected", "declined")},
        "declined": res.get("declined") or [], "planDeviations": res.get("planDeviations") or [],
        "unresolved": res.get("unresolvedFindings") or [],
    }
    save_state(state)
    if dirty:
        fail("the worktree is not clean after the review commit, so the tip does not equal what the panel judged", dirty=dirty.splitlines()[:10])
    hook = find_hook(state)
    if not passed:
        out(next="report", summary=summary(state, f"not opened — review ended {res['status']}: {res['review']}"))
    if not hook:
        out(next="report", summary=summary(state, f"not opened — no PR hook for this project; `{state['branch']}` stays local"))
    spec_title = next((l[2:].strip() for l in Path(state["specPath"]).read_text(errors="replace").splitlines() if l.startswith("# ")), "")
    ship_html = (Path(wt) / ".runs" / task if state["docsRoot"] == wt else Path(state["projectRoot"]) / "SPEC" / "ACTIVE" / task) / "ship.html"
    out(next="pr", specTitle=spec_title, shipHtml=str(ship_html), report=state["review"]["report"],
        diffStat=git(wt, "diff", "--stat", state["baseRef"], check=False).splitlines()[-40:])


# ---------- pr ----------

def pr(argv):
    state = load_state(argv[0])
    if "--title" not in argv or argv.index("--title") + 1 >= len(argv):
        fail("usage: ship.py pr <state> --title <title>")
    title = argv[argv.index("--title") + 1]
    rv, wt = state.get("review") or {}, state["worktree"]
    if not rv.get("passed"):
        fail("no passed review recorded for this task: a PR is opened only for a reviewed, passing branch")
    if git(wt, "rev-parse", "HEAD") != rv["sha"] or git(wt, "status", "--porcelain"):
        fail("the worktree changed since the review, so the tip is not what the panel judged; re-run the review")
    hook = find_hook(state)
    if not hook:
        fail("no executable PR hook for this project")
    r = run([hook, wt, state["branch"], state["baseBranch"], title, rv.get("report") or "", state["specPath"]])
    lines = [l for l in r.stderr.splitlines() if re.match(r"(PASS|FAIL|WARN)\b", l)]
    url = (r.stdout.strip().splitlines() or [""])[-1]
    if r.returncode or not url:
        out(next="report", hookFailed=True, hookLines=lines, hookStderr=r.stderr.strip().splitlines()[-20:],
            summary=summary(state, "not opened — the PR hook failed (the review commit stands; `ship.py pr` can be re-run)"))
    out(next="report", hookLines=lines, summary=summary(state, url))


if __name__ == "__main__":
    cmds = {"prepare": prepare, "implemented": implemented, "reviewed": reviewed, "pr": pr}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds or (sys.argv[1] != "prepare" and len(sys.argv) < 3):
        sys.exit(__doc__)
    cmds[sys.argv[1]](sys.argv[2:])
