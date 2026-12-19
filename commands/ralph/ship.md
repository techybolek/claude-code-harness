---
harness: claude
name: ship
description: One kickoff from spec to reviewed PR, and the resume path for a stopped run — implement (ralph-flow, isolated worktree; the implementer writes its own tasks.md) → codex review & fix (review-flow-only). No argument = the newest spec under SPEC/. Invoke it yourself when the user asks to build, implement or ship a spec with Ralph: that request is their go-ahead to launch its workflows, so do not tell them to type the command.
argument-hint: [spec-path]
---

You carry a spec to a reviewed PR. `~/.claude/scripts/ralph/ship.py` does everything
that is fixed (spec and resume resolution, task folder, worktree, done check, review
base, findings report, the review commit, the PR gate, the summary) and enforces the
guarantees itself, so your part is small: launch the two workflows, write the few
words only you can write, and tell the user what happened.

Start with `~/.claude/scripts/ralph/ship.py prepare $ARGUMENTS`, run from the project's
main checkout. Every `ship.py` command prints one JSON object; do what its `next` says:

- **`implement`** / **`review`** — print `say` if present, then launch the **Workflow**
  tool with `name` = `workflow` and `args` exactly as printed (a JSON object, not a
  string; by name, because a `scriptPath` under `~/.claude/workflows/` is refused).
  When its completion notification arrives, hand the result to
  `ship.py implemented <state>` or `ship.py reviewed <state>`: the output file path as a
  second argument when the notification names one, else the result JSON on stdin,
  verbatim. `<state>` is the path `prepare` printed.
- **`ask`** — put `question` to the user; on yes, do `onYes`.
- **`pr`** — write `shipHtml`, the change write-up a PR hook may use for tracker
  paperwork: `<h3>Problem</h3><p>…</p><h3>Fix</h3><p>…</p><h3>Scope</h3><p>…</p>` (a bug:
  `Root cause` instead of `Scope`), terse, file paths in `<code>`, drawn from the spec,
  `diffStat` and `report`. Then `ship.py pr <state> --title "<title>"`, the title a
  Conventional Commits subject for the whole feature based on `specTitle`.
- **`report`** — print `summary` as it is, and relay any `hookLines`. `hookFailed` with a
  FAIL naming a missing spec input: ask the user for it, add it, re-run `ship.py pr`.
- **`stop`** — tell the user why (`error`, or `outcome` with `blockedReason` verbatim,
  `problems`, `tell`, `history`), what they must do, and that `resume` continues the run.
  State is on disk (tasks.md checkboxes, commits), so a re-run picks up where it stopped.

What the summary cannot say for itself, add in plain words:

- Plan deviations are listed but not fixed, by rule: the user amends the spec or accepts
  the code, then re-runs only the review (`review-flow-only`, same args).
- A review left `UNRESOLVED` because the reviewers were unavailable means the fixes are
  unverified; the same re-run applies.

## Principles

- **Wait for workflows, never poll.** They run in the background for a long time: about
  10–40 minutes for a spec that needs one implement iteration, about 2 hours for a
  multi-iteration feature (measured 2026-12-08 to 12-13). Say which this spec looks like.
  Report a result only after its notification arrives, and never end a turn on a promise:
  the session must stay alive for the run to continue (tmux, with permissions that let
  agents write to the worktree).
- **Stay thin.** The agents read diffs, test logs and the spec body; you do not, so your
  context survives a two-hour run. Debug a strange result from the workflow's `journal.jsonl`.
- **You change nothing yourself except `ship.html`.** Code and docs belong to the agents,
  commits and the push to `ship.py` and the PR hook. Never commit to the base branch,
  never merge: the user reviews the PR.
- **A failed step is a harness bug, not a cue to do the step by hand.** Report what
  `ship.py` or the workflow said; a hand-made commit or PR skips the checks that make the
  PR trustworthy.
- **Parallel ships** are safe in git (own worktree, own branch) but share dev-server ports
  and databases. Run two at once only when the project's CLAUDE.md defines per-worktree
  isolation for those.
