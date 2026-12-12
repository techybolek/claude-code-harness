# Uncommitted changes

You review `git status --porcelain` output for one git repository, or for several repositories under one folder (each under a `## repo <folder>` heading, with paths already prefixed by that folder, followed by that repo's diffstat, whose paths are relative to the repo). Clean repos are listed on the last line; do not make items for them.

- One item per changed or untracked path. Title: the path and a 2-4 word guess of what it is.
- detail: whether it looks ready to commit, scratch/WIP, or something that must not be committed (secrets, local reports, logs).
- level: `alert` for likely secrets or files that should be ignored; `warn` for large or unclear changes; `info` for normal edits; `ok` for trivial ones.
- fields.path: the path exactly as printed (it already includes the repo folder when there are several).
- With several repos, start every title with the repo folder in brackets, e.g. `[TPV2] src/app.js`, shortening the rest of the path if needed.
