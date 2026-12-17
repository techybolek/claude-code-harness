import type { Register } from 'claude-code'

// The work stays in hooks/split.sh (also used by the herdr key, hooks/split-key.sh); this feeds it the
// hook-style payload it reads and prints its answer. Answered here, so nothing reaches the model.
const SPLIT = `${'/home/tromanow'}/.claude/hooks/split.sh`

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'split',
      description: 'Fork this conversation into a new pane beside this one, in herdr or Agent Manager (no model turn)',
      argumentHint: '[--help]',
    })
    return next(e)
  })

  on('command.run', { command: 'split' }, async ($, e) => {
    const env = await $.process.hookEnv()
    const { transcriptPath } = await $.session.info()
    const payload = {
      prompt: `/split ${e.args}`.trim(),
      session_id: env.CLAUDE_CODE_SESSION_ID,
      cwd: env.CLAUDE_PROJECT_DIR,
      transcript_path: transcriptPath,
    }
    const r = await $.process.run([SPLIT], { stdin: JSON.stringify(payload), timeoutMs: 60_000 })
    let text = (r.stdout + r.stderr).trim()
    try { text = JSON.parse(r.stdout).reason ?? text } catch {}
    return { text: text || `/split: split.sh exited ${r.exitCode} with no output`, isTextDisplayOnly: true }
  })
}
