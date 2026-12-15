# Ralph — Self-Continuing Agent Pipeline

Ralph implements a `SPEC/ACTIVE/` task through an iterative single-context loop
in an isolated git worktree, then hands the result to an
independent code-review loop that finds and fixes what the implementer missed.

**Why this shape:** the 2026-07-28 A/B against `exec:run-flow`
(`~/.claude/notes/harness-tuning-log.md`) showed ralph matches the orchestrated
pipeline on implementation quality at half the cost, and its quality gap was
almost entirely "no fresh eyes reviewed the result." The calibration run the
same day confirmed a post-hoc `review-flow-only` pass catches that class of
defect (3/4 known bugs + 5 previously unknown, ~$10-15). Hybrid ≈ run-flow
quality at ~75% of the cost, sequential wall clock.

---

## Quick start

```bash
cd <project_root>
claude   # /ralph:ship [spec]   → task folder + worktree + implement + review + commit fixes + PR, one kickoff
         #   (no arg = newest spec under SPEC/; re-run on a started spec resumes it)

# review and merge the PR, then:
~/.claude/scripts/ralph/cleanup-merged.sh <project_root>
```

Run the session in tmux/a spare terminal — a full feature takes ~1-2 h. All
state is on disk (tasks.md checkboxes, commits); a stopped run resumes with the
same command.

---

## Components

```
~/.claude/commands/ralph/ship.md        # the orchestrator (/ralph:ship): launches the workflows, follows ship.py
~/.claude/workflows/ralph-flow.js       # implement loop: one fresh agent per iteration
~/.claude/workflows/review-flow-only.js # review loop: lens panel → adjudicator → re-review
~/.claude/scripts/ralph/
├── ship.py                 # everything fixed in a ship: prepare → implemented → reviewed → pr
├── test-ship.sh            # runs ship.py end to end in throwaway repos
├── worktree-setup.sh       # worktree provisioning (usable standalone)
├── lib.sh                  # helpers sourced by worktree-setup.sh
├── check-done.sh           # checks an iteration's all_done claim on disk
├── write-review-report.py  # review verdict JSON → review-findings.md
├── cleanup-merged.sh       # after merge: remove worktree + branches, archive the task
├── prompts/
│   └── AGENT_PROMPT.md     # per-iteration work contract
├── worktree-hooks/         # per-project: runtime files a fresh checkout lacks
│   └── <path-slug>.sh
└── pr-hooks/               # per-project: push + open the PR
    └── <path-slug>.sh
```

`<path-slug>` = project root path with `/` → `-`, e.g.
`-home-tromanow-PROJECTS-TP-TPV2.sh`.

PR hook (run by `ship.py pr`): the project's own `<project>/.claude/scripts/ralph-pr-hook.sh`,
else `pr-hooks/<path-slug>.sh` here. Project-specific paperwork belongs in the project's hook.

`ship.py prepare` creates the task folder: `tasks.md` holding only the
`**Source spec:**` line — the first iteration writes the checklist.
`~/.claude/scripts/next-task-number.sh` allocates NNNN across SPEC/ACTIVE +
SPEC/ARCHIVE.

### worktree-setup.sh — provisioning

```bash
worktree-setup.sh <project_root> <task_dir>   # prints worktree path on stdout
```

Idempotent. Creates `worktrees/<task>` on branch `ralph/<task>` (pruning stale
registrations), then propagates machine-local state:
1. **skip-worktree files** (generic, self-enumerating via `git ls-files -v`) —
   deliberate local edits, e.g. a dev-only auth bypass; the skip-worktree bit
   is carried over so the agent can't commit them.
2. **worktree-hooks/<slug>.sh** — everything project-specific. There is no
   generic `.env` copy; env propagation is hook policy by design.

### worktree-hooks/<slug>.sh — per-project runtime state

Called as `<hook> <project_root> <worktree_path>`. Copies/symlinks gitignored
runtime files a fresh checkout lacks (nested `.env`, captured auth sessions).
Contract:
- **Guard everything you place**: `git -C "$WT" check-ignore -q <file>` or
  delete it and fail — otherwise a `.gitignore` change could make a secret
  committable from the worktree.
- Symlink instead of copy for state that expires and is recaptured in the main
  checkout (see the TPV2 hook's ADFS session).
- Failures are logged but don't abort provisioning.

---

## Onboarding a new project

1. Project needs `SPEC/ACTIVE/` (created by `/ralph:ship`) and
   `worktrees/` gitignored.
2. If a fresh checkout can't run the app/tests: write
   `worktree-hooks/<slug>.sh` (copy nested env files, auth state — with the
   check-ignore guard).

---

## Hard Invariants (spec contract)

There is no plan stage (strategic-plan archived 2026-09-23): the implementer
writes its own `tasks.md` from the spec and adapts it as it learns. The
exception is the spec's **Hard Invariants** section (`spec:refine`
template): constraints that hold no matter what (e.g. "public portal
renders unchanged"). AGENT_PROMPT.md binds the agent to re-verify an invariant
after any change that could affect it — especially self-initiated fixes, which
is exactly how the 07-28 portal bug shipped (an unreviewed iter-4 fix). The
review stage then checks them again with fresh eyes via `specPath`.

## Known limitations

- **Wall clock is sequential**: implement then review (~66m + ~35m on the
  TPV2 A/B feature). The parallel-wave alternative (`exec:run-flow`) was
  archived 2026-09-18; parallelism now comes from running independent tasks in
  separate worktrees.
- **Bundle-size gates can't run in TPV2 worktrees**: `angular.json` references
  compiled CSS (`projects/shared/src/{resources,table}.css`) that exists
  nowhere in the repo; `ng build` fails in any fresh checkout. Run bundle
  gates in the main repo until resolved.
- **No committed write-path test enforcement**: both harnesses historically
  delegated transaction-level proof to ephemeral E2E; the panel flags it but
  the fix is manual policy for now (open item in the tuning log).
- Review fixes are panel-driven patches; a finding that implies structural
  rework deserves a human look rather than trusting the fixer's local patch.

## History / evidence

Decisions above trace to `~/.claude/notes/harness-tuning-log.md` (rolling) and
`~/.claude/notes/reviews/2026-07-28-ab-admin-financial-override-reviews.md`
(the A/B reviewer reports that motivated the hybrid).
