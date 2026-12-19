# ADR-0009: Commit finished work without asking; harness edits stay confirm-first

- **Status:** Superseded by ADR-0010
- **Date:** 2026-12-14
- **Supersedes:** ADR-0008

## Context
ADR-0008 banned any commit without an explicit yes for that specific commit. On 2026-12-12 the user removed that rule from CLAUDE.md and deleted its memory note: "I most want you to do what you've been trained to do and only leave out the commits when I'm learning something or explicitly asking you to". Removing the rule changed nothing, because Claude Code's built-in default is also to commit and push only when asked. In three sessions on 2026-12-12 and 12-13 the user had to ask for each commit and each push separately, asked "Why don't you commit and push automatically?", and approved a commit-and-push rule for one project (agent-manager). The old reason, that uncommitted work is easier to review, no longer holds: the work sat uncommitted and got mixed with unrelated edits, which ADR-0008 itself had already observed for retro fixes.

## Decision
- Finished work whose checks pass is committed without asking, in any repo: the agent's own changes only, one commit per logical change. It stays uncommitted only when the user says they want to review first or are learning.
- Harness repos (`~/.claude`, project harness repos such as `claude-harness`): commit on main and push. Code repos: branch and push rules come from the project; where it has none, push only when asked.
- Uncommitted changes the agent did not make are listed and asked about once, never swept into a commit.
- A command may narrow this for its own run (for example, leave its changes uncommitted); the command's text wins.
- Unchanged from ADR-0008: global harness edits (`~/.claude`) are confirm-first (propose the concrete diff, wait for an explicit yes; discussing an optimization is not authorization). Project files that were the agreed topic may be edited once the conversation converges on "do it". In `~/PROJECTS/TP/claude-harness`, `/report-story` Phase 6 may apply and commit a `fix(retro)` fix without asking: one fix per commit, local only, skipped when the target file has uncommitted changes, announced by the post-commit sound.

## Alternatives
- Keep "explicit yes per commit" (ADR-0008): the user removed it and then asked twice why work was not committed.
- No rule, rely on the built-in default: tried from 2026-12-12; the default is ask-first, so nothing changed.
- Per-project rules only (as added to agent-manager): the same question came up in three repos in two days.
- Push everywhere without asking: work code repos use branches and PRs, and a wrong push there is hard to take back.

## Consequences
- An unwanted local commit is undone with `git reset`; an unwanted push to a harness repo's main needs a revert commit.
- The harness steward still proposes only and applies what the user approves; whether it commits is set in `commands/harness/steward.md`.
- Does not apply to in-pipeline decisions (ADR-0004); `/ralph:ship` and `/report-story` commit story work on their own branches by design.
- Extending the `fix(retro)` exception to another repo or to `~/.claude` still needs a new ADR.
