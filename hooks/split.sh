#!/usr/bin/env bash
# /split: fork this Claude session into a new pane beside it, in herdr or in Agent Manager.
# Runs as a UserPromptSubmit hook and blocks the prompt, so Main gets no turn.
set -uo pipefail
in=$(cat)
prompt=$(jq -r '.prompt' <<<"$in")
[[ "$prompt" =~ ^/split([[:space:]]|$) ]] || exit 0

NOTICE="NOTICE: this conversation was split from another conversation that is still running. Do not continue any earlier work from this history. Expect the other conversation to be changing files in the same working directory at the same time. Act only on what the user asks next. Reply only with a one-line confirmation and wait."
HELP="/split [--help]
Fork this whole conversation into a new pane beside this one (herdr or Agent Manager). Main is not changed.
The fork starts with a notice that Main is still running and may change files.
Branching at a chosen message is not supported (Claude Code can only fork the whole session).
Needs: claude running in a herdr pane (HERDR_ENV=1) or an Agent Manager session (AM_SESSION_ID)."

out() { jq -n --arg r "$1" '{decision:"block",reason:$r}'; exit 0; }
fail() { out "/split refused: $1"; }

arg=$(sed -E 's#^/split[[:space:]]*##; s/[[:space:]]+$//' <<<"$prompt")
[[ -z "$arg" ]] || { [[ "$arg" == "--help" || "$arg" == "-h" ]] && out "$HELP"; out "/split: unknown argument \"$arg\"
$HELP"; }

sid=$(jq -r '.session_id' <<<"$in")
cwd=$(jq -r '.cwd' <<<"$in")
tr=$(jq -r '.transcript_path' <<<"$in")
# Claude writes the transcript only after the first message; --resume needs it.
[[ -f "$tr" ]] && grep -q '"type":"user"' "$tr" || fail "no messages to fork yet (send a message first)"
# Agent Manager: its server starts the copy as a new session and shows it to the right.
if [[ -n "${AM_SESSION_ID:-}" ]]; then
  r=$(curl -sS --max-time 30 -H 'content-type: application/json' -d "$(jq -n --arg c "$sid" '{conversation:$c}')" \
    "http://127.0.0.1:${AM_PORT:-7681}/api/sessions/$AM_SESSION_ID/split" 2>&1) || fail "agent-manager: $r"
  name=$(jq -r '.name // empty' <<<"$r" 2>/dev/null)
  [[ -n "$name" ]] || fail "agent-manager: $r"
  out "Split into session $name: whole conversation forked."
fi

pane=${HERDR_PANE_ID:-}
[[ "${HERDR_ENV:-}" == 1 && -n "$pane" ]] || fail "not running inside a herdr pane or an Agent Manager session"

info=$(herdr pane get "$pane" 2>&1) || fail "herdr pane get: $info"
agent=$(jq -r '.result.pane.agent // ""' <<<"$info")
reported=$(jq -r '.result.pane.agent_session.value // ""' <<<"$info")
[[ "$agent" == claude && "$reported" == "$sid" ]] || fail "pane $pane is not verifiably running this claude session"

r=$(herdr pane split "$pane" --direction right --cwd "$cwd" --no-focus 2>&1) || fail "herdr pane split: $r"
np=$(jq -r '.result.pane.pane_id' <<<"$r")
name="split-${sid: -6}"  # a second split of the same session gets -2, -3, ...
taken=$(herdr agent list 2>/dev/null | jq -r '.result.agents[].name // empty')
for i in $(seq 2 99); do grep -qx "$name" <<<"$taken" || break; name="split-${sid: -6}-$i"; done
if ! r=$(herdr agent start "$name" --kind claude --pane "$np" --timeout 20000 -- --resume "$sid" --fork-session "$NOTICE" 2>&1); then
  herdr pane close "$np" >/dev/null 2>&1
  fail "herdr agent start: $r"
fi
out "Split into pane $np ($name): whole conversation forked."
