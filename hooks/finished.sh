#!/usr/bin/env bash
[ -n "$SHADOW_NAME" ] && exit 0  # shadow panes: no sound
paplay --server=unix:/mnt/wslg/PulseServer "/home/tromanow/.claude/sounds/finished.wav" >/dev/null 2>&1 &
