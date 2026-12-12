#!/usr/bin/env python3
"""widget: small judged panels beside Main in herdr. Run `widget help` for the guide."""
import curses, json, os, readline, shlex, subprocess, sys, textwrap, threading, time
import urllib.request

PROJECT = os.environ.get("WIDGET_PROJECT") or os.path.expanduser("~/.claude")  # widgets live in PROJECT/widgets; default cwd for widgets without "cwd"; the lab sets WIDGET_PROJECT
WIDGETS = os.path.join(PROJECT, "widgets")
SELF = os.path.abspath(__file__)
RESERVED = {"r", "s", "q", "j", "k", "up", "down"}
LEVELS = ["ok", "info", "warn", "alert"]

GUIDE = f"""\
/widget — small panels beside Main in herdr. Nothing here adds a turn to Main.

Commands
  /widget                          list your widgets
  /widget help                     this guide
  /widget new <name> <description> open a setup pane beside Main; it asks for what the
                                   description leaves out, each with a suggested answer
  /widget open <name> [--sample]   show the widget beside Main and keep it there
                                   (--sample: read widgets/<name>/sample.txt, not the live source)
  /widget close <name>             remove the widget's pane beside this session
                                   (each session can have its own copy of a widget open)
  /widget sample <name>            gather live data once and save it as the sample

Files (widgets/<name>/ in {PROJECT})
  widget.json      source, model, effort, actions, refresh interval, cwd
                   ("cwd": "main" runs the source and actions in the folder of the session it sits beside)
  instructions.md  what the model judges — its only instructions
  sample.txt       saved data for repeatable checks (also: press s in the panel)

Sources (plain code gathers; the model has no tools and fetches nothing)
  "source": {{"kind": "command", "run": "git status --porcelain"}}      shell line, cwd = project
  "source": {{"kind": "script",  "run": "gather.sh"}}                    file in the widget folder
  "source": {{"kind": "command", "run": "python3 {SELF} conversations"}}
           built-in: every agent conversation in this herdr workspace
  "source": {{"kind": "command", "run": "python3 {SELF} prompts"}}
           built-in: the prompts you typed in the Main this widget sits beside
  "source": {{"kind": "mcp", "server": "<name>", "tool": "<tool>", "args": {{}}}}
           server from ~/.claude.json or .mcp.json; stdio or HTTP with static headers.
           claude.ai connectors (OAuth) are NOT supported.

Actions (run only when you press their key on the selected item)
  {{"key": "enter", "label": "Ask Main", "type": "main",  "template": "Review {{title}}"}}
  {{"key": "i",     "label": "Ignore",   "type": "shell", "template": "echo {{path}} >> .gitignore"}}
  {{"key": "x",     "label": "Dismiss",  "type": "dismiss"}}
  main  = send the text to Main as a prompt;  shell = run in the widget's cwd (values shell-quoted)
  dismiss = hide the item for good (remembered in .dismissed.json);  "dismiss": true on a main/shell
  action also hides the item once it succeeds
  Placeholders: {{title}} {{detail}} {{level}} and any key in the item's fields.
  Reserved keys: r s q j k ↑ ↓      "actions": [] = read-only items

Refresh and layout
  "refresh_seconds": N  re-run the source every N s; the model judges again only if the data changed
  "layout": "cards"     show every item's detail and fields under its title ("list": selected only)

Keyboard (herdr)
  prefix+i         list widgets with their letters; press a letter to open/close that widget
                   beside the pane you were in ("hotkey" in widget.json; missing = first free letter)

Panel keys
  ↑/↓ or j/k select   r refresh now (from the sample when opened on it)
  s save last data as sample   q close   plus the widget's action keys
"""


# ---------- config ----------
def wdir(name): return os.path.join(WIDGETS, name)


def load(name):
    p = os.path.join(wdir(name), "widget.json")
    if not os.path.exists(p):
        sys.exit(f"No widget '{name}'. Run /widget to list them.")
    cfg = json.load(open(p))
    cfg["instructions"] = open(os.path.join(wdir(name), "instructions.md")).read()
    return cfg


