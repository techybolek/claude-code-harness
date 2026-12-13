export const meta = {
  name: 'ralph-flow',
  description: 'Ralph implement loop, workflow-native: sequential fresh-context iterations over a SPEC/ACTIVE task in a shared worktree, structured status instead of <ralph> markers',
  whenToUse: 'Launched by /ralph:ship. Args: { projectRoot, docsRoot? (where SPEC/ACTIVE/<task> lives: the worktree when SPEC/ is tracked; default projectRoot), taskDir, worktreePath, maxIterations?, model? }. Review stage stays outside: on all_done the launcher runs review-flow-only with repoRoot = the worktree (/ralph:ship steps 5–7).',
  phases: [
    { title: 'Implement', detail: 'loop-until-done; one fresh-context agent per iteration; structured item_done/all_done/blocked; all_done checked by check-done.sh; 2 iterations without progress = stalled' },
  ],
}

// ---------- input ----------
// Workflow-native replacement for ralph.sh's bash loop (motivated by the
// 0002-e2e-portal-pages post-mortem, 2026-08-03): structured output kills the
// marker-grep spoof class by construction, agent() prompts never touch argv/ps,
// iteration history is journaled harness-side (no hand-written timestamps, no
// overwritten iter logs), and a dead agent gets one retry.
// AGENT_PROMPT.md remains the single source of the work contract; this script
// only overrides its transport-specific sections (markers, progress log) and
// adds the headless-execution rules the 0002 run showed agents need.
const _args = typeof args === 'string' ? JSON.parse(args) : (args ?? {})
const projectRoot = _args.projectRoot
const taskDir = _args.taskDir
const worktreePath = _args.worktreePath
const docsRoot = _args.docsRoot || projectRoot
const docsTracked = docsRoot === worktreePath
const maxIterations = Number.isInteger(_args.maxIterations) && _args.maxIterations > 0 ? _args.maxIterations : 20
// Full model ID always — aliases like 'opus' silently resolve to the session
// model since CLI 2.1.219.
const model = typeof _args.model === 'string' && _args.model ? _args.model : 'claude-opus-5-5'
if (!projectRoot || !taskDir || !worktreePath) {
  return { status: 'FAILED', stage: 'input', reason: `Invalid args: need projectRoot, taskDir, worktreePath (got ${JSON.stringify(_args)}). The launcher runs worktree-setup.sh first and passes its output.` }
}

// ---------- schema ----------
// Agent-reported friction: /ralph:ship appends it to ~/.claude/state/friction.jsonl,
// /harness:steward reads it as evidence.
const FRICTION = {
  type: 'array',
  items: {
    type: 'object', required: ['scope', 'what', 'wanted'],
    properties: {
      scope: { enum: ['harness', 'project'] },
      what: { type: 'string' }, wanted: { type: 'string' }, cost: { type: 'string' },
      files: { type: 'array', items: { type: 'string' } },
    },
  },
}
const ITER_REPORT = {
  type: 'object', required: ['status', 'summary'],
  properties: {
    status: { enum: ['item_done', 'all_done', 'blocked'] },
    summary: { type: 'string' },
    items_completed: { type: 'array', items: { type: 'string' } },
    commit_sha: { type: 'string' },
    tests_written: { type: 'number' },
    tests_passed: { type: 'number' },
    regression_passed: { type: ['boolean', 'null'] },
    blocked_reason: { type: 'string' },
    friction: FRICTION,
  },
}

