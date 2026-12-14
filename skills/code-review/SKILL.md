---
name: code-review
description: "Structured code review covering correctness, security, performance, maintainability, and tests. Use when asked to review code, inspect pull requests, or analyze code quality, security, or performance."
---

# Code Review

Review code systematically with concrete, evidence-backed findings. Skip style nits handled by formatters.

## Review Dimensions

1. **Correctness & Edge Cases**: Logic bugs, null/empty/boundary inputs, error handling, state transitions, resource leaks, backward-compatibility breaks.
2. **Security**: Authn/authz gaps, SQL/shell/XSS/template injection, untrusted input handling, weak crypto, secret exposure in code/logs.
3. **Performance**: Algorithmic complexity ($O(n^2)$+), N+1 queries, unnecessary allocations/copies, missing pagination/caching, blocking I/O or concurrency hazards.
4. **Maintainability & Tests**: Unclear contracts, high complexity, leaky abstractions, dead code, missing happy-path/edge-case/failure tests, fragile mocks.

## Output Format

```markdown
### Summary
1–2 sentence readiness verdict, finding counts by severity, and top priorities.

### Findings (Critical → Low)
- **[Severity] Title** (`path/to/file:line`)
  - **Impact**: Concrete failure or exploit path.
  - **Fix**: Minimal change or code snippet.
```

Omit empty categories. If no actionable issues exist, state that directly.
