#!/usr/bin/env bash
# Uncommitted changes for the folder this runs in: its own repo, or every repo below it (no repo here).
# Paths print relative to the base (repo root, or this folder), with the repo folder prefixed.
set -uo pipefail
if root=$(git rev-parse --show-toplevel 2>/dev/null); then
  cd "$root"; repos=.
else
  repos=$(find . -mindepth 2 -maxdepth 4 -name .git -not -path '*/node_modules/*' -printf '%h\n' | sed 's|^\./||' | sort)
  [ -z "$repos" ] && { echo "No git repository here or below $(pwd)."; exit 0; }
fi
clean=()
for r in $repos; do
  st=$(git -C "$r" status --porcelain=v1 2>&1) || { echo "## $r: git error: $st"; continue; }
  [ -z "$st" ] && { clean+=("$r"); continue; }
  pre=$([ "$r" = . ] && echo "" || echo "$r/")
  echo "## repo ${r}"
  printf '%s\n' "$st" | awk -v p="$pre" '{ print substr($0,1,3) p substr($0,4) }'
  git -C "$r" diff --stat | sed 's/^/   /'   # per-file line counts, paths relative to that repo
done
[ ${#clean[@]} -gt 0 ] && echo "## clean repos: ${clean[*]}"
exit 0
