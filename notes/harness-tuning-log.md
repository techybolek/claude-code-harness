# Harness Tuning Log — run-review-flow reviewer panel

Rolling log of reviewer/panel evaluations and the harness changes they produced. One entry per evaluation session, newest first.

> Entries 2026-07-22 → 2026-07-27 (the pre-rerun era: panel restructure, parse-plan, triage gate, meta-loop bans, the contaminated first A/B leg) are archived in `harness-tuning-log-archive-2026-07-22-to-27.md`. The archive's last entry lists the 7 fairness defects the rerun below was required to fix.

---

## 2026-12-12 — Offline eval of the review panel: answer key and runner built, full run postponed

**Trigger:** the MEGA.dev course (S02E05) on evals: a fixed set of cases, deterministic checks first, then an LLM judge.

**Built:**
- `evals/review-panel/cases.json`: 8 past diffs (6 with known bugs, 2 clean for false alarms), 16 known bugs. Ground truth comes from review-fix commits and later human fixes. Excluded as doubtful: the `__proto__` lookup (tpv2-afo), czubsub-0005 (its miss was prescribed by the plan) and czubsub-0006 (never reviewed).
- `evals/review-panel/run-eval.py`: shared clone at `head`, 3 lens panelists via `run-panelist.py --base-ref base`, Sonnet judge matches findings to known bugs. Scope: the panel only, not the adjudicator. Output in `evals/review-panel/runs/` (gitignored).

**Smoke test:** czub2-0004-password, codex: 3/3 panelists up (49–82 s), each flagged the focus bug, recall 1/1, 0 unmatched blocking.

**Status:** full run postponed: codex tokens are low (24 codex runs for 8 cases).

### Open items
- [ ] When codex tokens are back: `python3 evals/review-panel/run-eval.py` from `~/.claude`; record recall per case and unmatched blocking findings here.
- [ ] Check whether the panel raises the 4 human-fixed bugs in tpv2-0007-anchors and the loading.tsx 404 in czubsub-0007.
- [ ] Decide whether to add pass^k (run each case 2–3 times) once one baseline exists.

---

## 2026-11-28 — Self-improving harness: `/report-story` retro judged by a fresh agent, low-risk fixes auto-committed

**Trigger:** "what is the best way to make my harness self-improving without my intervention: the session that did the work, or an independent one?" Reviewed the design session (`report-story-flow`, `7fac650a`) and the first run of `/report-story` (story 315751; session `9381009f`, continued as `7243b04a` after "move to background and exit").

**What the first run showed:**
- The flow worked end to end, and the backgrounded session crossed the overnight PR wait on its own: the wait died with the laptop shutdown (exit -1), the session woke at 14:22Z, found both PRs merged and ran Phases 4–6. No manual re-run.
- The in-session retro logged 4 misses and made 3 proposals; 2 were applied. Visible in the transcript but never logged by the session: the merge wait started, killed and restarted; `state.md` corrupted and repaired; a user correction that arrived after the retro closed (it became a memory, not a fix). Self-evaluation caught outcome misses and missed its own process misses.
- The existing mechanisms collect but don't close the loop: `/harness:steward` appears never to have completed a run (no `state/steward.json`, empty ledger) [no longer true as of 2026-12-18: it ran 2026-12-12 and 2026-12-14, see `steward-ledger.md`]; `state/friction.jsonl` has 19 entries, most targeting `claude-harness`, which the steward may not edit; the open items below go back to 07-28.

**Changes** (`claude-harness` `8bd6bbe`; ADR-0008):
- Phase 6: the working session only captures (`## Misses`); a fresh agent, not a fork, reads the run's transcripts, builds its own miss list and proposes fixes. Fixes are `auto` (script check or evidence-backed skill line: committed, one per commit, `fix(retro): …`, never pushed) or `ask` (gates, permissions, phase order). A miss that recurs after its fix must get a script check.
- A git `post-commit` hook in `claude-harness` plays `sounds/harness_modified.wav` on `fix(retro)` commits.
- Phase 3: the session crosses the approval wait itself, waits on every PR, and restarts a wait that dies with a PR still open.
- Removed: the `retro` argument, "re-run to resume" as the advertised path, the long description.

