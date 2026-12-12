export const meta = {
  name: 'codex-panel-report',
  description: 'Report-only codex lens panel: 3 parallel codex reviewers over a diff (code mode) or a findings+plan file (plan mode) — findings returned verbatim, no triage, no fixer',
  whenToUse: 'Launched by /exec:review and /exec:review-plan. Args: { planPath, repoRoot, baseRef?, mode? } — baseRef = committed-range mode (git diff <baseRef>, working tree vs base). mode "plan" = review the findings+plan file at planPath (no diff; repoRoot is the root the plan covers, need not be a git repo) with the evidence/plan/gaps lenses. Read-only: codex runs under --sandbox read-only; the launcher writes the markdown report (the workflow sandbox has no file I/O).',
  phases: [
    { title: 'Review', detail: '3 parallel codex lens panelists; findings transcribed verbatim, nothing modified' },
  ],
}

// Report-only version of review-flow-only.js's round-1 panel. Both run each
// panelist through scripts/review/run-panelist.py, which composes the reviewer
// prompt from the policy file, always passes -C <repoRoot> to codex (a wrong repo
// path yields a false PASS) and parses the "### Review" report into JSON.
const _args = typeof args === 'string' ? JSON.parse(args) : (args ?? {})
const planPath = _args.planPath
const repoRoot = _args.repoRoot
const baseRef = typeof _args.baseRef === 'string' && _args.baseRef.trim() ? _args.baseRef.trim() : null
const planMode = _args.mode === 'plan'
if (!planPath || !repoRoot) {
  return { status: 'FAILED', stage: 'input', reason: 'Invalid args: need planPath and repoRoot.' }
}

const CODEX_CODE_OUT = {
  type: 'object', required: ['verdict', 'command'],
  properties: {
    verdict: { enum: ['PASS', 'NEEDS_WORK', 'UNAVAILABLE'] },
    blocking: { type: 'array', items: { type: 'string' } },
    nits: { type: 'array', items: { type: 'string' } },
    claims: { type: 'array', items: { type: 'string' } },
    command: { type: 'string' },
    reason: { type: 'string' },
  },
}

// Lens keys must match the Lenses table in the policy file — definitions live there only.
const LENSES = planMode ? ['evidence', 'plan', 'gaps'] : ['correctness', 'resilience', 'tests']
const shq = s => `'${String(s).replace(/'/g, `'\\''`)}'`

function panelistPrompt(lens) {
  const cmd = ['python3', '~/.claude/scripts/review/run-panelist.py', '--policy', planMode ? 'plan' : 'code',
    '--repo', shq(repoRoot), '--plan', shq(planPath),
    ...(!planMode && baseRef ? ['--base-ref', shq(baseRef)] : []),
    '--lens', lens, '< /dev/null'].join(' ')
  return `Run this exact command in ONE Bash call with timeout 600000, unchanged:

\`\`\`bash
${cmd}
\`\`\`

It runs one reviewer and prints one JSON object. Return that object as your structured output, every field and every string exactly as printed: drop nothing, add nothing, do not judge the findings. If it prints no JSON, return verdict UNAVAILABLE with empty lists, command "", and the command's error output as reason. Do not run it more than once.`
}

phase('Review')
const raw = await parallel(LENSES.map(l => () =>
  agent(panelistPrompt(l), { label: `codex:${l}`, model: 'haiku', phase: 'Review', schema: CODEX_CODE_OUT })))

const up = raw.filter(p => p && p.verdict !== 'UNAVAILABLE').length
log(`codex lens panelists up: ${up}/${LENSES.length}`)

return {
  planPath,
  repoRoot,
  baseRef,
  mode: planMode ? 'plan' : 'code',
  panel: LENSES.map((l, i) => ({ lens: l, result: raw[i] ?? { verdict: 'UNAVAILABLE', blocking: [], nits: [], command: '', reason: 'wrapper agent died' } })),
}