def herdr(*args):
    r = subprocess.run(["herdr", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip())
    return json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout


def pane_alive(pid):
    try:
        herdr("pane", "get", pid)
        return True
    except Exception:
        return False


def panes_file(name): return os.path.join(wdir(name), ".panes.json")


def open_panes(name):
    """{main pane: widget pane} for every live instance of this widget; dead ones are dropped."""
    p = panes_file(name)
    recs = json.load(open(p)) if os.path.exists(p) else {}
    live = {m: w for m, w in recs.items() if pane_alive(w)}
    if live != recs:
        set_panes(name, live)
    return live


def set_panes(name, recs):
    p = panes_file(name)
    if recs:
        json.dump(recs, open(p, "w"))
    elif os.path.exists(p):
        os.remove(p)


def record(name, main, pid=None):
    recs = open_panes(name)
    if pid: recs[main] = pid
    else: recs.pop(main, None)
    set_panes(name, recs)


def all_widget_panes():
    return {w for n in names() for w in open_panes(n).values()}


def run_cwd(cfg):
    """Where the source and shell actions run: "main" = the folder of the Main this panel serves."""
    if cfg.get("cwd") != "main":
        return cfg.get("cwd", PROJECT)
    main = os.environ.get("WIDGET_MAIN_PANE") or sys.exit("cwd 'main' needs a panel opened with /widget open")
    p = herdr("pane", "get", main)["result"]["pane"]
    return p.get("foreground_cwd") or p["cwd"]


# ---------- gather ----------
def mcp_server(name):
    for f in [os.path.join(PROJECT, ".mcp.json"), os.path.expanduser("~/.claude.json")]:
        if not os.path.exists(f):
            continue
        d = json.load(open(f))
        found = d.get("mcpServers", {}).get(name) or d.get("projects", {}).get(PROJECT, {}).get("mcpServers", {}).get(name)
        if found:
            return found
    raise RuntimeError(f"MCP server '{name}' not in .mcp.json or ~/.claude.json (claude.ai connectors are not reachable from code)")


def mcp_call(server, tool, args):
    cfg = mcp_server(server)
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "widget", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}},
    ]
    if cfg.get("type", "stdio") == "stdio":
        env = {**os.environ, **cfg.get("env", {})}
        p = subprocess.Popen([cfg["command"], *cfg.get("args", [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, env=env)
        p.stdin.write(json.dumps(msgs[0]) + "\n"); p.stdin.flush()
        reply = _read_id(p.stdout, 1)
        for m in msgs[1:]:
            p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
        reply = _read_id(p.stdout, 2)
        p.kill()
    elif cfg["type"] in ("http", "streamable-http"):
        session, reply = None, None
        for m in msgs:
            h = {"User-Agent": "widget-mcp/1", "Content-Type": "application/json", "Accept": "application/json, text/event-stream", **cfg.get("headers", {})}
            if session: h["Mcp-Session-Id"] = session
            req = urllib.request.Request(cfg["url"], data=json.dumps(m).encode(), headers=h, method="POST")
            with urllib.request.urlopen(req, timeout=60) as r:
                session = r.headers.get("Mcp-Session-Id") or session
                body = r.read().decode()
            if "id" in m:
                reply = _parse_http(body, m["id"])
    else:
        raise RuntimeError(f"MCP transport '{cfg['type']}' not supported")
    if "error" in reply:
        raise RuntimeError(f"MCP error: {reply['error']}")
    res = reply["result"]
    if res.get("structuredContent") is not None:
        return json.dumps(res["structuredContent"], indent=1)
    return "\n".join(c.get("text", json.dumps(c)) for c in res.get("content", []))


def _read_id(stream, i):
    for line in stream:
        m = json.loads(line)
        if m.get("id") == i:
            return m
    raise RuntimeError("MCP server closed before replying")


def _parse_http(body, i):
    cands = [l[5:].strip() for l in body.splitlines() if l.startswith("data:")] or [body]
    for c in cands:
        m = json.loads(c)
        if m.get("id") == i:
            return m
    raise RuntimeError("MCP reply missing")


def gather_live(name, cfg):
    s = cfg["source"]
    if s["kind"] == "mcp":
        return mcp_call(s["server"], s["tool"], s.get("args", {}))
    cmd = s["run"] if s["kind"] == "command" else shlex.quote(os.path.join(wdir(name), s["run"]))
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=run_cwd(cfg), timeout=120)
    if r.returncode:
        raise RuntimeError(f"source exited {r.returncode}: {r.stderr.strip()[:300]}")
    return r.stdout


def gather(name, cfg, sample):
    if sample:
        p = os.path.join(wdir(name), "sample.txt")
        if not os.path.exists(p):
            raise RuntimeError("no sample.txt — run /widget sample <name> or press s on a live panel")
        return open(p).read()
    return gather_live(name, cfg)


# ---------- judge ----------
SCHEMA = {"type": "object", "required": ["summary", "items"], "properties": {
    "summary": {"type": "string"},
    "items": {"type": "array", "items": {"type": "object", "required": ["title", "detail", "level", "fields"], "properties": {
        "title": {"type": "string"}, "detail": {"type": "string"},
        "level": {"type": "string", "enum": LEVELS},
        "fields": {"type": "object", "additionalProperties": {"type": "string"}}}}}}}

CONTRACT = """

---
You are the judge inside a small terminal panel. The user message is data gathered by plain code; you have no tools and must not ask for more.
Return one item per thing worth showing (none at all is a valid answer): title (≤60 chars), detail (1-3 sentences: your judgment), level (ok|info|warn|alert), fields (string values the panel's actions use: {fields}).
When the data tags records with [id:...], put that record's id in fields.id.
summary: one line overall."""


def claude_json(model, effort, system, user, schema):
    cmd = ["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config", "--setting-sources", "",
           "--no-session-persistence", "--disable-slash-commands", "--output-format", "json",
           "--system-prompt", system, "--json-schema", json.dumps(schema)]
    if effort:
        cmd += ["--effort", effort]
    r = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=300, cwd="/tmp")
    try:
        d = json.loads(r.stdout)
    except Exception:
        raise RuntimeError(f"claude -p failed: {(r.stderr or r.stdout).strip()[:300]}")
    if d.get("is_error") or d.get("structured_output") is None:
        raise RuntimeError(f"model error: {str(d.get('result'))[:300]}")
    return d["structured_output"]


def judge(cfg, data, handled=()):
    if handled:  # kept or dismissed earlier: the panel hides them; say so, so the summary does not count them
        data += "\n\n(Already handled by the user, make no items for these ids: " + ", ".join(sorted(handled)) + ")"
    fields = sorted({f for a in cfg.get("actions", []) for f in _placeholders(a["template"])} - {"title", "detail", "level"})
    system = cfg["instructions"] + CONTRACT.format(fields=", ".join(fields) or "none needed")
    return claude_json(cfg["model"], cfg.get("effort"), system, data[:150_000] or "(empty)", SCHEMA)


def _placeholders(t):
    import string
    return [f for _, f, _, _ in string.Formatter().parse(t) if f]


# ---------- actions ----------
def item_key(item):
    return item.get("fields", {}).get("id") or item["title"]


def dismissed(name):
    p = os.path.join(wdir(name), ".dismissed.json")
    return set(json.load(open(p))) if os.path.exists(p) else set()


def dismiss(name, item):
    keys = dismissed(name) | {item_key(item)}
    json.dump(sorted(keys), open(os.path.join(wdir(name), ".dismissed.json"), "w"))


def run_action(cfg, action, item):
    if action["type"] == "dismiss":
        return "dismissed", None
    vals = {"title": item["title"], "detail": item["detail"], "level": item["level"], **item.get("fields", {})}
    missing = [f for f in _placeholders(action["template"]) if f not in vals]
    if missing:
        return f"item has no {', '.join(missing)}", None
    if action["type"] == "main":
        main = os.environ.get("WIDGET_MAIN_PANE")
        if not main:
            return "no Main pane recorded — reopen with /widget open", None
        text = action["template"].format(**vals)
        try:
            herdr("agent", "prompt", main, text)
        except Exception:
            herdr("pane", "run", main, text)
        return f"sent to Main: {text[:80]}", None
    cmd = action["template"].format(**{k: shlex.quote(str(v)) for k, v in vals.items()})
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=run_cwd(cfg), timeout=120)
    return f"[{action['label']}] exit {r.returncode}", (r.stdout + r.stderr).strip()