**Corrections from the user during the design:**
- A reviewer's independence comes from the separate agent and context, not from a different Claude model (memory `feedback-reviewer-independence-is-context`).
- `state.md` is a record and a backup for a lost session, not the normal way across the wait.
- The code reviewer stays design-vs-code; no miss justifies widening it to the story.
- Changes added to the PRs mid-run on 315751 were a one-time exception; no rule for them.

**Status:** hypothesis, untested. The rewritten Phase 6 has not run.

### Open items
- Note 2026-12-18: the "2–3 stories" condition is met (22 `fix(retro)` commits in `claude-harness` over stories 316214, 317221, 317247); the four checks below are ready to be made.
- [ ] After 2–3 stories: does the judge find misses that are absent from `## Misses`? If it finds everything unaided, drop the in-run miss logging.
- [x] After 2–3 stories: would the user have approved each `fix(retro)` commit? If not, narrow the `auto` class. (closed by steward 2026-12-19: The decision this item drives is answered, although nobody reviewed the 22 commits one by one. On 2026-12-17 in session 9aa89f2d, shown the list of retro fixes and four unpushed retro commits, the user said "commit and push also ... I want you to commit and push automatically without asking". The facts show no objection to any fix(retro) commit, and TP claude-harness/commands/report-story.md now says to apply, commit and push auto fixes. So the auto class is not to be narrowed; the user widened it to include pushing.)
- [ ] Has any miss recurred after its fix?
- [ ] If the pattern holds: decide whether it replaces `/harness:steward`, the friction log and `/reflect` in `~/.claude` (needs a new ADR).

---

## 2026-10-24 — Software-factory gap analysis: assembly line, not yet a factory

**Trigger:** "do I have a software factory?" — harness vs 2026 practice (StrongDM/Delinea scenario validation, Pulumi's 7 rules, Firecrawl's intake→isolation→verify→merge→feedback line). Plan fact-checked by `/exec:review-plan` (3/3 codex NEEDS_WORK, all findings accepted).

**Verdict:** spec → implement → cross-model review works; the line neither runs without the user (manual kickoff, laptop, sequential) nor guarantees its own output. czub already has real-DB Playwright E2E, a local AltStars mock, and PR CI — the gap is not missing tests but that the ship never runs them (`validate: "off"`) and commits even when review is `UNRESOLVED` (0005/0006/0007 shipped "code NOT reviewed", pre-Fireworks-fallback).

**Roadmap** (none implemented):
1. Fail closed — `UNRESOLVED` review stops the ship, no commit.
2. Behaviour at the gate — ship's review runs existing unit+E2E (`validate: "targeted"`); held-out scenarios only if overfitting shows, stored outside the worktree (implementer has `Read(*)`).
3. Approved intake queue — user-approved specs, headless/scheduled ship with explicit spec path; move the `docs(spec)` stub commit off the base branch.
4. PR as output — push + PR with review report; CI is the automatic gate, user is the merge gate (GitHub Free: no branch protection).
5. Metrics — one line per ship: cost, time, findings, merged/reverted, human minutes; headline = human minutes per merged spec.
6. Parallel ships — per-ship E2E lane/schema in code, non-racing `@example.test` purge, local-only env.
7. Cloud — after credential/env boundaries are defined.

Steps 1–2 = output trustworthy without the user; 3–4 = runs without the user.

### Open items
- [ ] Steps 1–3 and 5–7 above. (2026-12-18: step 4 is done, ship ends in a PR through `scripts/ralph/pr-hooks/`; step 2 is not, `ship.py` still passes `validate: "off"`; the others were not re-checked)
- [x] Separate chore: re-review 0005/0006/0007 branches. (closed 2026-12-18: never done; the czub-subscription branches are merged, and czubsub-0005/0007 are now cases in `evals/review-panel/cases.json`, which tests what the panel would have found)

---

## 2026-09-18 — /ralph:ship: single kickoff, run-flow archived

**Trigger:** retro of the 2026-09-17 czub-subscription day (0004 decouple-admin-identity). The chain that actually ran was design chat → spec → `/ralph:strategic-plan` → `/ralph:continue-dev` in the interactive session (2 compactions, 75 min tree lock) → three concurrent chats in the same working tree → a wrong `exec:review-panel` launch corrected to `review-flow-only`, which then swallowed an unrelated purge commit as plan deviation #8 and ended UNRESOLVED on a transient codex outage.

