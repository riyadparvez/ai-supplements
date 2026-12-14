---
name: typescript-best-practices
description: "TypeScript best practices. Use when reading or editing any .ts or .tsx file."
paths: ["**/*.ts", "**/*.tsx"]
disable-model-invocation: true
---

# TypeScript Best Practices

Apply **principle-type-system-discipline** and **principle-boundary-discipline** first.

| Rule | Practice |
|---|---|
| Discriminated unions | Model variants with a `kind` literal discriminant so impossible states cannot be represented; avoid optional-field bags. |
| Branded types | Brand primitives with `& { readonly __brand: "X" }`; produce brands only from verifying guards (`input is X`), never `as`. |
| Constructive modeling | Encode invariants in types (`[T, ...T[]]` for non-empty, `[T, T][]` for pairs, `start` + `duration` for ranges) rather than runtime guards. |
| Simplest total type | Keep `T[]` while operations stay total; strengthen to `NonEmpty<T>` only when needed to remove `!`, casts, or "impossible" throws. |
| `unknown` over `any` | Treat external data as `unknown` until parsed. |
| Schemas before guards | Prefer the repo's runtime schema library (e.g., Zod + `z.infer`) over hand-rolled property-by-property guards. |
| No unchecked `as` | Cast only after validation; prefer narrowing. |
| Narrowing hierarchy | Discriminant `switch` > `in` > `typeof`/`instanceof` > verifying type guard (`isX`/`hasX`) > `as`. |
| Exhaustiveness | Add `const _exhaustive: never = x;` in default arms so new variants trigger compile errors. |
| `satisfies` over `as` | Check conformance without widening literal types. |
| Boundary validation | Parse raw payloads (`Record<string, unknown>`) into domain types at system boundaries; trust types internally. |
| Derived types | Use `Pick`, `Omit`, `Parameters`, `ReturnType`, `Awaited`, and `typeof` instead of duplicating interfaces. |
| Object arguments | Pass named option objects instead of long positional lists (skip on hot paths like parsers/render loops). |
| Real tests | Prefer real framework test primitives with leak/disposable checks; mock only what cannot run locally. |
| Structured telemetry | Use structured logging with traceable IDs; no `console.log` in shipped code. |
