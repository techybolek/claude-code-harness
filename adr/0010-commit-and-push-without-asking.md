# ADR-0010: Commit and push finished work without asking, in every repo

- **Status:** Accepted
- **Date:** 2026-12-18
- **Supersedes:** ADR-0009

## Context
ADR-0009 (2026-12-14) let the agent commit finished work without asking but push only in harness repos; in code repos a push still needed a request. On 2026-12-17 the user gave the same instruction in two more repos: "from now on always commit and push automatically" (`~/PROJECTS/DISTRO_SETUP`, after three "want me to push?" questions in one day) and "I want you to commit and push automatically without asking" (TP `claude-harness`). The rule now also sits in three project files (agent-manager, DISTRO_SETUP, TP `report-story.md`). On 2026-12-18 the Git section was deleted from `~/.claude/CLAUDE.md` in a hand cleanup, which leaves Claude Code's built-in default (commit and push only when asked), the state ADR-0009 records as tried and failed. ADR-0009 held back pushes because work repos use branches and PRs and a wrong push there is hard to take back; that risk is a push to the base branch, not pushing as such. Separately, Ralph agents in two tasks (0002, 0003 in agent-manager) lost time on a project rule ("commit on main and push") that contradicts the pipeline's own-branch, no-push rule.

## Decision
- Finished work whose checks pass is committed and pushed without asking, in any repo: the agent's own changes only, one commit per logical change. It stays uncommitted only when the user says they want to review first or are learning.
- A command or pipeline that sets its own git rules (`/ralph:ship`: own branch, PR, agents never push) wins over this rule and over a project's rules. Otherwise the project's branch rules apply. In a repo that merges through PRs the agent never pushes to the base branch.
- Uncommitted changes the agent did not make are never swept into a commit.
- Unchanged from ADR-0009: global harness edits (`~/.claude`) are confirm-first (propose the concrete diff, wait for an explicit yes). Project files that were the agreed topic may be edited once the conversation converges on "do it". In `~/PROJECTS/TP/claude-harness`, `/report-story` Phase 6 may apply and commit a `fix(retro)` fix without asking: one fix per commit, skipped when the target file has uncommitted changes. Those commits are now pushed too, as `report-story.md` says.

## Alternatives
- Keep ADR-0009 (push only in harness repos): the push question came back in two repos within four days.
- Per-project rules only: three projects now carry a copy, and every new repo starts with the ask-first default.
- No rule at all (the state after the 2026-12-18 cleanup): ADR-0009 records that this was tried from 2026-12-12 and changed nothing.

## Consequences
- An unwanted push to a main branch needs a revert commit. `~/.claude` is a public repo, so "own changes only" matters: anything the agent did not write stays out of the commit.
- A note or scratch file the user does not want in a repo gets committed unless they say so first (one such objection on 2026-12-14, session d4ac4a82).
- The project copies of this rule are redundant and can be removed when those files are next edited.
- Extending the `fix(retro)` exception to another repo or to `~/.claude` still needs a new ADR.
