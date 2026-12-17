#!/usr/bin/env python3
"""Tell the session when the WSL egress firewall blocked something during its Bash command.

The firewall logs each block to the kernel log as `fw-blocked:` / `fw-blocked6:` with the
sending UID, but not the process, and every session runs as the same user. So the hook
stamps the start of each Bash call (PreToolUse) and, when it ends (PostToolUse /
PostToolUseFailure), reports this user's blocks logged in between. Without it, a session
sees only "connection refused" and tends to retry or misdiagnose.

Usage (settings.json): `fw_blocked.py pre` on PreToolUse, `fw_blocked.py post` on the
other two. Silent and exit 0 on any error or when there is no firewall.
"""
import json
import os
import re
import subprocess
import sys
import time

FIREWALL = "/usr/local/sbin/init-firewall.sh"
STAMPS = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "fw-blocked-stamps")
MAX_LINES = 8


def stamp_path(tool_use_id):
    return os.path.join(STAMPS, re.sub(r"[^A-Za-z0-9_-]", "_", tool_use_id))


def pre(event):
    os.makedirs(STAMPS, exist_ok=True)
    with open(stamp_path(event["tool_use_id"]), "w") as f:
        f.write(str(time.time()))


def blocks_since(start):
    out = subprocess.run(
        ["journalctl", "-k", "--since", "@%d" % int(start), "--no-pager", "-q", "-o", "json",
         "--output-fields", "MESSAGE", "--grep", "fw-blocked"],
        capture_output=True, text=True, timeout=5,
    ).stdout
    uid = "UID=%d " % os.getuid()
    seen = {}
    for raw in out.splitlines():
        entry = json.loads(raw)
        # --since has whole-second precision; drop what was logged before the command.
        if int(entry["__REALTIME_TIMESTAMP"]) / 1e6 < start:
            continue
        line = entry.get("MESSAGE") or ""
        if not isinstance(line, str) or uid not in line + " ":
            continue
        f = dict(re.findall(r"(DST|PROTO|DPT)=(\S+)", line))
        key = "%s %s/%s" % (f.get("DST", "?"), f.get("PROTO", "?").lower(), f.get("DPT", "-"))
        seen[key] = seen.get(key, 0) + 1
    return seen


def post(event, name):
    path = stamp_path(event["tool_use_id"])
    try:
        with open(path) as f:
            start = float(f.read())
        os.remove(path)
    except OSError:
        return
    seen = blocks_since(start)
    if not seen:
        return
    items = ["%s (%dx)" % (k, n) for k, n in list(seen.items())[:MAX_LINES]]
    more = len(seen) - len(items)
    msg = (
        "The egress firewall blocked these connections while this command ran: "
        + "; ".join(items) + (" and %d more" % more if more else "") + ". "
        "This is the allow-list, not a network fault, so a retry gets the same result. "
        "Find the host with dig/curl and follow the wsl-firewall-diag skill, or ask the user to "
        "allow it. Another session running at the same time could have caused some of these."
    )
    print(json.dumps({"hookSpecificOutput": {"hookEventName": name, "additionalContext": msg}}))


def main():
    if not os.path.exists(FIREWALL):
        return
    event = json.load(sys.stdin)
    if event.get("tool_name") != "Bash" or not event.get("tool_use_id"):
        return
    if sys.argv[1:] == ["pre"]:
        pre(event)
    else:
        post(event, event.get("hook_event_name", "PostToolUse"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