// ---------- prompt ----------
function iterPrompt(i, history) {
  const historyBlock = history.length
    ? `## Prior iterations (orchestrator-recorded — this replaces reviewing ralph_progress.txt)
${history.map(h => `- iter ${h.iteration}: ${h.status}${h.commit_sha ? ` (commit ${h.commit_sha})` : ''} — ${h.summary}`).join('\n')}`
    : `## Prior iterations
None — this is iteration 1. Do NOT run the full suite at startup — it runs exactly once, right before all_done (per AGENT_PROMPT).`

  return `You are iteration ${i} of the Ralph loop (workflow-native transport) for task ${taskDir}. You have a fresh context: everything you need is in the task docs, git history, and the prior-iteration list below.

Read ~/.claude/scripts/ralph/prompts/AGENT_PROMPT.md IN FULL and follow it, with these BINDING overrides:

## Paths
- Working tree (the ONLY place you modify code): ${worktreePath} — branch ralph/${taskDir}. Your default cwd is NOT the worktree: cd there explicitly in every Bash call.
- Task docs: ${docsRoot}/SPEC/ACTIVE/${taskDir}/{tasks,context}.md (plus plan.md if an older task has one; the source spec path is on the **Source spec:** line). Update tasks.md and context.md there per AGENT_PROMPT.${docsTracked
    ? ' SPEC/ is tracked: these docs are part of the branch, so commit your tasks.md/context.md updates with your work, and save screenshots for the PR in that folder too.'
    : ' SPEC/ is gitignored and exists only in the main checkout.'}
- Modify nothing else under ${projectRoot}. Starting/restarting shared dev services (backend, ng serve, project skills like restart-backend) is allowed and encouraged when the environment is down.

## Output contract — replaces AGENT_PROMPT's OUTPUT MARKERS section
Do NOT print <ralph>...</ralph> markers; they are inert here. Return structured output instead:
- status: "item_done" (this iteration's selected items complete and committed; more tasks.md items remain) | "all_done" (every tasks.md item checked, SUMMARY.md written, all work committed) | "blocked" (AGENT_PROMPT's ERROR_STOP cases)
- summary: what you completed and HOW you verified it 
- items_completed (task ids, e.g. ["P1-2","P1-3"]), commit_sha, tests_written, tests_passed, regression_passed (null if not run), blocked_reason (blocked only)
- friction (omit when none): anything that cost you real time and would cost the next agent the same — an instruction that was unclear or wrong, a missing script or doc, an environment step you had to work out. One entry each: scope "harness" (the cause is under ~/.claude: prompts, commands, scripts, skills) or "project" (the cause is in this repo or its environment), what happened, what you wanted instead, cost (rough minutes or retries), files. The task simply being hard is not friction.

## Progress log — replaces AGENT_PROMPT's PROGRESS LOG section
Do NOT write .runs/*/ralph_progress.txt and do NOT invent timestamps — the orchestrator records iteration history with real clocks (you are reading that record above).

## Headless-execution rules (BINDING — a prior run died to each of these)
- Your session dies the moment your final turn ends: background Bash tasks are killed mid-run, and ScheduleWakeup / task notifications will NEVER re-invoke you. Never end your turn while anything you started is still running.
- Run ALL verification in the FOREGROUND. Chunk long gates into sequential foreground commands, each under the 10-minute Bash timeout — e.g. a "suite green 5×" gate is five separate foreground runs checked one at a time, never one 20-minute background loop.
- git commit completed work BEFORE starting any long verification run, so a crash cannot orphan it.
- status "all_done" is valid ONLY after ${worktreePath}/.runs/${taskDir}/SUMMARY.md exists, git status in the worktree shows no uncommitted source changes, and tasks.md has no "[ ]" item left — the orchestrator checks all three with check-done.sh. An item you deliberately leave undone is marked "[-]" with the reason on the same line.
- Before returning "blocked", attempt self-provisioning (restart the backend, start dev servers, use project skills). Only genuinely human-only steps (VPN connection, credentials) justify blocked — name the exact human action in blocked_reason.

${historyBlock}`
}

const DONE_CHECK = {
  type: 'object', required: ['done', 'problems'],
  properties: { done: { type: 'boolean' }, problems: { type: 'array', items: { type: 'string' } } },
}
// An iteration's all_done is a claim; check-done.sh checks it on disk (SUMMARY.md,
// clean tree, no unticked tasks.md item). The workflow sandbox has no shell, so a
// small agent runs the script and relays its JSON.
const shq = s => `'${String(s).replace(/'/g, `'\\''`)}'`
const checkDonePrompt = () => `Run this exact command in ONE Bash call, unchanged, and return the JSON it prints as your structured output, exactly as printed:

~/.claude/scripts/ralph/check-done.sh ${shq(worktreePath)} ${shq(docsRoot)} ${shq(taskDir)}

