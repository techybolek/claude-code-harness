# ADR-0008: Human gates on harness edits and commits, with auto-commit for retro fixes in one project harness

- **Status:** Superseded by ADR-0009
- **Date:** 2026-11-28
- **Supersedes:** ADR-0006

## Context
ADR-0006 made global harness edits confirm-first and banned commits without an explicit yes. Both still hold. The goal since then is a harness that improves without the user. On the first `/report-story` run (story 315751, 2026-11-26/27) every retro fix waited for approval, then sat uncommitted for two days mixed with unrelated edits. For a small fix, one commit is easier to review and undo than an uncommitted pile.

## Decision
- Global harness edits (`~/.claude`) are confirm-first: propose the concrete diff, wait for an explicit yes. Discussing an optimization is not authorization.
- Never commit without an explicit yes for that specific commit; an earlier yes does not carry over. Leave changes uncommitted for review.
- Project files that were the agreed topic may be edited once the conversation converges on "do it".
- **Exception:** in `~/PROJECTS/TP/claude-harness`, `/report-story` Phase 6 may apply and commit a retro fix without asking when it is a check in a script under `skills/*/scripts/`, or a factual skill line backed by evidence from that run. One fix per commit, subject `fix(retro): …`, local only (never pushed), skipped when the target file has uncommitted changes. Fixes to gates, permissions, what may be written where, or phase order still ask.
- The user is told by a git `post-commit` hook in that repo that plays `~/.claude/sounds/harness_modified.wav`. The record is `git log --grep 'fix(retro)'`; no other log.

## Alternatives
- Every fix confirm-first: safe, but self-improvement stalls on the user.
- Auto-commit in `~/.claude` too: affects every project; not before the pattern is proven in one project harness.
- Notify by status line, email, Teams or a session-start message: the user chose a sound, since a harness fix is never urgent and git already holds the detail.

## Consequences
- The harness steward still proposes only; nothing it applies is committed.
- Does not apply to in-pipeline decisions (ADR-0004); `/ralph:ship` and `/report-story` commit story work on their own branches by design.
- The hook is in `.git/hooks`, which git does not track: a fresh clone of `claude-harness` needs it re-created.
- Extending the exception to another repo or to `~/.claude` needs a new ADR. What to check first is in `notes/harness-tuning-log.md`, entry 2026-11-28.
