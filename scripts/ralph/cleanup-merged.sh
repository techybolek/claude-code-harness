#!/usr/bin/env bash
# Clean up every Ralph task whose PR is merged, in one step.
# Usage: cleanup-merged.sh <project_root> [--dry-run]
#
# For each worktree on a ralph/<task> branch whose GitHub PR is MERGED:
#   - stop processes running inside the worktree (a dev server holds its port)
#   - remove the worktree, the local branch, and the remote branch if it is still there
#   - move SPEC/ACTIVE/<task> to SPEC/ARCHIVE/ in the main checkout
# With tracked SPEC/ the moves are committed as one docs(spec) commit and pushed
# (docs go straight to the base branch). The main checkout must be on its default
# branch; it is fast-forwarded first so merged task folders are present.
set -euo pipefail

ROOT="${1:?usage: cleanup-merged.sh <project_root> [--dry-run]}"
DRY=""; [[ "${2:-}" == "--dry-run" ]] && DRY=1
cd "$ROOT"

run() { if [[ -n "$DRY" ]]; then echo "  would: $*"; else "$@"; fi; }

DEFAULT=$(git symbolic-ref --short refs/remotes/origin/HEAD | sed 's#^origin/##')
[[ "$(git rev-parse --abbrev-ref HEAD)" == "$DEFAULT" ]] || { echo "ERROR: main checkout is not on $DEFAULT" >&2; exit 1; }
run git pull -q --ff-only origin "$DEFAULT"

TRACKED=""; [[ -n "$(git ls-files SPEC | head -1)" ]] && TRACKED=1
archived=()

while read -r wt branch; do
    task=${branch#ralph/}
    state=$(gh pr list --head "$branch" --state all --json state -q '.[0].state' 2>/dev/null || true)
    if [[ "$state" != "MERGED" ]]; then
        echo "skip $task (PR: ${state:-none})"
        continue
    fi
    echo "clean $task"
    for p in $(pgrep -f . || true); do
        [[ $p != $$ && $(readlink "/proc/$p/cwd" 2>/dev/null) == "$wt"* ]] && run kill "$p"
    done
    run git worktree remove --force "$wt"
    run git branch -D "$branch"
    if git ls-remote --exit-code --heads origin "$branch" >/dev/null 2>&1; then
        run git push -q origin --delete "$branch"
    fi
    if [[ -d "SPEC/ACTIVE/$task" ]]; then
        if [[ -n "$TRACKED" ]]; then run git mv "SPEC/ACTIVE/$task" SPEC/ARCHIVE/
        else run mv "SPEC/ACTIVE/$task" SPEC/ARCHIVE/; fi
        archived+=("$task")
    fi
done < <(git worktree list --porcelain | awk '/^worktree /{wt=$2} /^branch refs\/heads\/ralph\//{sub("refs/heads/","",$2); print wt, $2}')

if [[ -n "$TRACKED" && ${#archived[@]} -gt 0 ]]; then
    run git commit -q -m "docs(spec): archive ${archived[*]}"
    run git push -q origin "$DEFAULT"
fi
echo "done: ${#archived[@]} archived${DRY:+ (dry run)}"