# ---------- panel ----------
class Panel:
    def __init__(self, name, sample):
        self.name, self.sample = name, sample
        self.cfg = load(name)
        self.items, self.summary, self.sel = [], "", 0
        self.status, self.busy, self.data, self.stamp = "", False, None, "never"
        self.last = 0.0
        self.output = None  # (label, text) of the last shell action, shown under the detail
        self.lock = threading.Lock()

    def refresh(self, force=True):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._refresh, args=(force,), daemon=True).start()

    def _refresh(self, force):
        """Gather; judge only when forced (r, first load) or the gathered data changed."""
        try:
            self.cfg = load(self.name)  # pick up edited settings/instructions
            if force: self.status = "gathering…"
            data = gather(self.name, self.cfg, self.sample)
            if not force and data == self.data:
                self.status = f"unchanged · checked {time.strftime('%H:%M:%S')}"
                return
            self.status = f"judging with {self.cfg['model']}…"
            out = judge(self.cfg, data, dismissed(self.name))
            with self.lock:
                gone = dismissed(self.name)
                self.data, self.summary = data, out["summary"]
                self.items = [i for i in out["items"] if item_key(i) not in gone]
                self.sel = min(self.sel, max(0, len(self.items) - 1))
            self.stamp, self.status = time.strftime("%H:%M:%S"), ""
        except Exception as e:
            self.status = f"error: {e}"
        finally:
            self.last, self.busy = time.time(), False

    @staticmethod
    def card(it, W):
        lines = textwrap.wrap(it["detail"], W - 4)
        for k, v in it.get("fields", {}).items():
            lines += textwrap.wrap(f"{k}: {v}", W - 4, subsequent_indent="  ")
        return lines + [""]

    def keyname(self, ch):
        return {10: "enter", 13: "enter", curses.KEY_ENTER: "enter", curses.KEY_UP: "up", curses.KEY_DOWN: "down",
                9: "tab", 32: "space"}.get(ch, chr(ch) if 0 < ch < 256 else "")

    def draw(self, scr):
        scr.erase()
        H, W = scr.getmaxyx()
        put = lambda y, x, s, a=0: y < H and scr.addnstr(y, x, s, max(0, W - x - 1), a)
        src = "SAMPLE" if self.sample else "live"
        put(0, 0, f" {self.name} ", curses.A_REVERSE | curses.A_BOLD)
        put(0, len(self.name) + 3, f"{src} · {self.cfg['model']} · {self.stamp}", curses.A_DIM)
        summ = textwrap.wrap(self.summary or ("…" if self.busy else ""), W - 1)[:3]
        for i, line in enumerate(summ):
            put(1 + i, 0, line, curses.A_ITALIC)
        y = 2 + max(1, len(summ))
        acts = self.cfg.get("actions", [])
        cards = self.cfg.get("layout") == "cards"
        with self.lock:
            items = list(self.items)
        rows = [self.card(it, W) if cards else [] for it in items]
        room = max(3, H - y - 6 - (0 if cards else 6))
        top = self.sel  # first item shown: back up while the selected one still fits
        while top > 0 and sum(1 + len(r) for r in rows[top - 1:self.sel + 1]) <= room:
            top -= 1
        if not items:
            put(y, 0, "  (no items)" if self.stamp != "never" else "  loading…", curses.A_DIM); y += 1
        used = 0
        for i in range(top, len(items)):
            it = items[i]
            if used + 1 + len(rows[i]) > room and i > self.sel:
                break
            mark = {"ok": "·", "info": "i", "warn": "!", "alert": "‼"}[it["level"]]
            attr = curses.color_pair(LEVELS.index(it["level"]) + 1) | (curses.A_BOLD if cards else 0)
            if i == self.sel:
                attr |= curses.A_REVERSE
            put(y, 0, f" {mark} {it['title']}".ljust(W - 1), attr); y += 1
            for line in rows[i]:
                put(y, 3, line); y += 1
            used += 1 + len(rows[i])
        put(y, 0, "─" * (W - 1), curses.A_DIM); y += 1
        keys = "  ".join(f"[{a['key']}] {a['label']}" for a in acts) or "(no item actions)"
        for line in textwrap.wrap("item: " + keys, W - 1):
            put(y, 0, line, curses.A_BOLD); y += 1
        gen = "[r] refresh" + (" (sample)" if self.sample else "") + "  [s] save sample  [↑↓] select  [q] close"
        for line in textwrap.wrap(gen, W - 1):
            put(y, 0, line, curses.A_DIM); y += 1
        if items:
            body = [] if cards else textwrap.wrap(items[self.sel]["detail"], W - 3)
            if self.output:
                body += ["", "── " + self.output[0]] + [l[: W - 3] for l in self.output[1].splitlines()]
            for line in body[: max(0, H - y - 2)]:
                y += 1; put(y, 1, line)
        put(H - 1, 0, (self.status or " ")[: W - 1], curses.color_pair(4 if self.status.startswith("error") else 2))
        scr.refresh()

    def loop(self, scr):
        curses.curs_set(0)
        curses.use_default_colors()
        for i, c in enumerate([curses.COLOR_GREEN, curses.COLOR_CYAN, curses.COLOR_YELLOW, curses.COLOR_RED], 1):
            curses.init_pair(i, c, -1)
        scr.timeout(250)
        self.refresh()
        while True:
            every = self.cfg.get("refresh_seconds", 0)
            if every and not self.busy and time.time() - self.last >= every:
                self.refresh(force=False)
            self.draw(scr)
            ch = scr.getch()
            if ch == -1:
                continue
            k = self.keyname(ch)
            if k in ("down", "j"):
                self.sel, self.output = min(self.sel + 1, max(0, len(self.items) - 1)), None
            elif k in ("up", "k"):
                self.sel, self.output = max(self.sel - 1, 0), None
            elif k == "r":
                self.refresh()
            elif k == "s":
                if self.data is None:
                    self.status = "nothing gathered yet"
                else:
                    open(os.path.join(wdir(self.name), "sample.txt"), "w").write(self.data)
                    self.status = "saved sample.txt"
            elif k == "q":
                return
            else:
                a = next((a for a in self.cfg.get("actions", []) if a["key"] == k), None)
                if a and self.items:
                    try:
                        item = self.items[self.sel]
                        self.status, out = run_action(self.cfg, a, item)
                        self.output = (a["label"], out) if out else None
                        worked = self.status.endswith(" exit 0") or self.status.startswith("sent to Main")
                        ok = a["type"] == "dismiss" or (a.get("dismiss") and worked)
                        if ok:  # remembered, so the next judgment does not bring it back
                            dismiss(self.name, item)
                            with self.lock:
                                self.items = [i for i in self.items if item_key(i) != item_key(item)]
                                self.sel = min(self.sel, max(0, len(self.items) - 1))
                            self.output = None
                    except Exception as e:
                        self.status = f"error: {e}"


