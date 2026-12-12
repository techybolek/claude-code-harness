#!/usr/bin/env python3
"""Checks run-panelist.py's report parser and prompt composer. exit 0 = all expectations met.
Pure text in, JSON out: no codex call (the live path was checked by running the workflows)."""
import importlib.util, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rp", os.path.join(HERE, "run-panelist.py"))
rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
sys.dont_write_bytecode = True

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
    ("no report", "codex crashed", None),
]

fails = 0
for name, text, want in CASES:
    got = rp.parse(text)
    ok = got == want if want is None else all(got and got.get(k) == v for k, v in want.items())
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} parse: {name}" + ("" if ok else f"\n     got {got}"))

# Composer: every policy placeholder is filled for each mode (the script exits on drift).
for args in (["--policy", "code", "--lens", "tests", "--base-ref", "abc", "--plan-is-spec"],
             ["--policy", "code", "--rereview", "2", "--spec", "/s.md"],
             ["--policy", "plan", "--lens", "gaps"]):
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "run-panelist.py"), "--repo", "/tmp", "--plan", "/p.md",
                        "--print-prompt", *args], input="", capture_output=True, text=True)
    ok = p.returncode == 0 and "{plan-file-path}" not in p.stdout
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} compose: {' '.join(args)}" + ("" if ok else f"\n     {p.stderr.strip()}"))

print(f"\n{'all as expected' if not fails else f'{fails} failure(s)'}")
sys.exit(1 if fails else 0)
