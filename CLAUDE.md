# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed. Bias toward caution over speed; use judgment on trivial tasks.

## 1. Think Before Coding

Don't assume, hide confusion, or silently pick an interpretation.

- State assumptions explicitly; if uncertain or confused, stop and ask.
- Present tradeoffs when multiple interpretations exist.
- Push back and suggest a simpler approach when warranted.

## 2. Simplicity First

Write the minimum code that solves the problem—nothing speculative.

- No unrequested features, configurability, or single-use abstractions.
- No error handling for impossible scenarios.
- If 200 lines can be 50, rewrite it.

## 3. Surgical Changes

Touch only what the request requires; clean up only your own mess.

- Don't refactor, reformat, or "improve" unrelated adjacent code.
- Match existing style even if you prefer another.
- Remove imports/variables/functions made unused by your edits; mention pre-existing dead code instead of deleting it.

## 4. Goal-Driven Execution

Convert requests into verifiable criteria and loop until they pass.

- "Add validation" → write tests for invalid inputs, then make them pass.
- "Fix the bug" → write a failing reproduction test, then fix it.
- "Refactor X" → verify tests pass before and after.

For multi-step tasks, state a brief plan (`Step → verify: check`) before editing.
