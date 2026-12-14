---
name: confidence-check
description: "Pre-implementation confidence gate (≥90% required). Use before implementing non-trivial changes to verify no duplicates exist, architecture alignment, official docs, working references, and root cause."
allowed-tools: Read, Grep, Glob, WebFetch, WebSearch
---

# Confidence Check

Assess readiness **before** writing code to avoid wrong-direction work. Require **≥90%** to proceed.

## Scoring Criteria (0.00–1.00)

| Check | Weight | Pass Criteria |
|---|---:|---|
| 1. No duplicate implementation | 25% | Searched codebase (`Grep`/`Glob`); no existing equivalent to reuse |
| 2. Architecture compliance | 25% | Matches `CLAUDE.md`, project patterns, and existing dependencies |
| 3. Official docs verified | 20% | Checked current API/behavior via Context7 or official docs (not assumptions) |
| 4. Working reference found | 15% | Verified pattern in codebase or proven OSS example (skip/award full credit for trivial internal logic) |
| 5. Root cause identified | 15% | Traced actual cause from code, logs, or reproduction—not just symptoms |

## Decision Thresholds

- **≥ 0.90**: Proceed with implementation.
- **0.70–0.89**: Surface gaps, present options, and clarify before editing.
- **< 0.70**: Stop and gather missing context first.

## Output Format

```text
Confidence Checks:
- [PASS|FAIL] No duplicate implementation (25%)
- [PASS|FAIL] Architecture compliance (25%)
- [PASS|FAIL] Official docs verified (20%)
- [PASS|FAIL] Working reference / pattern verified (15%)
- [PASS|FAIL] Root cause identified (15%)

Score: 0.95 — Proceeding.
```
