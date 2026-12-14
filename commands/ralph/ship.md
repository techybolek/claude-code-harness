---
harness: claude
name: ship
description: One kickoff from spec to reviewed PR, and the resume path for a stopped run — implement (ralph-flow, isolated worktree; the implementer writes its own tasks.md) → codex review & fix (review-flow-only). No argument = the newest spec under SPEC/.
argument-hint: [spec-path]
---

You are a thin orchestrator. You resolve the spec, create the task folder,
provision a worktree, run the Ralph implement loop, run the codex review loop,
commit the reviewed state, open the PR, and report. You never edit code or docs yourself
(beyond the one-line `tasks.md` stub in Step 2). A run takes about 10–40 minutes for a spec that needs one implement iteration, and about 2 hours for a multi-iteration feature (agent time measured 2026-12-08 to 12-13); when you tell the user how long to expect, say which of the two this spec looks like. This session must stay
alive throughout: run it in tmux with permissions that let agents write to the
worktree (`--dangerously-skip-permissions`).

Every Workflow/Agent step runs in the background — wait for its completion
notification. Never poll, never report a result before the notification arrives,
never end a turn with a promise.

## Step 1 — Resolve the spec

1. Must run from the **main checkout**, not a worktree:
   `test "$(git rev-parse --git-dir)" = "$(git rev-parse --git-common-dir)"` — else STOP.
   Record `PROJECT_ROOT=$(git rev-parse --show-toplevel)` and
   `BASE_BRANCH=$(git rev-parse --abbrev-ref HEAD)`.
   `BASE_BRANCH` ≠ the remote default (`git symbolic-ref --short refs/remotes/origin/HEAD`, minus `origin/`)
   → ask once whether to ship into `BASE_BRANCH` before continuing; the PR targets it.
2. Spec:
   - `$ARGUMENTS` names an existing `.md` → that is the spec.
   - `$ARGUMENTS` is anything else (a description, an item from a list) → STOP: no spec
     exists for it. Ask the user to run `/spec:refine` on it (or to approve you writing one
     under `SPEC/FEATURE-REQUEST/`, every fact grep-verified), then `/ralph:ship <that .md>`.
     Never fall back to the newest spec for a described feature.
   - Empty `$ARGUMENTS` → the newest spec by modification time:
     `ls -t SPEC/FEATURE-REQUEST/*.md SPEC/BUG-REPORT/*.md SPEC/CHORE/*.md SPEC/TECHNICAL/*.md SPEC/REQUIREMENTS/*.md 2>/dev/null | head -1`
     None → STOP: "No spec found under SPEC/."
3. **Resume check.** `SPEC_REL` = the spec path relative to `PROJECT_ROOT`.
   Search the main checkout and every linked worktree (tracked-`SPEC/` tasks live only in their worktree until merged):
   `HIT=$(for d in $(git worktree list --porcelain | sed -n 's/^worktree //p'); do grep -l -F "$SPEC_REL" "$d"/SPEC/ACTIVE/*/tasks.md "$d"/SPEC/ARCHIVE/*/tasks.md "$d"/SPEC/ACTIVE/*/plan.md "$d"/SPEC/ARCHIVE/*/plan.md 2>/dev/null; done | head -1)`
   — key on the output, not the exit code (an empty `SPEC/ARCHIVE` glob makes
   grep exit 2 even on a hit).
   - `HIT` under `SPEC/ARCHIVE/` → STOP: "`<spec>` already shipped as `<task-dir>`."
   - `HIT` under `SPEC/ACTIVE/` → **resume**: `<task>` = its directory name; set
     `DOCS_ROOT` = the checkout the hit is in (Step 2 defines it); skip Step 2's
     folder creation and continue at Step 3 (worktree setup is idempotent;
     tasks.md checkboxes and commits carry the implement state).
   - No `HIT` → new ship. Never fall through to an older spec.
4. Print one line: `Shipping: <SPEC_REL> (modified <mtime>) from <BASE_BRANCH>`,
   or `Resuming: <task> (<SPEC_REL>) from <BASE_BRANCH>`.

## Step 2 — Task folder

`NNNN=$(~/.claude/scripts/next-task-number.sh "$PROJECT_ROOT")`; `<task>` = `NNNN-<kebab name from the spec's filename, 2–4 words, date suffix dropped>`.

Where the task docs live (`DOCS_ROOT`) depends on whether `SPEC/` is tracked
(`git ls-files SPEC | head -1` prints something):
- **Tracked** → `DOCS_ROOT=$WORKTREE`. Run Step 3 first, then create the folder
  there. Nothing is committed to the base branch and nothing is left in the main
  checkout: a local-only commit on the base branch can never fast-forward once
  the PR is squash-merged, and untracked task files in the main checkout block
  the pull that brings the merged folder.
