#!/usr/bin/env bash
# Real-git test of ship.py: runs a whole ship (and the refusals) in throwaway repos.
# Only the two Workflow calls are stood in for, by hand-written result JSON and
# the commits an implementer would make. Usage: test-ship.sh
set -euo pipefail
SHIP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/ship.py"
unset $(git rev-parse --local-env-vars)   # a git hook (pre-commit runs this test) exports GIT_DIR and GIT_INDEX_FILE
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export HOME="$T/home" GIT_CONFIG_GLOBAL="$T/gitconfig"   # friction log and git identity stay in the sandbox
mkdir -p "$HOME"
git config --global user.email t@example.com; git config --global user.name t; git config --global init.defaultBranch main
n=0
ok()   { n=$((n+1)); echo "ok $n - $1"; }
die()  { echo "FAIL: $1" >&2; exit 1; }
j()    { python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$1"; }

mkrepo() { # <dir> <tracked|ignored>
    mkdir -p "$1/SPEC/FEATURE-REQUEST" "$1/.claude/scripts"; cd "$1"; git init -q
    echo worktrees > .gitignore; [ "$2" = ignored ] && echo SPEC >> .gitignore
    printf '# Add a greeting\n\nSay hello.\n' > SPEC/FEATURE-REQUEST/add-greeting-now-please-ok-2026-12-01.md
    printf '#!/bin/bash\necho "PASS: hook ran for $2 into $3 titled $4" >&2\necho https://example.test/pr/1\n' > .claude/scripts/ralph-pr-hook.sh
    chmod +x .claude/scripts/ralph-pr-hook.sh
    echo a > a.txt; git add .gitignore a.txt .claude
    [ "$2" = tracked ] && { echo docs > SPEC/README.md; git add SPEC/README.md; }   # the spec itself is not committed yet
    git commit -q -m init
}
implement() { # <worktree> <docs-root> <task>: what a finished Ralph run leaves behind
    echo hello > "$1/greeting.txt"; mkdir -p "$1/.runs/$3"; echo done > "$1/.runs/$3/SUMMARY.md"
    printf -- '- [x] P1-1 add greeting\n' >> "$2/SPEC/ACTIVE/$3/tasks.md"
    git -C "$1" add -A -- ':!.runs' 2>/dev/null || true; git -C "$1" commit -q -m "feat: greeting"
}
PASS='{"status":"COMPLETE","review":"PASS (panel, after 1 fix rounds)","retest":"PASS","fixed":["#1 — x"],"rejected":[],"declined":["#2 — y"],"planDeviations":[],"unresolvedFindings":[],"friction":[{"scope":"harness","what":"w","wanted":"x"}]}'

for mode in tracked ignored; do
    R="$T/$mode"; mkrepo "$R" "$mode"
    P=$("$SHIP" prepare)
    [ "$(j 'd["next"]' <<<"$P")" = implement ] || die "$mode prepare: $P"
    S=$(j 'd["state"]' <<<"$P"); WT=$(j 'd["worktree"]' <<<"$P"); D=$(j 'd["args"]["docsRoot"]' <<<"$P"); TASK=$(j 'd["args"]["taskDir"]' <<<"$P")
    [ "$TASK" = 0001-add-greeting-now-please ] || die "task name: $TASK"
    grep -q 'Source spec:.*add-greeting' "$D/SPEC/ACTIVE/$TASK/tasks.md" || die "tasks.md stub"
    if [ "$mode" = tracked ]; then
        [ "$D" = "$WT" ] && [ ! -e "$R/SPEC/FEATURE-REQUEST/add-greeting-now-please-ok-2026-12-01.md" ] || die "tracked: spec must move to the worktree"
        [ -z "$(git -C "$R" status --porcelain)" ] || die "tracked: main checkout must stay clean"
    else
        [ "$D" = "$R" ] || die "ignored: docs must stay in the main checkout"
    fi
    ok "$mode: prepare creates task, worktree and stub"

    O=$("$SHIP" implemented "$S" <<<'{"outcome":"blocked","blockedReason":"VPN","iterations":1,"history":[],"friction":[]}')
    [ "$(j 'd["next"]+d["blockedReason"]' <<<"$O")" = stopVPN ] || die "blocked: $O"
    O=$("$SHIP" implemented "$S" <<<'{"outcome":"all_done","iterations":1}')
    [ "$(j 'd["outcome"]' <<<"$O")" = not_done ] || die "unfinished task must not reach review: $O"
    ok "$mode: blocked and falsely-done runs stop before review"

    "$SHIP" pr "$S" --title x >/dev/null 2>&1 && die "pr before review must fail"
    ok "$mode: pr refuses without a passed review"

    P2=$("$SHIP" prepare SPEC/FEATURE-REQUEST/add-greeting-now-please-ok-2026-12-01.md)
    [ "$(j 'd["say"].split(":")[0]+d["args"]["taskDir"]' <<<"$P2")" = "Resuming$TASK" ] || die "resume: $P2"
    ok "$mode: second prepare resumes the same task"

    implement "$WT" "$D" "$TASK"
    O=$("$SHIP" implemented "$S" <<<'{"summary":"s","result":{"outcome":"all_done","iterations":2}}')
    [ "$(j 'd["next"]+" "+d["args"]["repoRoot"]' <<<"$O")" = "review $WT" ] || die "implemented: $O"
    [ "$(j 'd["args"]["baseRef"]' <<<"$O")" = "$(git -C "$R" rev-parse main)" ] || die "baseRef"
    ok "$mode: finished task gets review args (wrapped result accepted)"

    echo fixed > "$WT/greeting.txt"; echo new > "$WT/untracked.txt"      # the adjudicator's uncommitted fixes
    O=$("$SHIP" reviewed "$S" <<<"$PASS")
    [ "$(j 'd["next"]+" "+d["specTitle"]' <<<"$O")" = "pr Add a greeting" ] || die "reviewed: $O"
    [ -z "$(git -C "$WT" status --porcelain)" ] || die "tree not clean after review commit"
    git -C "$WT" log -1 --format=%s | grep -q '^fix(review)' || die "no fix(review) commit"
    [ -s "$D/SPEC/ACTIVE/$TASK/review-findings.md" ] || die "no findings report"
    [ "$(wc -l < "$HOME/.claude/state/friction.jsonl")" -ge 1 ] || die "friction not logged"
    ok "$mode: review fixes committed, report written, friction logged"

    O=$("$SHIP" pr "$S" --title "feat: add greeting")
    j 'd["summary"]' <<<"$O" | grep -q 'PR: https://example.test/pr/1' || die "pr: $O"
    j 'd["summary"]' <<<"$O" | grep -q 'fixed 1 · rejected 0 · declined 1' || die "summary counts: $O"
    j 'd["hookLines"][0]' <<<"$O" | grep -q "PASS: hook ran for ralph/$TASK into main titled feat: add greeting" || die "hook args: $O"
    ok "$mode: pr runs the hook on the reviewed tip"

    echo drift > "$WT/a.txt"
    "$SHIP" pr "$S" --title x >/dev/null 2>&1 && die "pr on a changed tree must fail"
    git -C "$WT" checkout -q a.txt
    O=$("$SHIP" reviewed "$S" <<<'{"status":"COMPLETE","review":"UNRESOLVED","unresolvedFindings":["z"]}')
    [ "$(j 'd["next"]' <<<"$O")" = report ] && j 'd["summary"]' <<<"$O" | grep -q 'PR: not opened' || die "unresolved: $O"
    "$SHIP" pr "$S" --title x >/dev/null 2>&1 && die "pr after an UNRESOLVED review must fail"
    ok "$mode: no PR for a changed tree or an unresolved review"
done

cd "$T/ignored"
"$SHIP" prepare "make the button blue" >/dev/null 2>&1 && die "a description must not resolve to a spec"
(cd "$T/ignored/worktrees/"* && "$SHIP" prepare >/dev/null 2>&1) && die "prepare inside a worktree must fail"
git checkout -q -b side; git update-ref refs/remotes/origin/main main; git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main
[ "$("$SHIP" prepare | j 'd["next"]')" = ask ] || die "non-default base must ask"
ok "refuses a description and a worktree cwd; asks about a non-default base"
echo "all $n checks passed"
