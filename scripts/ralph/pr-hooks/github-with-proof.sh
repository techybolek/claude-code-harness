#!/bin/bash
# Shared ralph PR hook for GitHub repos whose PRs must carry proof of verification.
# Project hooks symlink to this file. Invoked by /ralph:ship as:
#   <hook> <worktree> <branch> <base> <title> <body_file> <spec>
# <body_file> is SPEC/ACTIVE/<task>/review-findings.md; any *.png beside it is the proof.
# Pushes the branch, commits the PNGs to the orphan `pr-assets` branch under <task>/,
# opens (or updates) the PR with a screenshot table above the review report, then
# re-reads the PR body and fails if the screenshots are not in it.
# Prints only the PR URL on stdout.
set -euo pipefail
WT="$1"; BRANCH="$2"; BASE="$3"; TITLE="$4"; BODY="$5"
TASK_DIR=$(dirname "$BODY"); TASK=$(basename "$TASK_DIR")
cd "$WT"

git push -u origin "$BRANCH" >&2

shopt -s nullglob
PNGS=("$TASK_DIR"/*.png)
OUT=$(mktemp); trap 'rm -f "$OUT"' EXIT

if ((${#PNGS[@]})); then
    REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
    TMP=$(mktemp -d)
    if git fetch -q origin pr-assets 2>/dev/null; then
        git worktree add -q --detach "$TMP/a" FETCH_HEAD >&2
    else
        git worktree add -q --detach "$TMP/a" >&2
        git -C "$TMP/a" checkout -q --orphan pr-assets-tmp >&2
        git -C "$TMP/a" rm -rq --cached --ignore-unmatch . >&2
        git -C "$TMP/a" clean -fdxq >&2
    fi
    mkdir -p "$TMP/a/$TASK"
    cp "${PNGS[@]}" "$TMP/a/$TASK/"
    git -C "$TMP/a" add "$TASK" >&2
    git -C "$TMP/a" diff --cached --quiet || git -C "$TMP/a" commit -q -m "chore: PR evidence images for $TASK" >&2
    git -C "$TMP/a" push -q origin HEAD:refs/heads/pr-assets >&2
    git worktree remove --force "$TMP/a" >&2
    git branch -D -q pr-assets-tmp 2>/dev/null || true
    rm -rf "$TMP"

    {
        echo "## Screenshots"; echo
        for f in "${PNGS[@]}"; do
            n=$(basename "$f")
            echo "**${n%.png}**"; echo
            echo "<img src=\"https://github.com/$REPO/blob/pr-assets/$TASK/$n?raw=true\" width=\"$([[ $n == *375* ]] && echo 260 || echo 640)\">"; echo
        done
    } > "$OUT"
else
    echo "WARN: no screenshots in $TASK_DIR — PR carries the review report only" >&2
fi
cat "$BODY" >> "$OUT"

URL=$(gh pr list --head "$BRANCH" --state open --json url -q '.[0].url')
if [ -n "$URL" ]; then
    gh pr edit "$URL" --body-file "$OUT" >&2
else
    URL=$(gh pr create --head "$BRANCH" --base "$BASE" --title "$TITLE" --body-file "$OUT")
fi

if ((${#PNGS[@]})); then
    LIVE=$(gh pr view "$URL" --json body -q .body | grep -c "pr-assets/$TASK/" || true)
    [ "$LIVE" -eq "${#PNGS[@]}" ] || { echo "FAIL: PR body has $LIVE of ${#PNGS[@]} screenshots" >&2; exit 1; }
    echo "PASS: PR body carries ${#PNGS[@]} screenshots" >&2
fi
echo "$URL"
