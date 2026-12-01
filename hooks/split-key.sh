#!/usr/bin/env bash
# Herdr key binding (prefix+shift+s) for /split: feeds split.sh a synthetic hook payload.
set -uo pipefail
pane=${HERDR_ACTIVE_PANE_ID:?}
export HERDR_PANE_ID=$pane HERDR_ENV=1
sid=$(herdr pane get "$pane" | jq -r '.result.pane.agent_session.value // ""')
cwd=${HERDR_ACTIVE_PANE_CWD:-$PWD}
tr="$HOME/.claude/projects/$(sed 's#[/.]#-#g' <<<"$cwd")/$sid.jsonl"
res=$(jq -n --arg s "$sid" --arg c "$cwd" --arg t "$tr" \
  '{prompt:"/split",session_id:$s,cwd:$c,transcript_path:$t}' | "$(dirname "$0")/split.sh" | jq -r .reason)
herdr notification show "/split" --body "$res"
