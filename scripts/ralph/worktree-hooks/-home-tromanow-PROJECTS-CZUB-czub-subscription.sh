#!/bin/bash
# Worktree local-state hook for ~/PROJECTS/CZUB/czub-subscription.
# Invoked by worktree-setup.sh as: <this-script> <project_root> <worktree_path>
# Gitignored runtime files a fresh checkout lacks. (.env.local.example is
# tracked in git, so the worktree already has it.)
set -euo pipefail
ROOT="$1"
WT="$2"

cp "$ROOT/.env.local" "$WT/.env.local"

# Real install, not a symlink to the root's node_modules: the root copy can be
# stale after a merge. pnpm hard-links from its store, so this takes seconds.
# CI=true stops pnpm waiting on a purge confirmation nobody can answer.
(cd "$WT" && CI=true pnpm install --frozen-lockfile --prefer-offline >&2) \
    || echo "WARN: pnpm install failed — run it in the worktree" >&2

# Guard: everything this hook placed must be ignored in the worktree,
# else a .gitignore change could make a secret committable.
for f in .env.local; do
    git -C "$WT" check-ignore -q "$f" || { echo "ERROR: $f is not gitignored in worktree — refusing to leave it" >&2; rm -f "$WT/$f"; exit 1; }
done
