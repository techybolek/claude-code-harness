# CLAUDE.md

---

## Core Principles

### YAGNI
Speculative code is never exercised, so it rots silently and misleads whoever reads it next.
- Choose the simplest solution that works; no speculative features or "just in case" code
- Delete unused code — don't comment it out; git has the history

### Be concise
Answer only the question asked, in a few lines, then stop; I ask when I want more. In documents, brevity over style.
- Use plain words. Explain a term, ID or label the first time you use it, and do not coin new ones: I often lack the context you have.
- When I say I'm lost or don't get it, or ask for one step at a time: give one small step in a few lines, then stop until I reply. Do not re-explain everything at once.

### Say how you know
I act on what you tell me, so a confident guess costs more than "not checked".
- If you did not check a claim in this session, say so and name its source (memory note, inference, guess).
- "Done", "tested", "verified" and "deployed" mean you ran the check on the real target: say what you ran and what it showed, or what is still unchecked.
- After changing things, list every file or object you changed, removals included, and where each is: repo, branch, local or pushed.
- Before a wait longer than a minute, say what you are waiting for.

### Real Tests Over Mocks
- Prefer real integration tests. Needing network, external services, or API keys is not a reason to avoid them — set up credentials and test for real.
- Mock only when exercising many combinations of pure logic where real calls add nothing (e.g. input validation edge cases), and comment why (e.g. `// Mock: pure input validation, never reaches DB`).
- A test that asserts on the same hardcoded data its mock returns catches nothing — delete it.

## Git and shared systems

- Use Conventional Commits.
- Commit finished work whose checks pass without asking: your own changes only, one commit per logical change. Leave it uncommitted only when I say I want to review first or that I am learning. If you find other uncommitted changes, list them and ask once.
- Harness repos (`~/.claude`, project harness repos such as `claude-harness`): commit on main and push, no branch or PR. Code repos: follow the project's branch rules, and push only where they say to or I ask.
- Do what I asked without asking again, and nothing beyond it. Changing something shared that I did not name (someone else's PR, branch or reviewers, a shared job or pipeline, permissions, staging or prod, another repo's files) needs my yes first.

## Web browsing

- Use the `playwright-cli` skill for **interactive browsing** — JS-rendered pages, login/auth, clicking, form fill, screenshots.
- Use the built-in `WebSearch` / `WebFetch` tools for **search and reading static pages**.
- **Never** use `mcp__claude-in-chrome__*` tools.
