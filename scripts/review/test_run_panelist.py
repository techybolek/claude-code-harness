#!/usr/bin/env python3
"""Checks run-panelist.py's report parser and prompt composer. exit 0 = all expectations met.
Pure text in, JSON out: no codex call (the live path was checked by running the workflows)."""
import importlib.util, os, subprocess, sys

sys.dont_write_bytecode = True  # before the import below: leave no __pycache__ behind
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rp", os.path.join(HERE, "run-panelist.py"))
rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)

CASES = [
    ("numbered findings, continuation line",
     "x\n### Review\n**VERDICT:** NEEDS_WORK\n**Blocking:**\n1. a.ts:1 — bug\n   more\n2. b.ts:2 — bug\n**Plan deviations:** None\n**Nits:**\n1. naming\n",
     {"verdict": "NEEDS_WORK", "blocking": ["a.ts:1 — bug more", "b.ts:2 — bug"], "nits": ["naming"]}),
    ("deviation-only PASS becomes NEEDS_WORK, label added",
     "### Review\n**VERDICT:** PASS\n**Blocking:** None\n**Plan deviations:**\n1. c.ts — x vs y\n**Nits:** None\n",
     {"verdict": "NEEDS_WORK", "blocking": ["PLAN-DEVIATION: c.ts — x vs y"], "nits": []}),
    ("PASS with a listed blocking finding becomes NEEDS_WORK",
     "### Review\n**VERDICT:** **PASS**\n**Blocking:** 1. s.ts:3 — bug\n**Nits:** None\n",
     {"verdict": "NEEDS_WORK", "blocking": ["s.ts:3 — bug"], "nits": []}),
    ("the phrase '### Review' inside a finding is not the heading",
     "### Review\n**VERDICT:** NEEDS_WORK\n**Blocking:**\n1. p.py — `rfind(\"### Review\")` picks the phrase\n**Nits:** None\n",
     {"verdict": "NEEDS_WORK", "blocking": ["p.py — `rfind(\"### Review\")` picks the phrase"], "nits": []}),
    ("plan-mode claims", "### Review\n**VERDICT:** PASS\n**Claims:**\n1. \"x\" — CONFIRMED — a:1\n**Blocking:** None\n**Nits:** None\n",
     {"verdict": "PASS", "blocking": [], "nits": [], "claims": ["\"x\" — CONFIRMED — a:1"]}),
    ("heading variants: **Blocking (2):**, **Nits**:",
     "### Review\n**VERDICT:** NEEDS_WORK\n**Blocking (2):**\n1. a.ts:1 — x\n2. b.ts:2 — y\n**Nits**: None\n",
     {"verdict": "NEEDS_WORK", "blocking": ["a.ts:1 — x", "b.ts:2 — y"], "nits": []}),
    ("markdown heading #### Blocking and plain 'Nits:'",
     "### Review\n**VERDICT:** NEEDS_WORK\n#### Blocking\n1. a.ts:1 — x\nNits: None\n",
     {"verdict": "NEEDS_WORK", "blocking": ["a.ts:1 — x"], "nits": []}),
    ("bold labels inside a finding stay in it",
     "### Review\n**VERDICT:** NEEDS_WORK\n**Blocking:**\n1. a.ts:1 — bug\n   **Scenario:** empty\n   **Fix:** guard\n2. b.ts:2 — second\n**Nits:** None\n",
     {"verdict": "NEEDS_WORK", "blocking": ["a.ts:1 — bug **Scenario:** empty **Fix:** guard", "b.ts:2 — second"]}),
    ("sub-bullets and code fences stay in their finding",
     "### Review\n**VERDICT:** NEEDS_WORK\n**Blocking:**\n1. a.ts:1 — bug\n   - Scenario: empty\n   ```\n   - not an item\n   ```\n2. b.ts:2 — second\n",
     {"verdict": "NEEDS_WORK", "blocking": ["a.ts:1 — bug - Scenario: empty ``` - not an item ```", "b.ts:2 — second"]}),
    ("'None found.' and 'None — …' are empty, verdict stays PASS",
     "### Review\n**VERDICT:** PASS\n**Blocking:** None found.\n**Plan deviations:** None — the diff follows the plan.\n**Nits:** *None*\n",
     {"verdict": "PASS", "blocking": [], "nits": []}),
    ("a real finding starting with 'None of' is kept",
     "### Review\n**VERDICT:** NEEDS_WORK\n**Blocking:**\n1. None of the callers at api.ts:40 handle null — crash\n",
     {"verdict": "NEEDS_WORK", "blocking": ["None of the callers at api.ts:40 handle null — crash"]}),
    ("NEEDS_WORK with no readable findings is UNAVAILABLE, not PASS",
     "### Review\n**VERDICT:** NEEDS_WORK\nBlocking items follow in prose without a heading.\n", None),
    ("no report", "codex crashed", None),
]

fails = 0
for name, text, want in CASES:
    got = rp.parse(text)
    ok = got == want if want is None else all(got and got.get(k) == v for k, v in want.items())
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} parse: {name}" + ("" if ok else f"\n     got {got}"))

# Composer: placeholders filled, and each mode's own text present (the script exits on drift).
for args, must in ((["--policy", "code", "--lens", "tests", "--base-ref", "abc", "--plan-is-spec"],
                    ["all changes since abc", "`git diff abc`", "It is the spec itself", "dig deepest on the `tests` lens", "Realism floor"]),
                   (["--policy", "code", "--rereview", "2", "--spec", "/s.md"],
                    ["the uncommitted changes implementing the plan at /p.md", "**Spec** (/s.md)", "round-2 re-reviewer", "Severity floor"]),
                   (["--policy", "plan", "--lens", "gaps"],
                    ["proposed plan in /p.md", "dig deepest on the `gaps` lens"])):
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "run-panelist.py"), "--repo", "/tmp", "--plan", "/p.md",
                        "--print-prompt", *args], input="", capture_output=True, text=True)
    missing = [m for m in must if m not in p.stdout]
    ok = p.returncode == 0 and "{plan-file-path}" not in p.stdout and not missing
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} compose: {' '.join(args)}" + ("" if ok else f"\n     missing {missing} {p.stderr.strip()}"))

print(f"\n{'all as expected' if not fails else f'{fails} failure(s)'}")
sys.exit(1 if fails else 0)
