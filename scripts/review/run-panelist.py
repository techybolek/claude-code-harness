#!/usr/bin/env python3
"""Run one review panelist (codex, Claude Code, or a Fireworks model through pi) and print its findings as JSON.

Why a script: the reviewer prompt, the -C repo path and the parsing of the
"### Review" report must be exact every time. A wrapper agent composing them by
hand could drop a finding or review the wrong repo (a false PASS).

Usage:
  run-panelist.py --policy code|plan --repo DIR --plan FILE
                  [--lens KEY | --rereview N] [--spec FILE] [--plan-is-spec]
                  [--base-ref REF] [--reviewer codex|claude|fireworks] [--model M]
  stdin (optional): {"notes": ["markdown block appended to the prompt", ...]}

Output (stdout, one JSON object):
  {verdict: PASS|NEEDS_WORK|UNAVAILABLE, blocking: [], nits: [], claims: [],
   command: "...", reason?: "..."}
Plan deviations are returned inside `blocking`, each prefixed "PLAN-DEVIATION:".
"""
import argparse, json, os, re, shlex, subprocess, sys, tempfile

POLICY_DIR = os.path.expanduser("~/.claude/scripts/review/prompts")
POLICY_FILES = {"code": "CODE_REVIEW_POLICY.md", "plan": "PLAN_REVIEW_POLICY.md"}
TIMEOUT_S = 580  # under the caller's 600 s Bash timeout

REALISM_RULE = ("Realism floor: a blocking finding's failure scenario must be reachable by a realistic actor "
                "through the app's actual entry points — the UI as built or the documented API contract. "
                "Scenarios requiring inputs the UI cannot produce, concurrency the deployment does not actually "
                "exhibit, or data magnitudes outside the domain's real ranges are nits. Rigor machinery (locks, "
                "concurrency proofs, fault injection, extra precision handling) is warranted only where the "
                "spec/plan explicitly asks for it — an unrequested rigor upgrade is a nit, never blocking.")
SEVERITY_FLOOR = ("Severity floor for this re-review round: report as blocking ONLY defects with a concrete failure "
                  "scenario — a specific input or state under which the code produces wrong results, crashes, or a "
                  "test passes/fails falsely. Changes that merely make a test, wait, or check more rigorous, "
                  "exhaustive, or precise without such a scenario are nits.")


def out(obj):
    print(json.dumps(obj, ensure_ascii=False))
    sys.exit(0)


def unavailable(reason, command=""):
    out({"verdict": "UNAVAILABLE", "blocking": [], "nits": [], "claims": [], "command": command, "reason": reason})


def load_policy(mode):
    text = open(os.path.join(POLICY_DIR, POLICY_FILES[mode])).read()
    m = re.search(r"^## Reviewer prompt\n.*?^```\n(.*?)^```\s*$", text, re.S | re.M)
    if not m:
        sys.exit(f"policy drift: no fenced reviewer prompt under '## Reviewer prompt' in {POLICY_FILES[mode]}")
    lenses = dict(re.findall(r"^\| `([a-z-]+)` \| (.+?) \|\s*$", text, re.M))
    if not lenses:
        sys.exit(f"policy drift: no lens rows in {POLICY_FILES[mode]}")
    return m.group(1), lenses


def compose_code(prompt, a):
    scope = (f"all changes since {a.base_ref} (committed and uncommitted)" if a.base_ref
             else "the uncommitted changes")
    prompt = prompt.replace("the uncommitted changes{ implementing the plan at {plan-file-path}}",
                            f"{scope} implementing the plan at {a.plan}")
    diff = (f"Run `git diff {a.base_ref}` (working tree vs base; never bare `git diff`)" if a.base_ref
            else "Run `git diff`")
    prompt = prompt.replace("Run `git diff` — or, when a baseRef is set, `git diff {baseRef}` (working tree vs base) —",
                            diff)
    if a.plan_is_spec:
        prompt = prompt.replace("the scope boundary and acceptance gate for THIS diff.",
                                "the scope boundary and acceptance gate for THIS diff. It is the spec itself (there is "
                                "no separate plan): its Acceptance Criteria stand in for the \"Done when\" criteria and "
                                "its Hard Invariants for the plan's invariants.")
    prompt = prompt.replace("{plan-file-path}", a.plan)
    if a.spec:
        prompt = prompt.replace("{spec-file-path}", a.spec).replace("{If a spec file exists:} ", "")
    else:
        prompt = re.sub(r"^- \*\*Spec\*\* \(\{spec-file-path\}\).*\n", "", prompt, flags=re.M)
        prompt = re.sub(r" \{If a spec file exists:\}[^\n]*", "", prompt)
    return prompt.replace("{If a plan file exists:} ", "")