def cmd_panel(name, sample):
    p = Panel(name, sample)
    while True:  # keep the pane: a crash redraws instead of closing it
        try:
            curses.wrapper(p.loop)
            break
        except KeyboardInterrupt:
            break
        except Exception as e:
            p.status = f"error: {e}"
            time.sleep(1)
    pid = os.environ.get("HERDR_PANE_ID")
    if pid in open_panes(name).values():
        record(name, os.environ.get("WIDGET_MAIN_PANE"))
        herdr("pane", "close", pid)


# ---------- built-in source: conversations ----------
import re
CHROME = re.compile(r"esc to interrupt|ctrl\+c to|shift\+tab to cycle|-- INSERT --|\bctx:\d|^\s*\S\s+\w+…|\b\d+m? ?\d+s\b.*tokens|^\s*※ recap")


def screen_text(pid):
    """Recent screen text minus the input box and spinner/timer lines, so it only changes when the conversation does."""
    rows = herdr("pane", "read", pid, "--source", "visible").splitlines()  # visible only: reading history scrolls agent panes (flicker)
    rule = [i for i, r in enumerate(rows) if r.strip() and set(r.strip()) <= set("─━═")]
    if len(rule) >= 2 and rule[-1] >= len(rows) - 8:  # Claude-style input box: cut from its top rule
        rows = rows[:rule[-2]]
    rows = [r.rstrip() for r in rows if not CHROME.search(r)]
    return "\n".join(rows).strip()


