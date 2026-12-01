import type { Register } from 'claude-code'

// The work stays in hooks/lab-hook.mjs; this feeds it the hook-style payload it reads and prints its answer.
// Answered here, so nothing reaches the model. `run` starts in the background there and returns its id.
const LAB_HOOK = '/home/tromanow/.claude/hooks/lab-hook.mjs'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'lab',
      description: 'Black-box lab: doctor | run | start | drive | judge | report | list | stop | prune | --help (no model turn)',
      argumentHint: 'doctor | run "<scenario>" --tool NAME | stop <id>|--all | --help',
    })
    return next(e)
  })

  on('command.run', { command: 'lab' }, async ($, e) => {
    const env = await $.process.hookEnv()
    const payload = { prompt: `/lab ${e.args}`.trim(), cwd: env.CLAUDE_PROJECT_DIR }
    const r = await $.process.run(['node', LAB_HOOK], { stdin: JSON.stringify(payload), timeoutMs: 90_000 })
    let text = (r.stdout + r.stderr).trim()
    try { text = JSON.parse(r.stdout).reason ?? text } catch {}
    return { text: text || `/lab: lab-hook.mjs exited ${r.exitCode} with no output`, isTextDisplayOnly: true }
  })
}