def compose(a):
    prompt, lenses = load_policy(a.policy)
    if a.policy == "code":
        prompt = compose_code(prompt, a)
    else:
        prompt = prompt.replace("{plan-file-path}", a.plan)
    left = re.findall(r"\{(?:plan-file-path|spec-file-path|baseRef|If [^}]*)\}", prompt)
    if left:
        sys.exit(f"policy drift: unfilled placeholders {sorted(set(left))} — update compose() for the new policy text")

    what = "proposal" if a.policy == "plan" else "diff"
    if a.lens:
        if a.lens not in lenses:
            sys.exit(f"unknown lens {a.lens!r}; policy has {sorted(lenses)}")
        prompt += (f"\n\n## Your lens\nYou are one of {len(lenses)} parallel independent reviewers of the same {what}. "
                   f"Run ALL the angles above, but dig deepest on the `{a.lens}` lens:\n{lenses[a.lens]}\n"
                   "Report every blocking finding you see, regardless of lens.")
    else:
        prompt += (f"\n\n## Your role\nYou are the single round-{a.rereview} re-reviewer verifying the {what} after a "
                   "fix round. Run ALL the lens angles in one coherent pass:\n"
                   + "\n".join(f"- `{k}`: {v}" for k, v in lenses.items())
                   + f"\n\n{SEVERITY_FLOOR}")
    if a.policy == "code":
        prompt += f"\n\n{REALISM_RULE}"
    for note in a.notes:
        prompt += f"\n\n{note.strip()}"
    if a.reviewer == "fireworks":
        prompt = ("NOTE: the diff under review is in the patch file attached after this prompt. You have read, grep and "
                  "list tools over the repo but NO shell: do not run git or tests; read surrounding code with your "
                  "tools. Wherever the instructions say to run `git diff` or `git status`, use the attached patch.\n\n"
                  + prompt)
    return prompt + "\n\nReport in the exact \"### Review\" format above."


SECTIONS = ("verdict", "angles checked", "claims", "blocking", "plan deviations", "nits")
# A section heading in any of the shapes reviewers use: **Blocking:**, **Blocking**:, **Blocking (2):**,
# #### Blocking, Blocking: — but only for the known names, so a bold label inside a finding
# (**Fix:**, **Scenario:**) stays part of that finding.
HEADING = re.compile(r"^(?:#{1,6}[ \t]*)?\**[ \t]*(" + "|".join(SECTIONS) + r")[ \t]*(?:\([^)\n]*\))?[ \t]*\**[ \t]*(:)?[ \t]*\**[ \t]*(.*)$", re.I)
MARKER = re.compile(r"^([ \t]*)(?:\d+[.)]|[-*+])[ \t]+(.*)$")


def is_none(text):
    """'None', 'None found.', '*None*', 'N/A' … — but not a real finding that starts with 'None of'."""
    return bool(re.match(r"^\W*(none|n/?a)\b", text, re.I)) and not re.search(r"\S+:\d+", text) and len(text) < 120


def items(body):
    """Split a section into findings: a new one starts only at the first marker's indent;
    deeper bullets and fenced code stay inside the finding they belong to."""
    found, cur, base, fence = [], None, None, False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            fence = not fence
        m = None if fence else MARKER.match(line)
        if m and (base is None or len(m.group(1).expandtabs()) <= base):
            base = len(m.group(1).expandtabs()) if base is None else base
            if cur is not None:
                found.append(cur.strip())
            cur = m.group(2)
        elif line.strip():
            cur = (cur + " " if cur is not None else "") + line.strip()
    if cur is not None:
        found.append(cur.strip())
    return [f for f in found if f and not is_none(f)]


def parse(text):
    heads = list(re.finditer(r"^### Review[ \t]*$", text, re.M))  # the heading line, not the phrase in a finding
    if not heads:
        return None
    sections, cur = {}, None
    for line in text[heads[-1].start():].splitlines()[1:]:
        m = HEADING.match(line)
        if m and (m.group(2) or line.lstrip().startswith("#")):
            cur = m.group(1).lower()
            sections[cur] = m.group(3) + "\n"
        elif cur:
            sections[cur] += line + "\n"
    v = re.search(r"\b(PASS|NEEDS_WORK)\b", sections.get("verdict", ""))
    if not v:
        return None
    blocking = items(sections.get("blocking", ""))
    deviations = [d if d.startswith("PLAN-DEVIATION") else f"PLAN-DEVIATION: {d}"
                  for d in items(sections.get("plan deviations", ""))]
    verdict = v.group(1)
    if verdict == "NEEDS_WORK" and not blocking and not deviations:
        return None  # findings exist but none were read: report UNAVAILABLE, never a silent PASS
    if (blocking or deviations) and verdict == "PASS":
        # A listed finding outranks the stated verdict; deviations must reach the
        # adjudicator, which escalates them for a human ruling.
        verdict = "NEEDS_WORK"
    return {"verdict": verdict, "blocking": blocking + deviations,
            "nits": items(sections.get("nits", "")), "claims": items(sections.get("claims", ""))}