def cmd_conversations():
    ws = os.environ.get("HERDR_WORKSPACE_ID") or sys.exit("Not inside a herdr pane (HERDR_WORKSPACE_ID unset).")
    skip = {os.environ.get("HERDR_PANE_ID")} | all_widget_panes()
    agents = [a for a in herdr("agent", "list")["result"]["agents"] if a["workspace_id"] == ws and a["pane_id"] not in skip]
    if not agents:
        return print(f"No agent conversations in workspace {ws}.")
    for a in agents:
        print(f"## pane {a['pane_id']} · {a['agent']}{' · ' + a['name'] if a.get('name') else ''} · status {a['agent_status']}"
              f" · {a.get('terminal_title_stripped', '')} · {a['cwd']}")
        print(screen_text(a["pane_id"]) or "(empty screen)")
        print()


# ---------- built-in source: prompts ----------
def transcript(main):
    """Main's Claude Code session transcript (.jsonl), found through the session id herdr reports for its pane."""
    a = next((a for a in herdr("agent", "list")["result"]["agents"] if a["pane_id"] == main), None)
    if not a or a.get("agent") != "claude":
        raise RuntimeError(f"pane {main} is not running Claude Code")
    proj = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", a["cwd"]))
    sid = a.get("agent_session", {}).get("value")
    if sid and os.path.exists(f"{proj}/{sid}.jsonl"):
        return f"{proj}/{sid}.jsonl"
    raise RuntimeError(f"no transcript for session {sid} in {proj}")