- **Gitignored** → `DOCS_ROOT=$PROJECT_ROOT`; the docs live only there.

Create `$DOCS_ROOT/SPEC/ACTIVE/<task>/tasks.md` containing only:

```
# Tasks — <task>

**Source spec:** `<SPEC_REL>`
```

No plan: the implementer reads the spec and writes the checklist itself. The
resume check, the implement loop and the review stage all resolve the spec
from that line.

Tracked `SPEC/` only, all in the worktree: if the spec is not already committed
on the base branch (`git ls-files --error-unmatch "$SPEC_REL"` fails in
`PROJECT_ROOT`), copy it to `$WORKTREE/$SPEC_REL` and delete the main-checkout
copy. Then
`git -C "$WORKTREE" add SPEC/ACTIVE/<task> "$SPEC_REL" && git -C "$WORKTREE" commit -m "docs(spec): start <task>"`.

## Step 3 — Worktree

`WORKTREE=$(~/.claude/scripts/ralph/worktree-setup.sh "$PROJECT_ROOT" <task>)`
— idempotent; branch `ralph/<task>`; env/local state propagated by the
project's worktree hook. Print the path. Health-check warnings it prints are
for the human; the implement loop carries them itself.

## Step 4 — Implement

**Workflow** tool: `name: "ralph-flow"` (a `scriptPath` under `~/.claude/workflows/` is refused),
`args: { "projectRoot": "<PROJECT_ROOT>", "docsRoot": "<DOCS_ROOT>", "taskDir": "<task>", "worktreePath": "<WORKTREE>", "maxIterations": 20 }`
— a real JSON object, not a string. Wait for the notification. Branch on `outcome`:

- **`all_done`** — the workflow already confirmed it with `check-done.sh`. Re-run
  `~/.claude/scripts/ralph/check-done.sh "$WORKTREE" "$DOCS_ROOT" <task>` as the gate
  into review (the tree can change between the two): non-zero → report its `problems`, STOP.
- **`blocked`** — report `blockedReason` verbatim plus what the human must do.
  STOP. After they resolve it: `/ralph:ship <SPEC_REL>` resumes.
- **`stalled`** — iterations stopped producing commits; report `next` and the
  iteration history; STOP. Re-run `/ralph:ship <SPEC_REL>` after fixing the cause.
- **`max_iterations` / `agent_error`** — report the iteration history; STOP.
  Continue with `/ralph:ship <SPEC_REL>`.

## Friction log

After each workflow returns (Step 4 on any outcome, including `blocked`; Step 5), if its
`friction` is non-empty, append it (non-fatal) — `/harness:steward` reads this log:

```bash
~/.claude/scripts/steward/friction-log.py <task> "$PROJECT_ROOT" <<'FRICTION_JSON'
<the workflow's friction array, verbatim JSON>
FRICTION_JSON
```

## Step 5 — Review

`BASE_REF=$(git -C "$WORKTREE" merge-base "$BASE_BRANCH" HEAD)` — empty → STOP
(Ralph commits every iteration, so the uncommitted diff is empty and a panel
would PASS on nothing).

Path for the review: `$WORKTREE/$SPEC_REL` when it exists there (tracked
`SPEC/`), else the `PROJECT_ROOT` copy.

**Workflow** tool: `name: "review-flow-only"`,
`args: { "specPath": "<abs spec>", "repoRoot": "<WORKTREE>", "baseRef": "<BASE_REF>", "validate": "off" }`.
`repoRoot` is what lets the panel review the worktree from this session; never
omit it. Wait for the notification.

## Step 6 — Commit the reviewed state

First write the findings report (non-fatal if it fails). It goes before the
commit so that, with tracked `SPEC/`, it is committed with the reviewed state:

```bash
printf 'REVIEW_VERDICT: %s' '<review result JSON verbatim>' | python3 ~/.claude/scripts/ralph/write-review-report.py \
  "$DOCS_ROOT/SPEC/ACTIVE/<task>/review-findings.md" <task> ralph/<task> "$BASE_BRANCH" "$BASE_REF" "$(date '+%Y-%m-%d %H:%M:%S %Z')"
```

The panel judged the whole diff vs `BASE_REF`, tracked and untracked alike, so
the branch tip must equal what it judged:

```bash
cd "$WORKTREE" && { git add -A -- ':!.runs' 2>/dev/null; true; } && { git diff --cached --quiet || git commit -q -m "fix(review): apply review-flow-only panel findings"; } && git status --porcelain
```

