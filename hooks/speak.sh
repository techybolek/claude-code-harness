#!/usr/bin/env bash
[ -n "$SHADOW_NAME" ] && exit 0  # shadow panes: never speak or cut off the main session
# Stop hook: speak the last assistant reply via edge-tts.
VOICE="${CLAUDE_TTS_VOICE:-en-US-AriaNeural}"
MAX=400
OUT=/tmp/claude-speak.mp3
PIDFILE=/tmp/claude-speak.pid
FLAG="$HOME/.claude/tts-on"

stop() { [ -f "$PIDFILE" ] && kill -- -"$(cat "$PIDFILE")" 2>/dev/null; rm -f "$PIDFILE"; }

case "$1" in
  stop) stop; exit 0 ;;
  toggle)
    if [ -f "$FLAG" ]; then rm -f "$FLAG"; stop; echo "TTS off"; else touch "$FLAG"; echo "TTS on"; fi
    exit 0 ;;
esac
[ -f "$FLAG" ] || exit 0

# last_assistant_message (v2.1.47+) avoids the transcript-flush race.
text=$(jq -r '.last_assistant_message // empty')
[ -n "$text" ] || exit 0

# Drop code blocks, tables, markdown symbols, links; collapse whitespace.
text=$(printf '%s' "$text" \
  | sed '/^```/,/^```/d; /^|/d' \
  | sed -E 's/\[([^]]*)\]\([^)]*\)/\1/g; s/[*_`#>]//g; s/https?:[^ ]*//g' \
  | tr '\n' ' ' | tr -s ' ' | cut -c1-$MAX)
[ -n "${text// }" ] || exit 0

# Stop previous playback.
stop

export VOICE OUT text
setsid bash -c '"$HOME/.local/bin/edge-tts" --voice "$VOICE" --text "$text" --write-media "$OUT" \
  && paplay --server=unix:/mnt/wslg/PulseServer "$OUT"' >/dev/null 2>&1 < /dev/null &
echo $! > "$PIDFILE"
exit 0