def typed_text(entry):
    """The prompt the person typed, or None for tool results, command output, reminders and other injected rows."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain"):
        return None
    c = entry["message"]["content"]
    if isinstance(c, list):
        if any(b.get("type") == "tool_result" for b in c):
            return None
        c = "\n".join(b.get("text", "") for b in c if b.get("type") == "text")
    c = c.strip()
    if not c or c.startswith("<local-command") or c.startswith("<system-reminder") or c.startswith("<command-name>"):
        return None
    return re.sub(r"<pasted_content[^>]*>|</pasted_content[^>]*>", "", c)


def cmd_prompts(last=30):
    main = os.environ.get("WIDGET_MAIN_PANE") or main_pane()
    rows = []
    for line in open(transcript(main)):
        try: e = json.loads(line)
        except ValueError: continue
        if (t := typed_text(e)):
            rows.append(f"[id:{e['uuid'][:8]}] {e.get('timestamp', '')[:16]}\n{t}")
    print("\n\n".join(rows[-last:]) if rows else "(no prompts yet)")


# ---------- commands ----------
def place_pane(main):
    """New pane in the column beside Main: below an open widget, else right of Main."""
    tab = lambda pid: herdr("pane", "get", pid)["result"]["pane"]["tab_id"]
    here = tab(main)
    anchor = next((o for o in all_widget_panes() if tab(o) == here), None)
    if anchor:
        return herdr("pane", "split", anchor, "--direction", "down", "--cwd", PROJECT, "--no-focus", "--env", f"WIDGET_MAIN_PANE={main}", "--env", f"WIDGET_PROJECT={PROJECT}")
    return herdr("pane", "split", main, "--direction", "right", "--ratio", "0.62", "--cwd", PROJECT, "--no-focus",
                 "--env", f"WIDGET_MAIN_PANE={main}", "--env", f"WIDGET_PROJECT={PROJECT}")


def main_pane():
    pid = os.environ.get("WIDGET_MAIN_PANE") or os.environ.get("HERDR_PANE_ID")
    if not pid:
        sys.exit("Not inside a herdr pane (HERDR_PANE_ID unset).")
    return pid


def cmd_open(name, sample):
    load(name)
    if sample and not os.path.exists(os.path.join(wdir(name), "sample.txt")):
        sys.exit(f"'{name}' has no sample.txt yet — run /widget sample {name} first.")
    main = main_pane()
    if (pid := open_panes(name).get(main)):
        return print(f"'{name}' is already open beside this session, in pane {pid}.")
    pid = place_pane(main)["result"]["pane"]["pane_id"]
    herdr("pane", "rename", pid, f"widget:{name}")
    record(name, main, pid)
    herdr("pane", "run", pid, f"exec python3 {shlex.quote(SELF)} panel {shlex.quote(name)}" + (" --sample" if sample else ""))
    print(f"Opened '{name}'{' on its sample' if sample else ''} in pane {pid} beside Main.")


def cmd_close(name):
    main = main_pane()
    pid = open_panes(name).get(main)
    if not pid:
        return print(f"'{name}' is not open beside this session.")
    record(name, main)  # forget first: closing our own pane (the setup's "n") ends this process
    herdr("pane", "close", pid)
    print(f"Closed '{name}' (pane {pid}).")


def cmd_sample(name):
    cfg = load(name)
    data = gather_live(name, cfg)
    open(os.path.join(wdir(name), "sample.txt"), "w").write(data)
    print(f"Saved {len(data)} bytes to widgets/{name}/sample.txt")


def names():
    return sorted(d for d in os.listdir(WIDGETS) if os.path.exists(os.path.join(WIDGETS, d, "widget.json"))) if os.path.isdir(WIDGETS) else []


def hotkeys():
    """{letter: name}; widgets without a "hotkey" get the first free letter of their name (saved to widget.json)."""
    keys, cfgs = {}, {n: json.load(open(os.path.join(wdir(n), "widget.json"))) for n in names()}
    for n, c in cfgs.items():
        if c.get("hotkey"): keys[c["hotkey"]] = n
    for n, c in cfgs.items():
        if c.get("hotkey"): continue
        k = next((ch for ch in n.lower() + "abcdefghijklmnoprstuvwxyz0123456789" if ch.isalnum() and ch != "q" and ch not in keys), None)
        if k:
            c["hotkey"], keys[k] = k, n
            json.dump(c, open(os.path.join(wdir(n), "widget.json"), "w"), indent=2)
    return dict(sorted(keys.items(), key=lambda kv: kv[1]))


def getkey():
    import termios, tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        return os.read(fd, 8).decode(errors="ignore")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def cmd_picker():
    """herdr popup: list widgets with their letters; a letter toggles that widget beside the pane you were in."""
    active = os.environ.get("HERDR_ACTIVE_PANE_ID") or main_pane()
    for n in names():  # pressed from inside a widget pane: act for the session it sits beside
        active = next((m for m, w in open_panes(n).items() if w == active), active)
    os.environ["WIDGET_MAIN_PANE"] = active
    keys = hotkeys()
    if not keys:
        print("No widgets yet — /widget new <name> <description>"); getkey(); return
    print(f"\033[1mWidgets\033[0m  (beside {active})\n")
    for k, n in keys.items():
        on = active in open_panes(n)
        print(f"  \033[1m[{k}]\033[0m {n:<22} {'\033[32m● open\033[0m' if on else '○'}")
    print("\n  letter: open/close    q/Esc: cancel")
    k = getkey()
    if k not in keys:
        return
    n = keys[k]
    try:
        cmd_close(n) if active in open_panes(n) else cmd_open(n, False)
        time.sleep(0.4)
    except (SystemExit, RuntimeError) as e:
        print(f"\n{e}\n(any key)"); getkey()


def cmd_list():
    ns = names()
    if not ns:
        return print("No widgets yet. /widget new <name> <description>   ·   /widget help")
    keys = {n: k for k, n in hotkeys().items()}
    print("Widgets (" + WIDGETS + "):")
    for n in ns:
        c = json.load(open(os.path.join(wdir(n), "widget.json")))
        where = open_panes(n)
        state = f"open ×{len(where)}" if where else "closed"
        smp = " +sample" if os.path.exists(os.path.join(wdir(n), "sample.txt")) else ""
        print(f"  [{keys.get(n, ' ')}] {n:<20} {state:<8}{smp:<8} {c.get('description', '')[:66]}")
    print("/widget open <name> [--sample] · /widget close <name> · /widget help · herdr prefix+i, then the letter: open/close")


def cmd_new(name, desc):
    if not name.replace("-", "").replace("_", "").isalnum():
        sys.exit("Name: letters, digits, - and _ only.")
    if os.path.exists(os.path.join(wdir(name), "widget.json")):
        sys.exit(f"'{name}' exists. Edit widgets/{name}/ or pick another name.")
    if not desc:
        sys.exit("Usage: /widget new <name> <description of the widget>")
    main = main_pane()
    pid = place_pane(main)["result"]["pane"]["pane_id"]
    herdr("pane", "rename", pid, f"widget:{name} (setup)")
    os.makedirs(wdir(name), exist_ok=True)
    record(name, main, pid)
    open(os.path.join(wdir(name), ".description"), "w").write(desc)
    herdr("pane", "run", pid, f"exec python3 {shlex.quote(SELF)} wizard {shlex.quote(name)}")
    print(f"Setup for '{name}' opened in pane {pid} beside Main — answer the questions there.")


# ---------- wizard ----------
DRAFT = {"type": "object", "required": ["title", "stated", "suggested", "instructions_md", "layout"], "properties": {
    "title": {"type": "string"}, "layout": {"type": "string", "enum": ["list", "cards"]},
    "stated": {"type": "object", "description": "Only what the description itself says; null when it says nothing.",
               "properties": {k: {"type": ["string", "null"]} for k in ["source", "judge", "model", "effort", "actions", "refresh"]},
               "required": ["source", "judge", "model", "effort", "actions", "refresh"]},
    "suggested": {"type": "object", "properties": {k: {"type": "string"} for k in ["source", "judge", "model", "effort", "actions", "refresh"]},
                  "required": ["source", "judge", "model", "effort", "actions", "refresh"]},
    "instructions_md": {"type": "string"}}}

WIZ_SYS = f"""You draft settings for a terminal widget from a user's description. Project dir: {PROJECT}.
Fields, each a single line in exactly these formats:
 source:  "cmd: <shell line>" | "script: <file in widget dir>" | "mcp: <server> <tool> <json args>"  (plain code gathers data; a model never fetches)
 judge:   what the model should judge about the data (one sentence)
 model:   haiku | sonnet | opus  (default haiku: small and fast)
 effort:  low | medium | high | xhigh | max | none  (Claude Code thinking level; default low)
 actions: "<key>=main[<label>]:<text to send to Main>; <key>=shell[<label>]:<shell line>; <key>=dismiss[<label>]" (label 1-3 words).
   Add +dismiss after the type to also remove the item once the action succeeds, e.g. "k=shell+dismiss[Keep]:echo {{memory}} >> NOTES.md".
   Shell actions run in the folder of the user's session (their project); values are shell-quoted automatically, never add quotes around {{field}}.— key is enter or one letter not in r,s,q,j,k; templates use {{title}}, {{detail}} or item field names like {{path}}
 refresh: seconds between automatic checks, 0 for manual only. "live", "as it changes", "real time", "keep up to date" mean 10, never 0. A check re-runs the source and calls the model only when the data changed, so 5-15 is cheap for a "live" widget.
 Read-only items (no actions) are written "none".
