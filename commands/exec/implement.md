---
harness: claude
description: "Implement the plan agreed in this conversation in the current checkout, test it, then codex review & fix (review-flow-only) — no worktree, no commit"
argument-hint: "[optional notes or scope limits]"
---

# Implement → Test → Review & Fix

Implement what was agreed earlier in THIS conversation, in the current checkout and this session (you hold the discussion; fresh agents don't). No worktree, no commits, no PR.

## Input
$ARGUMENTS

## Step 1 — Preflight

- `REPO_ROOT=$(git rev-parse --show-toplevel)`.
- `git status --porcelain` must be empty: the review judges the uncommitted diff, so pre-existing edits would be reviewed and "fixed" as if yours. Not empty → STOP and ask the user to commit or stash.
- No plan agreed in the conversation (no clear goal + approach) → STOP and say what's missing.

## Step 2 — Plan file

Write `<scratchpad>/implement-plan.md` (absolute path) — the reviewers' only view of the plan, so make it self-contained:

- `# <title>` and the source (ADO story id/link, or "chat").
- **Goal** — what and why, 2–4 lines.
- **Approach** — the agreed design: files/modules touched, key decisions and rejected alternatives.
- **Acceptance Criteria** — numbered, each checkable.
- **Hard Invariants** — what must not change or break.
- **Out of scope** — what was explicitly deferred.

Only what was agreed; record any gap you fill as an assumption under Approach.

## Step 3 — Implement and test

- Work phase by phase; track progress with the task tools.
- Bug fix: confirm the root cause first; the first change is a regression test that fails before the fix.
- **Verify per phase**: backend — the targeted test(s) for what changed, never the full suite; UI — drive the surface in a real browser (`playwright-cli`), check the console. A phase isn't done until this passes.
- Re-verify a Hard Invariant after any change that could touch it.
- Ask only before deleting or significantly refactoring existing code, or adding/removing dependencies.
- Every Acceptance Criterion met and verified → Step 4. Plan turns out wrong → STOP and discuss; don't redesign silently.
- Stop dev servers you started.

## Step 4 — Review & fix

**Workflow** tool: `scriptPath: ~/.claude/workflows/review-flow-only.js`,
`args: { "specPath": "<abs plan file>", "repoRoot": "<REPO_ROOT>", "validate": "off" }`.
Uncommitted mode (no `baseRef`). Wait for the notification.

Then stop dev servers the review agents left running in `REPO_ROOT`:

```bash
for p in $(pgrep -f 'ng serve|server_tp'); do [[ $(readlink /proc/$p/cwd) == "$REPO_ROOT"* ]] && kill $p; done
```

## Step 5 — Report

Terse:
- Done: what was implemented, per Acceptance Criterion.
- Tests: what ran, result.
- Review: `review` line, what was fixed, `unresolvedFindings` and `declined` verbatim, `planDeviations`. `VALIDATION_FAILED` → `retestIssues` verbatim.
- `git status --short`.

Nothing is committed — offer `/ops:commit`.