The command exits 1 when the task is not done; that is a normal result, not an error. If it prints no JSON, return done false with the error output as the only problem.`

// Two iterations in a row with neither a new commit nor a completed item = stalled:
// the loop is spending iterations without moving.
const STALL_LIMIT = 2

// ---------- Phase: Implement ----------
phase('Implement')
const history = []
let outcome = 'max_iterations'
let blockedReason = null
let doneProblems = null
let lastSha = null
let noProgress = 0

for (let i = 1; i <= maxIterations; i++) {
  let r = await agent(iterPrompt(i, history), { label: `iter ${i}`, phase: 'Implement', model, schema: ITER_REPORT })
  if (!r) {
    // One retry on transient agent death (open item from the tuning log —
    // ralph.sh never had this). The retry prompt warns about partial work.
    log(`iter ${i}: agent died before reporting — one retry`)
    r = await agent(
      iterPrompt(i, history) + `\n\n## Retry notice\nA previous attempt at THIS iteration died before reporting. Check git log and tasks.md for partial work it may have left (committed or uncommitted) before redoing anything.`,
      { label: `iter ${i} (retry)`, phase: 'Implement', model, schema: ITER_REPORT })
  }
  if (!r) { outcome = 'agent_error'; break }

  const entry = { iteration: i, status: r.status, summary: r.summary, commit_sha: r.commit_sha ?? null, items_completed: r.items_completed ?? [], friction: r.friction ?? [] }
  history.push(entry)
  log(`iter ${i}: ${r.status}${r.commit_sha ? ` @ ${r.commit_sha}` : ''} — ${(r.summary ?? '').slice(0, 140)}`)

  if (r.status === 'blocked') { outcome = 'blocked'; blockedReason = r.blocked_reason || r.summary; break }

  if (r.status === 'all_done') {
    const check = () => agent(checkDonePrompt(), { label: `iter ${i}: check done`, phase: 'Implement', model: 'haiku', schema: DONE_CHECK })
    const c = (await check()) ?? (await check()) // one retry: a dead checker must not cost a full iteration
    if (c?.done === true) { outcome = 'all_done'; doneProblems = null; break }
    doneProblems = c?.problems?.length ? c.problems : ['check-done.sh gave no result']
    // The next iteration sees this in its history and finishes the job.
    entry.status = 'all_done REJECTED'
    entry.summary = `claimed all_done, but check-done.sh found: ${doneProblems.join('; ')}. Original summary: ${r.summary}`
    log(`iter ${i}: all_done rejected — ${doneProblems.join('; ')}`)
  }

  const sha = r.commit_sha && r.commit_sha.trim()
  // Progress = a new commit OR a completed item (verification-only items may not commit).
  const moved = (sha && sha !== lastSha) || (r.items_completed ?? []).length > 0
  if (sha) lastSha = sha
  noProgress = moved ? 0 : noProgress + 1
  if (noProgress >= STALL_LIMIT) { outcome = 'stalled'; log(`stalled: ${noProgress} iterations with neither a new commit nor a completed item`); break }
}

// ---------- Result ----------
const next = {
  all_done: `check-done.sh confirmed the task is finished. Run the review stage: ~/.claude/commands/ralph/ship.md Steps 5–7 (review-flow-only with repoRoot = ${worktreePath}).`,
  blocked: `Surface blockedReason to the user verbatim. After the human resolves it, re-run /ralph:ship <spec> — on-disk state (tasks.md checkboxes, commits) carries; no resume machinery needed.`,
  max_iterations: `Re-run /ralph:ship <spec> to continue — tasks.md checkboxes and commits carry the state.`,
  stalled: `${STALL_LIMIT} iterations in a row produced neither a new commit nor a completed item${doneProblems ? ` (last done check: ${doneProblems.join('; ')})` : ''}. Read the iteration history, fix the cause (environment, spec, tasks.md), then re-run /ralph:ship <spec>.`,
  agent_error: `Iteration agent died twice in a row (likely API outage). Re-run /ralph:ship <spec> once the API is healthy.`,
}[outcome]

const friction = history.flatMap(h => h.friction.map(f => ({ ...f, source: `implement iter ${h.iteration}` })))
return { outcome, iterations: history.length, blockedReason, doneProblems, history, friction, projectRoot, docsRoot, taskDir, worktreePath, next }