layout: "cards" when the user wants several facts per item visible at once, else "list".
Built-in source: "cmd: python3 {SELF} prompts" prints the prompts the user typed in Main (the session the widget sits beside), newest last, each tagged [id:...]. Use it for anything about what the user types or asks in Main.
Built-in source: "cmd: python3 {SELF} conversations" prints every agent conversation in the user's current herdr workspace (status, title, cwd, recent screen text), widget panes excluded. Use it for anything about the user's running conversations/agents.
"stated" holds a field only when the description clearly specifies it, else null. "suggested" holds your best concrete value for every field.
instructions_md: the judge model's instructions in Markdown (role, what to look for, how to set level ok/info/warn/alert, which fields to fill for the actions). Never tell it to fetch anything."""

PROMPTS = {"source": "Where does the data come from?  (cmd: … | script: … | mcp: <server> <tool> {json})",
           "judge": "What should the model judge about it?",
           "model": "Which model?  (haiku | sonnet | opus)",
           "effort": "Thinking level?  (low | medium | high | xhigh | max | none)",
           "actions": "What can you do with each item?  (<key>=main[label]:<text>; <key>=shell[label]:<cmd>; <key>=dismiss; add +dismiss to remove after)",
           "refresh": "Refresh every how many seconds?  (0 = only when you press r)"}


def ask(q, suggestion):
    readline.set_startup_hook(lambda: readline.insert_text(suggestion))
    try:
        return input(f"\n\033[1m{q}\033[0m\n  (suggested answer is filled in — Enter accepts, edit to change)\n> ").strip()
    finally:
        readline.set_startup_hook()


def parse_source(s):
    kind, _, rest = s.partition(":")
    kind, rest = kind.strip(), rest.strip()
    if kind == "cmd": return {"kind": "command", "run": rest}
    if kind == "script": return {"kind": "script", "run": rest}
    if kind == "mcp":
        server, tool, *args = rest.split(None, 2)
        return {"kind": "mcp", "server": server, "tool": tool, "args": json.loads(args[0]) if args else {}}
    raise ValueError("source must start with cmd:, script: or mcp:")


def parse_actions(s):
    if s.strip().lower().strip(".") in ("", "none", "read-only", "readonly", "no actions"):
        return []
    out = []
    for part in filter(None, (p.strip() for p in s.split(";"))):
        key, _, rest = part.partition("=")
        typ, _, tmpl = rest.partition(":")
        key, typ, label = key.strip(), typ.strip(), None
        if "[" in typ and typ.endswith("]"):
            typ, label = typ[:-1].split("[", 1)
        then_dismiss = typ.endswith("+dismiss")
        typ = typ.removesuffix("+dismiss")
        if key in RESERVED or typ not in ("main", "shell", "dismiss") or (typ != "dismiss" and not tmpl.strip()):
            raise ValueError(f"bad action '{part}' (key not in r s q j k; type main, shell or dismiss)")
        label = label or {"main": "→ Main", "dismiss": "Dismiss"}.get(typ) or tmpl.strip().split()[0]
        out.append({"key": key, "label": label, "type": typ, "template": tmpl.strip()} | ({"dismiss": True} if then_dismiss else {}))
    return out