**Findings:** `exec:run-flow` spec mode was dead — its planner delegated to `plan/feature.md`/`plan/chore.md` (archived 09-04) and `parse-plan.cjs` rejects strategic-plan output (phases + tasks.md, no `### T{N}` headings; verified on the 0004 plan). The user had converged on strategic-plan + ralph anyway.

**Changes:** `review-flow-only.js` gained `repoRoot` (pins cwd in every agent prompt; enables reviewing a worktree from the main-checkout session). New `/ralph:ship [spec]`: newest-spec default with re-ship guard → strategic-plan in a fresh Agent → `worktree-setup.sh` → `ralph-flow.js` → `review-flow-only` (`repoRoot`, `baseRef`=merge-base, `specPath`) → `fix(review)` commit → findings report. run-flow command + workflow + parser moved to `commands-archive/`. strategic-plan now mandates a `**Source spec:**` line.

### Open items
- [x] First real `/ralph:ship` run: score against the 0004 manual chain (cost, wall clock, review verdict). This is the "hybrid experiment" leg from 07-28, now with the seams closed. (closed 2026-12-18: never scored; ship has since run routinely (TPV2 0009, 0011; czub2 0006, 0007) and ADR-0002 made it the standing pipeline; the offline eval of 12-12 replaces one-off scoring)
- [x] Parallel ships need per-worktree dev-server port + DB isolation in czub-subscription's CLAUDE.md (E2E lanes already exist: `127.0.0.1:54331+lane`); until then, one ship at a time. (closed 2026-12-18: duplicate of step 6 in the 10-24 roadmap, which stays open; `scripts/ralph/worktree-hooks/*czub*` still set no lane or port)
- [x] Plan review is absent from the ship chain (run-flow had a codex plan-review loop). Decide after the first scored run whether a single codex plan pass before implement earns its cost. (closed 2026-12-18: moot: ship no longer has a plan stage, the implementer writes its own tasks.md; `/exec:review-plan` exists for on-demand plan review)

## 2026-08-02 — Retro-scoring the 07-29 `review-flow-only` run over the continue-dev leg: all-codex panel, 4/7 unique findings confirmed, fixer crashed on SSL — codex findings judged genuine; "continue-dev best" verdict stands but narrows

Retro evaluation (written 08-02) of the review that the 07-28 continue-dev eval's recommendation #1 asked for: session `d84521ee`, workflow `wf_1ee8af7c`, 07-29 16:54–17:24 CDT, `planPath: SPEC/ACTIVE/0001-admin-financial-override/plan.md`, against continue-dev's then-uncommitted main-repo tree. Companion doc: `2026-07-28-continue-dev-evaluation.md`.

**What ran — one round, not "2–3":** the perceived multiple review rounds were the **3 parallel codex panelists** (correctness / resilience / tests lenses; each "reviewer" agent an explicit thin wrapper — "You do NOT review any code yourself; codex is the reviewer", gpt-5.6-sol) plus a fixer crash+retry. Verify confirmed 4 / rejected 7; the round-1 fixer died on an SSL infra error with **zero edits applied**, the retry didn't complete, and the session was interrupted at the proceed-question. No round-2 re-review ever ran.

**Codex finding quality — 11 raw → 7 unique → 4 confirmed (57% precision), and the 4 are real:**
1. Mid-save row-switch race → **silently writes wrong source row** (dialog:112) — most severe; run-flow's committed leg had explicitly closed this exact race (`form.disable()`, captured `savingRowId`, version-selector guard).
2. Partial-success rebaseline → **duplicate audit row on retry** (dialog:121; 2/3 panelists independently) — run-flow's per-field rebaseline was cited as a *strength* in the A/B review.
3. **Sort dead on the audit log page** (column IDs ≠ row properties + `*ngIf`/`@ViewChild` timing; 2/3 panelists) — violates the F2 "sortable" AC outright; ralph's leg had the same defect class. Continue-dev's browser E2E rendered the page but never clicked a header — the eval's "residual gap" concern, confirmed.
4. Missing success toast (dialog:138) — minor but a real AC; the committed leg has the snackBar.

