---
name: handoff
description: "Create a concise, self-contained session handoff summary so a fresh agent or human can resume work immediately without re-reading the conversation. Use when ending a session, approaching context limits, or delegating remaining work."
---

# Session Handoff

Produce a compact, factual briefing that lets the next session continue without guesswork.

## Required Sections

1. **Goal & Current State**: One-sentence objective, what is complete, and what remains.
2. **Changed Files**: Paths modified/created and a one-line summary of each change (note uncommitted vs committed state and branch name).
3. **Key Decisions & Constraints**: Non-obvious choices made, rejected alternatives, and user constraints that must be preserved.
4. **Verification Status**: Exact commands run and pass/fail results; explicitly list checks not yet run.
5. **Next Steps**: Ordered, concrete actions with exact file paths, line numbers, or commands to resume immediately.
6. **Open Questions / Blockers**: Any unresolved ambiguity or failing dependency.

## Rules

- Cite exact file paths, symbols, commands, and error messages—never vague summaries.
- Omit dead-end exploration unless needed to prevent repeating the same mistake.
- Keep it scannable (under ~40 lines when possible).
