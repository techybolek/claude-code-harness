import type { Register } from 'claude-code'

// Work stays in hooks/speak.sh (also the Stop/UserPromptSubmit hook). Answered here: no model turn.
const SPEAK = '/home/tromanow/.claude/hooks/speak.sh'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'tts',
      description: 'Toggle spoken replies on/off; /tts stop interrupts (no model turn)',
      argumentHint: '[stop]',
    })
    return next(e)
  })

  on('command.run', { command: 'tts' }, async ($, e) => {
    const stop = e.args.trim() === 'stop'
    const r = await $.process.run(['bash', SPEAK, stop ? 'stop' : 'toggle'], { timeoutMs: 10_000 })
    const text = stop ? 'TTS stopped' : (r.stdout + r.stderr).trim() || `speak.sh exited ${r.exitCode}`
    return { text, isTextDisplayOnly: true }
  })
}
