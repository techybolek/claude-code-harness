# ADRs in force

Check the relevant ADR before proposing a structural change to the harness. A change that contradicts one must propose a superseding ADR.

| ADR | Decision |
|---|---|
| [0001](0001-record-decisions-as-adrs.md) | Record harness decisions as immutable ADRs |
| [0002](0002-ship-pipeline-hybrid.md) | Ship = single-context implementer + independent cross-model review |
| [0003](0003-review-codex-panel-opus-adjudicator.md) | Review = 3 codex lenses + one Opus adjudicator that fixes |
| [0004](0004-spec-is-decision-boundary.md) | Spec is the decision boundary; runs are autonomous |
| [0005](0005-pipeline-failures-fixed-in-pipeline.md) | Pipeline failures fixed in the pipeline, never by hand |
| [0007](0007-pin-full-model-ids.md) | Pin full model IDs in workflows |
| [0010](0010-commit-and-push-without-asking.md) | Commit and push finished work without asking, in every repo; pipelines keep their own git rules; confirm-first harness edits; `fix(retro)` auto-commits in TP/claude-harness |
