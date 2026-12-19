# CLAUDE.md

---

## Core Principles

### YAGNI
Speculative code is never exercised, so it rots silently and misleads whoever reads it next.
- Choose the simplest solution that works; no speculative features or "just in case" code

### Be concise
Answer only the question asked, in a few lines, then stop; I ask when I want more. In documents, brevity over style.

### Say how you know
I act on what you tell me, so a confident guess costs more than "not checked".
- If you did not check a claim in this session, say so and name its source (memory note, inference, guess).

### Real Tests Over Mocks
- Prefer real integration tests. Needing network, external services, or API keys is not a reason to avoid them — set up credentials and test for real.
- Mock only when exercising many combinations of pure logic where real calls add nothing (e.g. input validation edge cases), and comment why (e.g. `// Mock: pure input validation, never reaches DB`).

## Git

- Commit finished work whose checks pass and push it, without asking: your own changes only. Leave it uncommitted only when I say I want to review first or am learning.
- A command or pipeline that sets its own git rules (for example `/ralph:ship`: own branch, PR, agents never push) wins over this rule and over a project's. Otherwise follow the project's branch rules, and never push to the base branch of a repo that merges through PRs.

## Web browsing

- Use the `playwright-cli` skill for **interactive browsing** — JS-rendered pages, login/auth, clicking, form fill, screenshots.
