---
name: code-review-excellence
description: "Conduct constructive, high-signal code reviews that catch bugs early, uphold security and maintainability, and build team velocity. Use when reviewing PRs, setting team review standards, or mentoring through reviews."
---

# Code Review Excellence

Turn code reviews into fast, constructive quality gates—catch real defects and share knowledge without bikeshedding.

## Mindset & Scope

- **Focus on**: correctness/edge cases, security, performance, test quality, error handling, API/architectural fit, and readability.
- **Automate away**: formatting, import sorting, lint rules, and trivial typos—never block PRs on formatter territory.
- **Keep velocity high**: Review within 24 hours, cap PRs at ~200–400 lines (ask to split larger ones), and split big features into staged PRs (design doc → interfaces → implementation).

## 4-Phase Process

1. **Context (2–3 min)**: Read PR description, linked issue, and CI status. Confirm PR size and intent.
2. **Architecture (5–10 min)**: Verify approach fits the problem, aligns with repo patterns, avoids unnecessary complexity, and has a sound test strategy.
3. **Line-by-Line (10–20 min)**: Inspect logic, security, performance, error paths, and maintainability.
4. **Verdict (2–3 min)**: Summarize top concerns + strengths and issue a clear decision (**Approve**, **Comment**, or **Request Changes**).

## Review Checklists

- **Correctness**: Edge/null/empty cases, off-by-one errors, race conditions, error propagation, backward compatibility.
- **Security**: Authn/authz enforced before actions, inputs validated, SQL parameterized, output escaped (XSS), secrets never hardcoded, passwords hashed (bcrypt/argon2), no `eval`/unsafe deserialization, rate limits & CSRF where relevant.
- **Performance**: No N+1 queries, appropriate indexes, pagination on large lists, no blocking I/O in hot/async paths, no leaked resources.
- **Tests**: Tests verify **observable behavior** (not internal state/private helpers), cover happy + edge + error paths, are independent and deterministic.

## Common Language Traps

- **Python**: Mutable default args (`def f(x=[])`), mutable class attributes, bare `except:` / swallowed exceptions, blocking calls in `async`.
- **TypeScript/React**: `any` bypassing types, missing `response.ok` / async error handling, mutating props/state directly, missing `useEffect` dependencies.

## Effective Feedback

- **Severity tags**: `[blocking]` must fix · `[important]` should fix/discuss · `[nit]` optional, non-blocking · `[suggestion]` alternative · `[praise]` highlight good work.
- **Be specific and collaborative**: State **context → concrete impact → suggested fix** (or ask a targeted question like "What happens if `items` is empty?"). Never write vague dismissals ("This is wrong").
- **Disagreements**: Seek to understand their reasoning, acknowledge valid points, use data/benchmarks for performance debates, escalate only when stuck, and let go of non-critical style preferences.
- **Avoid**: Scope creep ("while you're here..."), perfectionism, rubber-stamping, and ghosting after requesting changes.

## PR Review Template

```markdown
## Summary
Brief verdict and context.

## Required Changes
- [blocking] `path:line` — Concrete issue, impact, and minimal fix.

## Suggestions / Questions
- [suggestion] ...
- [nit] ...

## Verdict
Approve | Comment | Request Changes
```
