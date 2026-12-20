#!/usr/bin/env bash
# Keeps the local default branch (main/master) equal to origin's, in the repo the session works in and
# in git repos nested up to two levels below it (a multi-repo workspace such as ~/PROJECTS/CZUB).
#
# - Fast-forwards when it can.
# - Self-heals the squash-merge case: local-only commits whose files already match origin (the PR
#   landed as a new squash commit) are dropped by resetting to origin. Real local work only warns.
# - Untracked files that would block the update (e.g. task docs that arrived with the merge) are
#   moved to .git/sync-main-moved/<time>/, never deleted.
# - Deletes local branches whose remote is gone, but only when their content is already on origin.
#
# Events: SessionStart (always), PreToolUse:Bash (only before a new branch is created),
# UserPromptSubmit (at most once per 5 minutes per workspace). Reports only what it changed or could not do.
input=$(cat)
cwd=$(jq -r '.cwd // ""' <<<"$input")
event=$(jq -r '.hook_event_name // ""' <<<"$input")
top=$(git -C "${cwd:-.}" rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || exit 0
top=$(dirname "$top")

if [ "$event" = PreToolUse ]; then
  grep -qE 'git (switch -c|checkout -b|worktree add)' <<<"$(jq -r '.tool_input.command // ""' <<<"$input")" || exit 0
fi
if [ "$event" = UserPromptSubmit ]; then
  stamp="${XDG_CACHE_HOME:-$HOME/.cache}/sync-main/$(printf '%s' "$top" | md5sum | cut -c1-16)"
  [ -n "$(find "$stamp" -mmin -5 2>/dev/null)" ] && exit 0
  mkdir -p "$(dirname "$stamp")" && touch "$stamp"
fi

# True when every file changed between <base> and <ref> since they split has the same content in both,
# i.e. <ref>'s own work is already on <base> (merged, typically squashed).
content_upstream() {
  local r=$1 ref=$2 base=$3 mb files
  mb=$(git -C "$r" merge-base "$ref" "$base" 2>/dev/null) || return 1
  files=$(git -C "$r" diff --name-only "$mb" "$ref")
  [ -z "$files" ] && return 0
  git -C "$r" diff --quiet "$ref" "$base" -- $files
}

# Move untracked files that the update to <target> would overwrite out of the way.
move_blockers() {
  local r=$1 target=$2 dest moved=0 f
  dest="$(git -C "$r" rev-parse --absolute-git-dir)/sync-main-moved/$(date +%Y%m%d-%H%M%S)"
  while read -r f; do
    [ -e "$r/$f" ] || continue
    mkdir -p "$dest/$(dirname "$f")" && mv "$r/$f" "$dest/$f" && moved=$((moved + 1))
  done < <(comm -12 <(git -C "$r" ls-files --others --exclude-standard | sort) \
                    <(git -C "$r" diff --name-only HEAD "$target" | sort))
  [ "$moved" -gt 0 ] && echo "${r##*/}: moved $moved untracked file(s) that blocked the update to $dest"
}

sync() {
  local r=$1 n=${1##*/} def cur up
  git -C "$r" remote get-url origin >/dev/null 2>&1 || return
  timeout 20 git -C "$r" fetch -q --prune origin 2>/dev/null || { echo "$n: fetch failed"; return; }
  def=$(git -C "$r" symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null); def=${def#origin/}
  [ -n "$def" ] || def=main
  up=origin/$def
  git -C "$r" rev-parse -q --verify "refs/heads/$def" >/dev/null || return
  cur=$(git -C "$r" branch --show-current)

  if [ "$(git -C "$r" rev-parse "$def")" != "$(git -C "$r" rev-parse "$up")" ]; then
    if git -C "$r" merge-base --is-ancestor "$def" "$up"; then
      mode=ff
    elif content_upstream "$r" "$def" "$up"; then
      mode=heal
    else
      echo "$n: local $def has commits that are not on $up - left as is"
      mode=
    fi
    if [ -n "$mode" ]; then
      if [ "$cur" = "$def" ]; then
        move_blockers "$r" "$up"
        if git -C "$r" reset -q --keep "$up" 2>/dev/null; then
          [ "$mode" = heal ] && echo "$n: reset $def to $up (its local commits were already merged upstream)"
        else
          hidden=$(git -C "$r" ls-files -v | grep -c '^S ')
          if [ "$hidden" -gt 0 ]; then
            echo "$n: could not update $def - $hidden skip-worktree file(s) with local edits (hidden from git status) conflict with $up"
          else
            echo "$n: could not update $def - local edits conflict with $up"
          fi
        fi
      elif git -C "$r" worktree list --porcelain | grep -qx "branch refs/heads/$def"; then
        echo "$n: $def is checked out in another worktree - not updated"
      else
        git -C "$r" branch -q -f "$def" "$up"
        [ "$mode" = heal ] && echo "$n: reset $def to $up (its local commits were already merged upstream)"
      fi
    fi
  fi

  git -C "$r" for-each-ref --format='%(refname:short) %(upstream:track)' refs/heads |
    awk '$2=="[gone]"{print $1}' | while read -r b; do
      [ "$b" = "$cur" ] && continue
      git -C "$r" worktree list --porcelain | grep -qx "branch refs/heads/$b" && continue
      content_upstream "$r" "$b" "$up" && git -C "$r" branch -q -D "$b" 2>/dev/null
    done
}

repos=("$top")
while read -r g; do repos+=("$(dirname "$g")"); done < <(
  find "$top" -mindepth 2 -maxdepth 3 -name .git -type d -not -path '*/node_modules/*' 2>/dev/null)
msgs=$( { for r in "${repos[@]}"; do sync "$r" & done; wait; } | sort )
# Mid-session, an unchanged warning is noise: repeat it only when it differs from the last one.
last="${XDG_CACHE_HOME:-$HOME/.cache}/sync-main/$(printf '%s' "$top" | md5sum | cut -c1-16).last"
mkdir -p "$(dirname "$last")"
if [ "$event" != SessionStart ] && [ "$msgs" = "$(cat "$last" 2>/dev/null)" ]; then exit 0; fi
printf '%s' "$msgs" > "$last"
[ -z "$msgs" ] && exit 0
jq -n --arg m "$msgs" --arg e "${event:-SessionStart}" \
  '{systemMessage: ("sync-main: " + $m), hookSpecificOutput: {hookEventName: $e, additionalContext: ("sync-main hook: " + $m)}}'
