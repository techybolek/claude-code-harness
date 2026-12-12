import type { Register } from 'claude-code'

const CLI = '/home/tromanow/.claude/skills/widget/widget.py'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'widget',
      description: 'Judged panels beside Main in herdr (no model turn) — /widget help',
      argumentHint: '[help | new <name> <description> | open <name> [--sample] | close <name> | sample <name>]',
      immediate: true,
    })
    return next(e)
  })

  // Answered here without next(): no command runs beneath and nothing reaches the model.
  on('command.run', { command: 'widget' }, async ($, e) => {
    const r = await $.process.run(['python3', CLI, e.args.trim() || 'list'], { timeoutMs: 60_000 })
    const text = (r.stdout + r.stderr).trim() || `exit ${r.exitCode}`
    return { text, isTextDisplayOnly: true }
  })
}
