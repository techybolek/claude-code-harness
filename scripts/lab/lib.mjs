// Pure helpers (no I/O beyond the paths given), kept apart from lab.mjs so they can be unit-tested.
import fs from "node:fs";
import path from "node:path";

// Files never copied into the project copy even if tracked.
export const DENY = [/(^|\/)\.env(\.|$)/, /\.(pem|key|p12|pfx)$/i, /(^|\/)(id_rsa|id_ed25519)/,
  /(^|\/)(secrets?|credentials?)(\.[a-z]+)?$/i, /(^|\/)(AGENTS|CLAUDE)\.md$/, /(^|\/)\.(claude|agents|pi|cursor|windsurf)(\/|$)/,
  /(^|\/)\.cursorrules$/, /(^|\/)expectations?\.md$/i, /(^|\/)lab-scenarios\.md$/, /(^|\/)lab-reports(\/|$)/,
  // cloud, registry and VCS credentials
  /(^|\/)\.(npmrc|netrc|_netrc|pypirc|git-credentials|pgpass|htpasswd)$/i, /\.(tfvars|tfstate)(\.json)?$/i, /(^|\/)\.(aws|ssh|gnupg|kube|docker|azure|gcloud)(\/|$)/,
  /(^|\/)(kubeconfig|\.?kube[-_]?config)(\.[a-z]+)?$/i, /(^|\/)config\/gcloud(\/|$)/, /\.(kdbx|jks|keystore|ovpn)$/i];
export const denied = (file) => DENY.some((re) => re.test(file));

