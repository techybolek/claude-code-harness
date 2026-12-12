#!/usr/bin/env bash
# Is a Ralph task really finished? Checks what an iteration claims when it reports all_done.
# Usage: check-done.sh <worktree> <project-root> <task>
# Prints {"done": true|false, "problems": [...]} and exits 0 when done, 1 when not, 2 on bad usage.
set -u
WT=${1:?worktree} ROOT=${2:?project root} TASK=${3:?task}
problems=()

[ -s "$WT/.runs/$TASK/SUMMARY.md" ] || problems+=("missing $WT/.runs/$TASK/SUMMARY.md")

if ! dirty=$(git -C "$WT" status --porcelain 2>&1); then
  problems+=("git status failed in $WT: $dirty")
else
  dirty=$(printf '%s\n' "$dirty" | grep -vE '^\?\? \.runs/|^$' | head -5)
  [ -z "$dirty" ] || problems+=("uncommitted changes: $(printf '%s' "$dirty" | tr '\n' ';')")
fi

TASKS="$ROOT/SPEC/ACTIVE/$TASK/tasks.md"
if [ ! -f "$TASKS" ]; then
  problems+=("missing $TASKS")
else
  open=$(grep -cE '^\s*([-*]|[0-9]+[.)]) \[ \]' "$TASKS")
  [ "$open" -eq 0 ] || problems+=("$open unticked item(s) in tasks.md")
  grep -qE '^\s*([-*]|[0-9]+[.)]) \[[xX]\]' "$TASKS" || problems+=("tasks.md has no ticked items")
fi

python3 -c 'import json,sys; p=sys.argv[1:]; print(json.dumps({"done": not p, "problems": p}))' "${problems[@]}"
[ ${#problems[@]} -eq 0 ]
