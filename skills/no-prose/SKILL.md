---
name: no-prose
description: "Audit unstructured agent-facing prose, replace enforceable rules with code, types, lints, and tests, and prune remaining text by blinded ablation. Use for /no-prose."
disable-model-invocation: true
---

# No Prose

Replace enforceable agent-facing prose with executable code, types, lints, or tests, and keep only prose that proves value under blinded ablation. Scope defaults to the repo root or caller-specified paths.

## 1. Inventory and Classify

List agent-facing docs in scope (`AGENTS.md`, `CLAUDE.md`, rules, skills, architecture/spec docs). For multi-file audits, record per-file and total byte counts before and after. Classify each **claim** (not just whole files) as:
- **Redundant**: restates code, types, scripts, or an active lint/compiler rule.
- **Enforceable**: can be turned into a type, typed API, lint rule, or test.
- **Judgment call**: irreducible operational, design, or policy guidance.

## 2. Enforce First, Delete Dead Prose

1. Delete redundant claims already enforced by code, types, or tooling.
2. Convert enforceable claims into types, lints (whose messages name the fix), or tests. Verify each new check fails on a real violation, then delete the replaced prose completely—never keep both.
3. Keep operational, runtime, or security guardrails until verified enforcing code exists; never delete them for a speculative sketch.
4. Keep always-on root files (`CLAUDE.md`, `AGENTS.md`) minimal; move task-specific judgment into on-demand skills or path-scoped rules.

If no prose survives, or only concise unencodable guardrails remain in a single short file, stop here and reply concisely. For multi-doc audit-only requests, close with a one-line pointer to Step 3 for surviving prose.

## 3. Blinded Ablation on Surviving Prose

1. Pick 1–2 real repo tasks with an objective rubric and automated probe/stress tests.
2. Pre-register the keep rule before running (e.g., drop the larger text set unless its median beats the smaller set by ≥2 points with zero probe regressions).
3. Run 3 isolated replicates per arm on clean commits differing only in the tested text:
   - **A**: full current instructions and skills
   - **B**: domain-only instructions
   - **C**: minimal root instructions only (no skills or extra docs)
4. Audit raw transcripts for actual file opens and leaks (distinguish opened files from system-prompt listings; flag cross-arm reads of git history, sibling branches, or prior runs).
5. Grade blinded diffs/artifacts only (strip branch names, SHAs, and agent notes) using automated probes plus a cross-vendor judge model with counterbalanced pairwise order.

## 4. Report, Prune, and Encode Failures

1. Report the A/B/C scorecard (medians, spread, probe pass rates, bytes before/after).
2. List unopened docs/skills, transcript leaks or blinding defects, and where text helped or hurt.
3. Delete every doc, rule, or skill that misses the pre-registered bar.
4. Encode recurring failure modes as tests, types, or lints instead of adding prose.