def run(argv, stdin_text, cwd=None):
    for attempt in (1, 2):
        try:
            p = subprocess.run(argv, input=stdin_text, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=cwd)
        except subprocess.TimeoutExpired:
            return None, f"timed out after {TIMEOUT_S}s"
        except FileNotFoundError:
            return None, f"{argv[0]} not installed"
        if p.returncode == 0:
            return p, None
        err = (p.stderr or p.stdout).strip()[-400:]
    return None, f"exit {p.returncode} twice: {err}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", choices=["code", "plan"], required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--plan", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--lens")
    g.add_argument("--rereview", type=int, metavar="ROUND")
    ap.add_argument("--spec")
    ap.add_argument("--plan-is-spec", action="store_true")
    ap.add_argument("--base-ref")
    ap.add_argument("--reviewer", choices=["codex", "claude", "fireworks"], default="codex")
    ap.add_argument("--model")
    ap.add_argument("--print-prompt", action="store_true", help="print the composed prompt and exit")
    a = ap.parse_args()
    a.notes = json.loads(sys.stdin.read() or "{}").get("notes", []) if not sys.stdin.isatty() else []
    if not os.path.isdir(a.repo):
        sys.exit(f"--repo {a.repo} is not a directory")

    prompt = compose(a)
    if a.print_prompt:
        print(prompt)
        return

    tmp = tempfile.mkdtemp(prefix="panelist-")
    out_file = os.path.join(tmp, "review.md")
    if a.reviewer == "codex":
        argv = ["codex", "exec"] + (["-m", a.model] if a.model else []) + \
               ["--sandbox", "read-only", "--ephemeral"] + (["--skip-git-repo-check"] if a.policy == "plan" else []) + \
               ["-C", a.repo, "-o", out_file, "-"]
        p, err = run(argv, prompt)
        command = shlex.join(argv)
        text = open(out_file).read() if p and os.path.exists(out_file) else ""
    elif a.reviewer == "claude":
        # Read-only: dontAsk denies every tool call not allowed below; no user settings or hooks load.
        ro_git = [f"Bash(git {c}:*)" for c in ("diff", "status", "log", "show")]
        argv = ["claude", "-p", "--no-session-persistence", "--setting-sources", "", "--permission-mode", "dontAsk",
                "--tools", "Read,Grep,Glob,Bash", "--allowedTools", "Read", "Grep", "Glob", *ro_git] + \
               (["--model", a.model] if a.model else [])
        p, err = run(argv, prompt, cwd=a.repo)
        command = f"cd {shlex.quote(a.repo)} && " + shlex.join(argv)
        text = p.stdout if p else ""
    else:
        if not a.model:
            sys.exit("--reviewer fireworks needs --model")
        prompt_file, patch_file = os.path.join(tmp, "prompt.md"), os.path.join(tmp, "diff.patch")
        open(prompt_file, "w").write(prompt)
        git = ["git", "-C", a.repo]
        diff = subprocess.run(git + ["diff", a.base_ref or "HEAD"], capture_output=True, text=True).stdout
        if not a.base_ref:
            untracked = subprocess.run(git + ["ls-files", "--others", "--exclude-standard"],
                                       capture_output=True, text=True).stdout.split()
            for f in untracked:
                try:
                    diff += f"\n=== untracked: {f}\n" + open(os.path.join(a.repo, f), errors="replace").read()
                except OSError:
                    pass
        open(patch_file, "w").write(diff)
        argv = ["pi", "--provider", "fireworks", "--model", f"accounts/fireworks/models/{a.model}", "--no-session",
                "-t", "read,grep,list", "-p", f"@{prompt_file}", f"@{patch_file}"]
        p, err = run(argv, "", cwd=a.repo)  # empty stdin: pi blocks on an open one
        command = f"cd {shlex.quote(a.repo)} && " + shlex.join(argv)
        text = p.stdout if p else ""
    if err and not text:
        unavailable(err, command)
    result = parse(text)
    if result is None:
        unavailable(f"no parseable '### Review' block in the output ({len(text)} chars)", command)
    out({**result, "command": command})


if __name__ == "__main__":
    main()
