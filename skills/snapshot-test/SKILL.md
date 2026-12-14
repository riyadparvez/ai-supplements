---
name: snapshot-test
description: "Generate deterministic snapshot tests for UI components or serializable outputs. Use for /snapshot-test."
---

# Snapshot Test

Generate focused, deterministic snapshot tests for UI components or serializable outputs.

## Steps

1. Identify the target component or function and detect the project's test framework (Vitest, Jest, `syrupy`, `pytest-snapshot`).
2. Enumerate meaningful states from props/inputs: default, empty, loading, error, populated, and key responsive/variant states.
3. Render UI components with the project's testing library (`@testing-library/react`, `@testing-library/vue`, etc.—avoid deprecated `react-test-renderer`).
4. Write one snapshot test per meaningful state with a short comment stating what it verifies.
5. Run the test suite to generate snapshots, then inspect the generated `.snap`/snapshot files for stability.
6. Report generated test file(s), covered states, and snapshot file path(s).

## Rules

- Snapshot observable output, not internal implementation details.
- Snapshot individual components or compact outputs, not entire page trees.
- Prefer inline snapshots (`toMatchInlineSnapshot`) for outputs under ~20 lines.
- Strip or normalize non-deterministic values (timestamps, UUIDs, random IDs) with serializers/matchers.
