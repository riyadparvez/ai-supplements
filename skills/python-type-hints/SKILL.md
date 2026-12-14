---
name: python-type-hints
description: "Add, improve, or review Python type hints for functions, classes, callbacks, decorators, async code, and public APIs. Use when typing Python code, removing Any, fixing Pyright errors, adding generics/protocols, or passing strict Pyright checks. Plan mode proposes edits without modifying files; auto-edit mode edits, validates with Pyright/tests, and reports results."
---

# Python Type Hints

Add precise, maintainable Python type hints while preserving runtime behavior and avoiding unnecessary redesign.

## Operating Mode

- **Plan mode**: Inspect code/config and output a file-by-file plan (baseline, root causes, edit order, key signatures, validation commands, risks). Do not modify files.
- **Auto-edit mode**: Inspect, save Pyright baseline, edit, run project formatter/linter/Pyright/tests, and report actual changes. Never claim edits or checks that did not run.

## Bundled Scripts

Run from the skill directory (do not copy into target repos; store baselines in a temp dir unless asked to commit):

- `python scripts/inspect_typing_env.py <repo> --format markdown` — Detect Python version, Pyright config, candidate commands, and changed files (prefer explicit repo docs/CI commands if they disagree).
- `python scripts/pyright_delta.py --root <repo> --command "<pyright cmd>" --baseline <file> --save-baseline [targets...]` — Capture pre-edit diagnostics.
- `python scripts/pyright_delta.py --root <repo> --command "<pyright cmd>" --baseline <file> --fail-on-new [targets...]` — Verify zero newly introduced errors after edits. (Note: moved diagnostics appear as 1 resolved + 1 new because line positions are compared; inspect before assuming regression.)

## Workflow (Auto-Edit)

1. Determine minimum Python version (`pyproject.toml`, `.python-version`, CI) and Pyright config (`pyproject.toml`, `pyrightconfig.json`, `basedpyrightconfig.json`). Do not silently change either.
2. Run `inspect_typing_env.py` and capture a Pyright baseline with `pyright_delta.py --save-baseline`.
3. Infer types from actual behavior (call sites, mutations, sentinels, exceptions, tests, base classes, framework/DB boundaries)—never guess from variable names alone.
4. Annotate in order: public signatures/attributes → return types (including generators/coroutines/context managers/`Never`) → shared aliases/mappings → generic input-output relationships → callbacks/decorators/protocols/overloads → locals only where inference fails.
5. Run project formatter/linter, re-check with `pyright_delta.py --fail-on-new`, run focused tests, and inspect `git diff` for accidental runtime changes. Keep scope bounded.

## Typing Principles

- **Syntax**: Match the project's minimum Python version; do not churn unrelated code.
- **Abstractions**: Accept narrow behavioral interfaces (`Iterable`, `Sequence`, `Mapping`, `Callable`, small `Protocol`); return concrete types when callers depend on them. Use `TypeVar`, `ParamSpec`, `Concatenate`, `Self`, or `@overload` to preserve relationships; `TypedDict` for stable dicts; `Literal`/enums for closed sets; `ClassVar`/`Final` where appropriate; `TypeGuard`/`TypeIs` for real narrowing helpers. Model `None` only when absence is part of the contract. See [references/pyright-patterns.md](references/pyright-patterns.md).
- **Avoid `Any` & suppressions**: Before using `Any`, try in order: (1) generic parameter, (2) `object` + narrowing, (3) `Protocol`, (4) `TypedDict`/model, (5) `@overload`, (6) narrow boundary `cast`, (7) local stub or `types-*` package. Keep unavoidable `Any` local with a short reason; never silence real mismatches with broad `Any`, `# type: ignore`, or config loosening.
- **Untyped boundaries**: Validate/narrow JSON, DB rows, env vars, and external SDKs once at the boundary and expose typed models internally (`cast` documents an invariant, it does not validate one).
- **Preserve runtime semantics**: Don't alter defaults, exceptions, ordering, or I/O. Use `TYPE_CHECKING` or postponed annotations to avoid import cycles—after verifying frameworks (Pydantic, FastAPI, DI, ORMs) don't evaluate those annotations at runtime. Flag any small runtime guard added.

## Reporting

Summarize: files changed, key typing decisions, Pyright baseline vs post-edit results, tests/checks run (or unavailable), and any remaining errors or unavoidable `Any`.