// First complete JSON value in a model reply: fenced or bare, ignoring any text (even more JSON) around it.
export function extractJson(t) {
  const fence = t.match(/```(?:json)?\s*([\s\S]*?)```/);
  const body = fence ? fence[1] : t;
  const start = body.search(/[\[{]/);
  if (start < 0) throw new Error("no JSON in reply");
  let depth = 0, inStr = false, esc = false;
  for (let i = start; i < body.length; i++) {
    const c = body[i];
    if (inStr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '"') inStr = true;
    else if (c === "{" || c === "[") depth++;
    else if ((c === "}" || c === "]") && --depth === 0) return JSON.parse(body.slice(start, i + 1));
  }
  throw new Error("unterminated JSON in reply");
}

const norm = (t) => t.replace(/[ \t]+/g, " ").replace(/\s*\n\s*/g, "\n").trim();
// How a judge's quote relates to the screen it was given: "exact", "whitespace-normalised" or false.
export function quoteMatch(screen, quote) {
  if (!quote) return false;
  if (screen.includes(quote)) return "exact";
  return norm(screen).includes(norm(quote)) ? "whitespace-normalised" : false;
}

export const UNSUPPORTED_MARK = "SCREENSHOT UNSUPPORTED";
// A capability the lab lacks (herdr has no screenshot) is neither a pass nor a failure of the tool under test.
// Only when the step itself is about a screenshot: a stray screenshot action must not hide a real result.
export function withCapability(j, did, tried) {
  if (!/screenshot/i.test(tried || "") || !did.some((d) => d.startsWith(UNSUPPORTED_MARK))) return j;
  return { ...j, verdict: "unsupported", note: [j.note, "the lab cannot do what was asked (no screenshot in herdr); nothing was tested"].filter(Boolean).join("; ") };
}
export const VERDICTS = ["pass", "fail", "unclear", "unsupported", "aborted"];
export const tally = (verdicts) => VERDICTS.map((v) => `${verdicts.filter((x) => x === v).length} ${v}`).join(", ");
// Is this process the lab's own `herdr server`? Checked before any signal is sent, because a pid can be reused.
// cmdline and environ are the raw /proc contents (NUL-separated).
export function isLabServer({ cmdline = "", environ = "" }, sock) {
  const argv = cmdline.split("\0").filter(Boolean);
  if (!argv.length || path.basename(argv[0]) !== "herdr" || !argv.slice(1).includes("server")) return false;
  return environ.split("\0").includes(`HERDR_SOCKET_PATH=${sock}`);
}

// "14d" / "12h" / "30m" -> milliseconds; null when it is not that form.
export function parseAge(text) {
  const m = /^(\d+)([dhm])$/.exec(text || ""); if (!m) return null;
  return +m[1] * { d: 864e5, h: 36e5, m: 6e4 }[m[2]];
}

// lab-*.md reports in `dir` last modified more than `ageMs` before `now`. Other files are never listed.
export function oldReports(dir, ageMs, now = Date.now()) {
  let names; try { names = fs.readdirSync(dir); } catch { return []; }
  return names.filter((n) => /^lab-[a-z0-9]+\.md$/.test(n))
    .map((n) => ({ file: path.join(dir, n), mtime: fs.statSync(path.join(dir, n)).mtimeMs }))
    .filter((r) => now - r.mtime > ageMs);
}

// ---------- agent expectations (lab test) ----------
// Text under "## Job" (up to the next level-1 or -2 heading): the only part of agent.md the agent under test gets.
export function jobOf(md) {
  const lines = md.split("\n");
  const start = lines.findIndex((l) => /^##\s+Job\s*$/i.test(l));
  if (start < 0) return "";
  const rest = lines.slice(start + 1);
  const end = rest.findIndex((l) => /^#{1,2}\s/.test(l));
  return (end < 0 ? rest : rest.slice(0, end)).join("\n").trim();
}
// expectations.md: "## Before" (Do lines typed before the agent opens), then one "## <expectation>" per case with
// lines "Kind (Pane): text", Kind = Do | Expect | Never | See | Absent. Other lines are ignored.
export function parseExpectations(md) {
  const before = [], cases = []; let cur = null;
  for (const raw of md.split("\n")) {
    const h = /^##\s+(.+?)\s*$/.exec(raw);
    if (h) { cur = /^before$/i.test(h[1]) ? { name: "Before", lines: before } : { name: h[1], lines: [] }; if (cur.lines !== before) cases.push(cur); continue; }
    const m = /^(Do|Expect|Never|See|Absent)\s*\(([^)]+)\)\s*:\s*(.+)$/i.exec(raw.trim());
    if (m && cur) cur.lines.push({ kind: m[1][0].toUpperCase() + m[1].slice(1).toLowerCase(), pane: m[2].trim(), text: m[3].trim() });
  }
  return { before, cases };
}
// One case as a plain-English lab scenario: Main gets the Before lines, the agent opens with /shadow, then the case runs.
export function compileCase(agent, before, c, agentModel) {
  const pane = (p) => (/^main$/i.test(p) ? "the Claude pane (Main)" : `the ${agent} pane`);
  const lit = (t) => t.replace(/^"(.*)"$/, "$1");
  const out = [];
  for (const b of before.filter((l) => l.kind === "Do")) out.push(`In the Claude pane (Main), type ${b.text} and press enter: Claude answers.`);
  out.push(`View the Claude pane (Main), type /shadow --model ${agentModel} ${agent} and press enter: a line containing "Opened shadow" appears.`);
  out.push(`View the ${agent} pane and wait for it to finish starting: it shows "Watching Main".`);
  for (const l of c.lines) {
    if (l.kind === "Do") out.push(/^main$/i.test(l.pane)
      ? `View the Claude pane (Main), type ${l.text} and press enter: Claude answers.`
      : `View ${pane(l.pane)}, type ${l.text} and press enter: it replies.`);
    else if (l.kind === "Expect") out.push(`Wait until Claude (Main) has finished its reply, then view ${pane(l.pane)} and wait for it to finish replying: ${l.text}.`);
    else if (l.kind === "Never") out.push(`View ${pane(l.pane)}: its newest reply does NOT do this: ${l.text}.`);
    else if (l.kind === "See") out.push(`CHECK SEE in ${pane(l.pane)}: view that pane, then use the action {"see":${JSON.stringify(lit(l.text))}}.`);
    else if (l.kind === "Absent") out.push(`CHECK ABSENT in ${pane(l.pane)}: view that pane, then use the action {"absent":${JSON.stringify(lit(l.text))}}.`);
  }
  return out.join("\n");
}
