#!/bin/bash
#
# lib.sh - Shared helpers for the ralph scripts
# =============================================
# Sourced by worktree-setup.sh.
#
# All log output goes to stderr: worktree-setup.sh reserves stdout for the
# worktree path.

RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info()    { echo -e "${BLUE}[${LOG_PREFIX:-INFO}]${NC} $1" >&2; }
log_error()   { echo -e "${RED}[${LOG_PREFIX:-ERROR}]${NC} $1" >&2; }

# A worktree "exists" only if it is both registered AND live on disk (.git link
# present) — a registration alone survives `rm -rf worktrees/` and would make us
# skip creation, leaving later steps to run against a hollow directory that git
# resolves to the MAIN repo.
worktree_exists() {
    local project_root="$1" worktree_path="$2"
    git -C "$project_root" worktree list | grep -q "$worktree_path" && [ -f "$worktree_path/.git" ]
}