All 4 survived continue-dev's extensive self-verification (18 real-DB tests, live round-trips, browser E2E) — the review layer does work self-verification structurally cannot.

**The 3 rejects share one failure mode — spec-scope blindness:** codex demanded a filter UI, a forced-failure atomicity harness, and committed FE unit/E2E tests, all *explicitly disclaimed* by the tech spec — **despite a verbatim realism-floor clause in its prompt**. Verify killed all three with spec-line citations; zero noise reached the fixer. The prompt-side realism floor is demonstrably not the effective control — the verify stage is; keep it mandatory whenever codex panelists run.

**Verdict reconciliation:** no contradiction with "continue-dev best," but the quality edge narrows. Ralph (7) and run-flow (8) were scored *after* their pipelines' review/fix cycles; continue-dev's pre-fix defect surface (2 admin-only races, 1 broken AC, 1 missing toast, nothing portal-visible) sits between ralph's and run-flow's post-fix state — same rubric would plausibly land ~7.5–8, not clearly above run-flow. Efficiency + committed real-DB write tests still favor continue-dev. Net: the sharpest data point yet **for** the hybrid (capable-model single-context implement + independent cross-model review) — codex "kept finding fault" because the review layer was doing exactly the work the hybrid thesis assigns it.

**State:** the 4 confirmed findings were never fixed in continue-dev's tree (fixer crash), and that tree was never committed — moot only because the shipping candidate (`7464ed128` on `tro/304866-2`, run-flow lineage) already contains equivalents of all 4 fixes. The review's value ended up evaluative, not corrective.

### Open items
- [ ] Flow has no automatic resume for a crashed fix round (SSL death → retry also died → manual dead end). Consider one bounded auto-retry with backoff in the fixer stage.
- [x] Codex realism-floor prompt clause ineffective (3/7 unique findings were exactly the disclaimed-rigor pattern) — rely on verify; optionally feed spec disclaimers (KISS/testing-strategy lines) into the codex prompt verbatim. (closed 2026-12-18: settled by ADR-0003: one Opus adjudicator judges every finding before fixing; the clause stays in `run-panelist.py` as a cheap first filter)
- [x] This half-closes the "scored hybrid experiment" item from 07-28 (evening): calibration + this retro both support the hybrid; still missing a *fresh-feature* leg where fixes actually land and get re-scored. (closed 2026-12-18: decided by ADR-0002, same as the 07-28 item the steward closed)

---

## 2026-07-28 (evening) — Hybrid calibration: `review-flow-only` over ralph/0002 catches 3/4 known bugs incl. the portal column, plus 5 bugs both A/B reviewers missed (~$10-15, 35m, 11 agents)

Step-0 calibration for the hybrid experiment (session `50f727bb`, workflow `wf_5f47dee3-bea`, 22:37–23:12Z, run inside the ralph worktree with `planPath: SPEC/ACTIVE/0002-admin-financial-override/plan.md`). Ground truth = the 4 reviewer-confirmed bugs from the morning A/B.

**Caught & fixed:** portal empty ACTION column (the decisive cross-app bug — fixed via `determineColumns()` override filtering `editOnly` columns when no editProvider), dead log-page sort (@ViewChild setter), rollback-after-failed-begin. **Missed:** prototype-chain registry lookups (least severe of the 4; still open). **New finds beyond ground truth** (all missed by both fresh-context A/B reviewers): mid-save version-switch race (v1 edit posted against v2 row — fixed by capturing rowId/values pre-POST), duplicate audit rows on partial save + version switch (fixed), missing 1000-char reason cap (fixed + boundary tests, 21/21 live-DB), missing T-16 success toast (fixed), Close/Cancel enabled mid-save → stale table on committed override (**confirmed, unresolved — plateaued**; trivial `[disabled]="saving"` fix pending). Known write-path test gap re-flagged, triaged plan-deferred.