(`git add` exits 1 when `.runs` is gitignored — never chain the commit on it.) Any
output from the final `git status --porcelain` → STOP: the tip does not equal what the panel judged.

Then stop dev servers the agents left running in the worktree (they serve a pre-fix build and hold ports):

```bash
for p in $(pgrep -f 'ng serve|server_tp|next dev|next-server|next start'); do [[ $p != $$ && $p != $PPID && $(readlink /proc/$p/cwd) == "$WORKTREE"* ]] && kill $p; done
```


## Step 7 — PR

Open a PR only when the review status is `COMPLETE` and `review` starts with
`PASS` — an `UNRESOLVED` or `VALIDATION_FAILED` branch never reaches a PR; report
it and STOP after Step 8. `VALIDATION_FAILED` after a PASS means the post-fix
re-test failed: report `retestIssues` verbatim.

`HOOK=$PROJECT_ROOT/.claude/scripts/ralph-pr-hook.sh` (the project's own), else
`~/.claude/scripts/ralph/pr-hooks/$(echo "$PROJECT_ROOT" | tr / -).sh` — neither executable → skip; the branch stays local (report says so).

Before the hook, write `ship.html`, the change write-up a hook may use for tracker paperwork, to `$PROJECT_ROOT/SPEC/ACTIVE/<task>/ship.html` (gitignored `SPEC/`) or `$WORKTREE/.runs/<task>/ship.html` (tracked `SPEC/`, so the reviewed tip stays clean):
`<h3>Problem</h3><p>…</p><h3>Fix</h3><p>…</p><h3>Scope</h3><p>…</p>` (bug: `Root cause` instead of
`Scope`), terse, file paths in `<code>`, from the spec, `git -C "$WORKTREE" diff --stat "$BASE_REF"` and the review report.

`PR_URL=$("$HOOK" "$WORKTREE" ralph/<task> "$BASE_BRANCH" "<title>" "$DOCS_ROOT/SPEC/ACTIVE/<task>/review-findings.md" "<abs spec>")`
— `<title>`: a conventional-commit subject for the whole feature, from the spec's
title (its first `#` heading — read only that line). The hook pushes, opens the PR into `BASE_BRANCH` (idempotent: an open PR
is reported, not duplicated) and prints only its URL; a hook may also do project paperwork
(work items, effort) — relay its `PASS`/`FAIL`/`WARN:` lines in the report. A FAIL
naming a missing spec input → ask the user, add it, re-run the hook. Other failure → report the
hook's stderr; the commit stands and a resume re-runs this step.

## Step 8 — Report

```
## Ship summary
- Spec: <SPEC_REL>
- Task: <task>  ·  Branch: ralph/<task>  ·  Worktree: <WORKTREE>
- Implement: <iterations> iterations, <n> commits
- Review: <review>  (fixed <n> · rejected <n> · declined <n>)  ·  Re-test: <retest>
- Declined (real, left unfixed): <list or None>
- Plan deviations — HUMAN RULING REQUIRED: <list or None>
- Unresolved: <list or None>
- Friction: <n> logged (<h> harness · <p> project) — ~/.claude/state/friction.jsonl
- Findings report: <DOCS_ROOT>/SPEC/ACTIVE/<task>/review-findings.md
- PR: <PR_URL, or "not opened — <reason>">
- Next: review and merge the PR (no PR → inspect and merge `ralph/<task>` from the main checkout), then
  `~/.claude/scripts/ralph/cleanup-merged.sh <PROJECT_ROOT>`: for every merged ralph PR it removes the
  worktree and branches and archives the task folder (commit + push with tracked `SPEC/`).
```

Plan deviations non-empty → say plainly that the pipeline did not fix them by
rule: amend the spec (the sanctioned lever) or accept the code as it is,
then re-run only the review with the same `review-flow-only` args.
`review: UNRESOLVED` because codex was unavailable → the fixes are unverified;
say so and give the same re-run.

## Rules

- **Stay thin.** Never read a diff, test log, or spec body into your own context;
  the agents do that. Debug a strange result from the workflow's `journal.jsonl`.
- **Parallel ships** are safe at the git level (own worktree, own branch) but
  share dev-server ports and databases. Run two at once only when the project's
  CLAUDE.md defines per-worktree isolation for those; otherwise sequential.
- The two commits this command makes (a resume skips the first) — `docs(spec)` (tracked `SPEC/` only) and
  `fix(review)`, both on the feature branch — are the whole of its commits. Never commit to the base branch. The only push is the
  PR hook's push of `ralph/<task>`. Never merge.
