#!/usr/bin/env python3
"""Offline eval of the review panel: run the 3 codex lens panelists over past diffs
and score which known bugs they find.

Usage:
  run-eval.py [--cases ID,ID] [--reviewer codex|fireworks] [--out DIR]

For each case in cases.json: clone the repo (--shared, so the source repo is not
touched) at `head`, run run-panelist.py once per lens with --base-ref `base`,
then ask a Claude judge which known bugs the findings describe.

Scope: the panel only (no adjudicator, no fixes). The adjudicator is judged
separately because it can only keep what the panel finds.

Writes DIR/<case>/panel-<lens>.json, DIR/<case>/grade.json and DIR/summary.json.
A panel file that already exists is reused, so a crashed run can be resumed
with the same --out.
"""
import argparse, json, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PANELIST = os.path.expanduser("~/.claude/scripts/review/run-panelist.py")
LENSES = ["correctness", "resilience", "tests"]
JUDGE_MODEL = "sonnet"

JUDGE_PROMPT = """You grade a code-review panel against an answer key.

KNOWN BUGS (the answer key):
{defects}

PANEL FINDINGS (numbered; severity in brackets):
{findings}

For each known bug, decide whether any finding describes the SAME defect: same
code location or behaviour and the same failure, even if worded differently. A
finding that only touches the same file for a different reason does not count.

Then list the numbers of BLOCKING findings that match no known bug.

Reply with JSON only, no prose:
{{"bugs": [{{"id": "<bug id>", "match": "blocking"|"nit"|"none", "finding": <number or null>, "why": "<one line>"}}],
  "unmatched_blocking": [<numbers>]}}"""


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def run_panelist(case, clone, lens, reviewer, path):
    if os.path.exists(path):
        return json.load(open(path))
    repo = os.path.expanduser(case["repo"])
    specs = [os.path.join(repo, s) for s in case["spec"]]
    cmd = ["python3", PANELIST, "--policy", "code", "--repo", clone, "--plan", specs[0],
           "--plan-is-spec", "--spec", specs[-1], "--base-ref", case["base"], "--lens", lens,
           "--reviewer", reviewer]
    t = time.time()
    try:
        r = sh(cmd, input='{"notes": []}', timeout=1300)
        res = json.loads(r.stdout)
    except subprocess.TimeoutExpired:
        res = {"verdict": "UNAVAILABLE", "blocking": [], "nits": [], "reason": "timed out after 1300 s"}
    except json.JSONDecodeError:
        res = {"verdict": "UNAVAILABLE", "blocking": [], "nits": [], "reason": (r.stderr or r.stdout)[-2000:]}
    res["seconds"] = round(time.time() - t)
    json.dump(res, open(path, "w"), indent=2)
    return res


def judge(case, panel):
    findings = []
    for lens, res in panel.items():
        findings += [("blocking", lens, f) for f in res.get("blocking", [])]
        findings += [("nit", lens, f) for f in res.get("nits", [])]
    if not case["defects"]:
        n = sum(1 for s, _, _ in findings if s == "blocking")
        return {"bugs": [], "unmatched_blocking": list(range(1, n + 1)), "findings": findings}
    if not findings:
        return {"bugs": [{"id": d["id"], "match": "none", "finding": None, "why": "no findings"}
                         for d in case["defects"]], "unmatched_blocking": [], "findings": findings}
    defects = "\n".join(f"- {d['id']}: {d['bug']} (at {', '.join(d['files'])})" for d in case["defects"])
    numbered = "\n\n".join(f"{i}. [{s}, {lens}] {f}" for i, (s, lens, f) in enumerate(findings, 1))
    prompt = JUDGE_PROMPT.format(defects=defects, findings=numbered)
    raw = ""
    for _ in range(2):
        try:
            r = sh(["claude", "-p", "--model", JUDGE_MODEL, "--tools", "", "--output-format", "json"],
                   input=prompt, timeout=600)
            raw = r.stdout
            text = json.loads(r.stdout)["result"]
            g = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
            got = {b["id"] for b in g["bugs"]}
            if got == {d["id"] for d in case["defects"]}:
                g["findings"] = findings
                return g
        except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError, AttributeError, TypeError):
            pass
    return {"error": "judge gave no valid answer", "raw": raw[-2000:], "findings": findings}


def run_case(case, out, reviewer):
    d = os.path.join(out, case["id"])
    os.makedirs(d, exist_ok=True)
    repo = os.path.expanduser(case["repo"])
    with tempfile.TemporaryDirectory(prefix=f"eval-{case['id']}-") as tmp:
        clone = os.path.join(tmp, "repo")
        r = sh(["git", "clone", "-q", "--shared", "--no-checkout", repo, clone])
        if r.returncode == 0:
            r = sh(["git", "-C", clone, "checkout", "-q", "--detach", case["head"]])
        if r.returncode != 0:
            return {"id": case["id"], "error": "clone failed: " + r.stderr.strip()}
        with ThreadPoolExecutor(len(LENSES)) as ex:
            futs = {l: ex.submit(run_panelist, case, clone, l, reviewer, os.path.join(d, f"panel-{l}.json"))
                    for l in LENSES}
            panel = {l: f.result() for l, f in futs.items()}
    up = [l for l, p in panel.items() if p.get("verdict") != "UNAVAILABLE"]
    g = judge(case, {l: panel[l] for l in up})
    json.dump(g, open(os.path.join(d, "grade.json"), "w"), indent=2)
    bugs = g.get("bugs", [])
    return {"id": case["id"], "panel_up": f"{len(up)}/{len(LENSES)}",
            "bugs": len(case["defects"]),
            "found_blocking": sum(b["match"] == "blocking" for b in bugs),
            "found_nit": sum(b["match"] == "nit" for b in bugs),
            "missed": [b["id"] for b in bugs if b["match"] == "none"],
            "unmatched_blocking": len(g.get("unmatched_blocking", [])),
            **({"error": g["error"]} if "error" in g else {})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", help="comma-separated case ids (default: all)")
    ap.add_argument("--reviewer", choices=["codex", "fireworks"], default="codex")
    ap.add_argument("--out", default=os.path.join(HERE, "runs", time.strftime("%Y%m%d-%H%M%S")))
    a = ap.parse_args()
    cases = json.load(open(os.path.join(HERE, "cases.json")))["cases"]
    if a.cases:
        want = a.cases.split(",")
        unknown = set(want) - {c["id"] for c in cases}
        if unknown:
            sys.exit(f"unknown case ids: {sorted(unknown)}")
        cases = [c for c in cases if c["id"] in want]
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for c in cases:
        print(f"[{time.strftime('%H:%M:%S')}] {c['id']} ...", file=sys.stderr, flush=True)
        rows.append(run_case(c, a.out, a.reviewer))
        print(json.dumps(rows[-1]), file=sys.stderr, flush=True)
    total = sum(r.get("bugs", 0) for r in rows)
    found = sum(r.get("found_blocking", 0) for r in rows)
    summary = {"reviewer": a.reviewer, "cases": rows,
               "recall_blocking": f"{found}/{total}",
               "found_as_nit": sum(r.get("found_nit", 0) for r in rows),
               "unmatched_blocking": sum(r.get("unmatched_blocking", 0) for r in rows)}
    json.dump(summary, open(os.path.join(a.out, "summary.json"), "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