**Economics:** hybrid total ≈ $41–46 / ~101m vs run-flow $60 / 89m — ~25% cheaper, +12m wall clock, comparable-or-better outcome (this pass caught race classes run-flow's build was praised for closing). Validation correctly attributed the only failures (1 backend test, 5 tsc errors) to pre-existing baseline.

**State:** fixer changes UNCOMMITTED in the worktree (7 files, +80/−13). Pre-merge: commit fixes, apply the plateaued dialog fix, optionally add `hasOwnProperty` guard, do the 2-min visual portal check (now also verifies the column fix).

**Verdict:** hybrid thesis strongly supported at calibration. Remaining question for the scored experiment on a fresh feature: does post-hoc review match run-flow's hardening-by-construction when there's no known-bug safety net?

### Open items
- [x] Commit ralph/0002 fixer changes; apply `[disabled]="saving"` close-control fix; hasOwnProperty guard. (closed 2026-12-18: moot: the worktree is gone, `ralph/0002-admin-financial-override` is local-only with its last commit on 2026-07-27, and the feature shipped from the run-flow branch)
- [x] Scored hybrid experiment on next comparable feature (ralph → review-flow-only → same 2-reviewer rubric, per-stage cost/time). (closed 2026-12-18: decided by ADR-0002)

---

## 2026-07-28 — Clean A/B rerun on admin-financial-override: run-flow wins quality (8 vs 7, portal-visible bug in ralph's build), ralph wins cost/time (~$31/66m vs ~$60/89m)

The rerun demanded by the 07-27 entry. Both legs started from the same spec pair (`SPEC/FEATURE-REQUEST/admin-financial-override-2026-07-24.md` + tech spec), fresh: **ralph first** (evening of 07-27: `ralph:strategic-plan` session `24bcfec4` at 20:33–20:43, then `ralph.sh` loop session `20260727-205530`, 4 iterations, 20:55–21:52, branch `ralph/0002-admin-financial-override`), **run-flow second** (morning of 07-28: `exec:run-flow` session `4cee5899`, workflow `wf_da4ae36b-29b`, 07:41–09:10, uncommitted on `dev`). Near-identical file layouts came out of both — genuinely comparable artifacts this time.

### Numbers

Cost model: published rates, 1h-cache writes (2×); reproduces the CLI's own $24.25 for the ralph loop within 1%.

| | Ralph (planner + loop) | run-flow (whole pipeline) |
|---|---|---|
| Wall clock | ~66 min (9m opus plan + 57m sonnet loop) | ~89 min (75m workflow + orchestrator head/tail) |
| Agents / sessions | 2 sessions, 1 context each | 1 orchestrator + 27 subagents (3 opus, 12 sonnet, 12 haiku) |
| Output tokens | 281k (56k plan + 225k loop) | 413k (38k orchestrator + 375k agents) |
| Cache writes / reads | 1.15M / 57M | 4.5M / 98M |
| Est. cost | **~$31** ($6.60 opus plan + $24.25 loop) | **~$60** ($4.26 orchestrator + $55.72 agents; excludes Codex-side panel usage) |

Cost-delta attribution: sonnet agent fleet $39.70 of which **$24.90 is pure cache reads (83M tokens)** — the price of 27 fresh contexts re-reading the repo vs ralph's four long single-context iterations. Opus share (plan + 2 plan-review revise rounds + reviser) $11.54. Haiku (parse, codex ferry, small stages) $4.43.

### Quality (two independent fresh-context reviewers, same 5-dimension rubric, both ran the suites live; full reports in `reviews/2026-07-28-ab-admin-financial-override-reviews.md`)

| Dimension | Ralph | run-flow |
|---|---|---|
| Spec fidelity | 8 | 9 |
| Correctness risks | 7 | 8 |
| Code quality | 8 | 8 |
| Test quality | 6 (19/19 pass) | 7 (26/26 pass) |
| Frontend quality | 6 | 8 |
| **Overall** | **7** | **8** |

**Decisive finding — the panel-class bug the 07-27 verdict predicted, in ralph's build:** ralph added the ACTION column unconditionally to the shared table constants (`pa-obligated-…-table-constants.ts:16`, `hmgp-…-table-constants.ts:14`), and `tp-table-base.component.ts` never filters it when `editProvider` is null → **the public portal renders a new empty column** on both tables. This is the exact constraint the spec flagged as the primary technical risk. The irony: it was introduced by ralph's (correctly self-diagnosed) iter-4 fix for the dead Edit action — a fix with no fresh-eyes review behind it. Ralph's E2E verified tp-admin (15/15 rows show the icon) but never re-checked the portal view. Run-flow gated the column conditionally and committed an empirical bundle proof (+892 B < 2 KB gate); its codex panel even raised (and triage correctly rejected as unreachable) an adjacent colspan finding — the review machinery was engaging exactly where ralph's defect landed. *(Needs a 2-minute visual portal check before treating as fully confirmed.)*

Ralph's other reviewer-confirmed bugs: dead sorting on the audit log page (`@ViewChild(MatSort)` vs `*ngIf`), prototype-chain registry lookups (`viewId="constructor"` → 500 not 400; `field="__proto__"` reaches SQL as `SET undefined = …`, MODIFY-gated so not injectable), rollback-after-failed-begin. Run-flow independently closed all three classes (`hasOwnProperty` guard, try/caught rollback, strict numeric validation). Run-flow's own bugs are milder: NULL money values make a row unsavable in the dialog; unchecked `rowsAffected` can write an audit row for a vanished row (inside the spec's accepted last-writer-wins posture).

**Shared gap, both harnesses:** neither committed a repeatable test of the core write transaction (atomic UPDATE + audit INSERT). Both delegate the write-path proof to ephemeral agent-driven E2E that leaves no artifact — a regression there passes CI in either build. Harness-level fix candidates: run-flow's validator should persist an RV evidence artifact; ralph's prompt should require one committed real-DB write+rollback test.

### 07-27 fairness-defect scorecard

1. **Model pin** — still not pinned in `ralph.sh`; this run happened to stay sonnet-5 for the whole loop (planner opus via strategic-plan). No mid-run switch, but the defect stands.
2. **Second-mover contamination** — order reversed (ralph first this time); run-flow generated its own plan from the raw spec. Clean enough.
3. **Worktree local-state** — FIXED: `setup_worktree_local_state` (skip-worktree propagation + per-project hook in `scripts/ralph/worktree-hooks/`) worked; E2E incl. ADFS ran without hand-copying.
4. **Iter-log clobber** — not fixed (still `ralph_claude_iterN.log`), but single-session run so nothing lost.
5. **Transient-error retry** — not fixed; no stall occurred this run.
6. **QA parity** — still the live question, and this run answered the 07-27 verdict: *the QA premium paid for itself.* Ralph shipped a portal-visible bug of exactly the class the panel catches; run-flow's panel + fix round cost ~$15–20 extra and avoided it.
7. **Post-run state** — clean this time; ralph restored all touched DB values (verified via direct query per its SUMMARY).

### Verdict

For features with a hard cross-app constraint (portal isolation here), run-flow's review stages are worth the ~2× cost. For self-contained backend work, ralph at half the price with committed-review appended (`review-flow-only` over the ralph branch) may be the better shape — that hybrid is now the obvious next experiment, and it also settles defect #6 by construction.

### Open items

- [x] Visually confirm the empty ACTION column on the public portal build of ralph/0002 (2-min check). (closed 2026-12-18: moot: ralph/0002 never shipped)
- [x] Decide the hybrid experiment: ralph implement → `review-flow-only` verify, scored against run-flow end-to-end. (closed by steward 2026-12-12: decided by ADR-0002 — /ralph:ship is the hybrid, run-flow archived)
- [x] Both harnesses: require a committed real-DB write-transaction test (or persisted RV artifact) for audit-critical features. (closed by steward 2026-12-14: AGENT_PROMPT.md line 20 requires a committed, repeatable real-DB test for DB-write paths; the second harness, run-flow, was archived 2026-09-18)
- [x] `ralph.sh`: pin model explicitly (DONE 2026-07-28: `RALPH_MODEL`, default `claude-sonnet-5`, passed via `--model`); timestamp iter logs; one retry on transient API death (defects 4, 5 still open). Also added 2026-07-28: Hard Invariants section in `strategic-plan.md` + binding rule in `AGENT_PROMPT.md` (re-verify invariants after self-initiated fixes). (closed by steward 2026-12-14: ralph.sh is no longer called; /ralph:ship runs workflows/ralph-flow.js, which records iteration history and retries a dead iteration once)
- [x] Run-flow cost lever: 83M sonnet cache-read tokens ($24.90) — consider narrower per-task file briefs or fewer/larger implementer tasks to cut re-reading. (closed by steward 2026-12-12: moot — run-flow archived 2026-09-18, not run this window)