def cmd_wizard(name):
    d = wdir(name)
    desc = open(os.path.join(d, ".description")).read()
    print(f"\033[1mNew widget '{name}'\033[0m\n{desc}\n\nDrafting from your description (haiku)…", flush=True)
    try:
        draft = claude_json("haiku", "low", WIZ_SYS, desc, DRAFT)
    except Exception as e:
        print(f"Draft failed ({e}); asking everything.")
        draft = {"title": name, "stated": {k: None for k in PROMPTS}, "suggested": {"source": "cmd: ", "judge": desc,
                 "model": "haiku", "effort": "low", "actions": "enter=main:Look into {title}", "refresh": "0"},
                 "instructions_md": f"# {name}\n\n{desc}\n"}
    def check(k, v):
        {"source": parse_source, "actions": parse_actions}.get(k, str)(v)
        if k == "refresh": int(v)
        if k in ("model", "effort") and v not in ("haiku", "sonnet", "opus", "low", "medium", "high", "xhigh", "max", "none"):
            raise ValueError(f"unknown {k} '{v}'")
        if k in ("source", "judge") and not v.strip():
            raise ValueError("needs an answer")

    vals = {}
    for k, q in PROMPTS.items():
        stated = draft["stated"].get(k)
        if stated:
            try:
                check(k, stated)
                vals[k] = stated
                print(f"\n{k}: {stated}   \033[2m(from your description)\033[0m")
                continue
            except Exception as e:  # description said it, but not in a usable form: ask, suggesting the fix
                print(f"\n{k}: your description says “{stated}” — {e}")
        while True:
            v = ask(q, draft["suggested"][k])
            try:
                check(k, v)
                vals[k] = v; break
            except Exception as e:
                print(f"  ✗ {e}")
    cfg = {"name": name, "description": desc, "source": parse_source(vals["source"]),
           "model": vals["model"], "effort": None if vals["effort"] == "none" else vals["effort"],
           "actions": parse_actions(vals["actions"]), "refresh_seconds": int(vals["refresh"]), "cwd": "main",
           "layout": draft.get("layout") if draft.get("layout") in ("list", "cards") else "list"}
    instr = draft["instructions_md"]
    if draft["stated"].get("judge") is None and vals["judge"] != draft["suggested"]["judge"]:
        instr += f"\n\n## What to judge (from the user)\n{vals['judge']}\n"
    json.dump(cfg, open(os.path.join(d, "widget.json"), "w"), indent=2)
    print(f"\nhotkey: prefix+i then {next(k for k, n in hotkeys().items() if n == name)}   \033[2m(\"hotkey\" in widget.json)\033[0m")
    open(os.path.join(d, "instructions.md"), "w").write(instr)
    os.remove(os.path.join(d, ".description"))
    print(f"\nlayout: {cfg['layout']}   \033[2m(suggested; change in widget.json)\033[0m")
    print(f"\nSaved widgets/{name}/widget.json and instructions.md.")
    if input("Open it here now? [Y/n] ").strip().lower() in ("", "y", "yes"):
        herdr("pane", "rename", os.environ["HERDR_PANE_ID"], f"widget:{name}")
        os.execvp("python3", ["python3", SELF, "panel", name])
    cmd_close(name)


def main(argv):
    if len(argv) == 1 and " " in argv[0]:  # the mod passes the raw argument line
        raw = argv[0].strip()
        if raw.split(None, 1)[0] == "new":  # the description is free text (apostrophes, quotes): keep it verbatim
            argv = raw.split(None, 2)
        else:
            try: argv = shlex.split(raw)
            except ValueError: argv = raw.split()
    if not argv or argv == [""]:
        return cmd_list()
    c, rest = argv[0], argv[1:]
    opts = [a for a in rest if a.startswith("--")]
    pos = [a for a in rest if not a.startswith("--")]
    try:
        if c in ("help", "-h", "--help"): print(GUIDE)
        elif c == "list": cmd_list()
        elif c == "new" and pos: cmd_new(pos[0], " ".join(pos[1:]))
        elif c == "open" and pos: cmd_open(pos[0], "--sample" in opts)
        elif c == "close" and pos: cmd_close(pos[0])
        elif c == "sample" and pos: cmd_sample(pos[0])
        elif c == "panel" and pos: cmd_panel(pos[0], "--sample" in opts)
        elif c == "wizard" and pos: cmd_wizard(pos[0])
        elif c == "conversations": cmd_conversations()
        elif c == "picker": cmd_picker()
        elif c == "prompts": cmd_prompts()
        else: print(f"Unknown: {' '.join(argv)}\n\n{GUIDE}")
    except RuntimeError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
