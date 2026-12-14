---
name: show-me-your-work
description: "Keep a reviewable TSV decision log (one row per decision: what, why, evidence, result) for long-running or unattended work. Local by default; commit when reviewers need the trail. Use for /show-me-your-work or multi-phase autonomous runs."
disable-model-invocation: true
---

# Show me your work

Keep one canonical, append-only TSV log (`decisions.tsv` in the work dir, or `.audit/<task-slug>.tsv` for parallel efforts). Leave it untracked by default; commit only when a reviewer needs the trail to trust the result.

## Format

Header row (tab-separated, single-line cells, evidence is a pointer—never prose):

```tsv
ts	phase	decision	why	evidence	result
```

- **ts**: ISO 8601 UTC timestamp.
- **phase**: Phase or workstream (`start` reserved for run boundaries—see below).
- **decision**: What was chosen or done (one line, plain words).
- **why**: Plain-language reason (no jargon tags).
- **evidence**: Resolvable pointer (`commit <sha>`, PR `#N`, `file:line`, script/artifact/screenshot path).
- **result**: Outcome or state (`tests green`, `reverted`, `pixel-diff 0`, `INCONCLUSIVE`, `open`).

Example:
```tsv
ts	phase	decision	why	evidence	result
2026-05-24T09:40:00Z	baseline	captured baseline screenshots before edits	detect visual regressions objectively	scripts/snapshot.sh, baseline/	120 screenshots saved
2026-05-24T11:15:00Z	widget	migrated widget styles without visual change	keep change small and identical	commit 7c21e0a, pixel-diff 0	tests pass
```

## Logging Rules

- **What to log**: Decision points, checkpoints, forks, completed units with verification, pivots/reverts with triggers, blockers, and one row per loop iteration. Skip trivial steps.
- **Writing rows**: Strip stray tabs/newlines from cells and prefix cells starting with `=`, `+`, `-`, or `@` with `'` (CSV/TSV formula safety). Apply **unslop** (plain concrete words).
- **Append-only**: Never edit or delete prior rows. Supersede a wrong call with a new row. Prefer evidence from committed scripts over one-offs.
- **Run boundaries (`start` phase)**: A run is one conversation. Before appending to an existing log, check its tail; if another run wrote since, emit a `start` row naming the prior foreign `ts` range and this run's ID in `evidence`. Use phase `start` for nothing else.

## End-of-Run Audit & Cross-Model Review

1. **Transcript audit**: Before handing back, verify each of this run's rows against the session transcript:
   - Every row reflects a real decision/action, and its `evidence` resolves to what it claims.
   - Any unlogged fork, pivot, or abandoned approach is appended as a new row.
   - Any inaccurate/unverified row is superseded by a new corrective row (never edited in place).
2. **Cross-model review**: Spawn a subagent on a different vendor's model to review the log + transcript for weak evidence, skipped/unproven verification, risky choices, or missed gaps.
3. **Final reply**: End with an **Attention** section starting with `reviewed by <model>` on its own line, followed by flagged rows/moments (or `No flags`).

View in terminal with `column -s$'\t' -t decisions.tsv` (GitHub renders committed TSVs as tables). Other skills should reference this skill by name rather than restating columns.
