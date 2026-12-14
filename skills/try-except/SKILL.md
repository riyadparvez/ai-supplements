---
name: try-except
description: "Audit Python try/except blocks for overly broad scope, by-catch risk, and catches of built-in exceptions that should be conditional checks. Tighten each try block to cover only the operation that can legitimately fail."
argument-hint: "[file, directory, or focus area]"
disable-model-invocation: true
---

# Audit Try/Except Usage

Evaluate every `try/except` block in scope (`$ARGUMENTS`, or project Python files if omitted; for large repos, ask the user which modules to audit first).

## Core Principle

Use `try/except` only for:
1. **External state with race/TOCTOU risk**: filesystem, network, database, subprocesses.
2. **Parse-as-validation APIs on external input**: functions whose documented validation interface is raising a specific exception (`json.loads` → `JSONDecodeError`, `datetime.strptime`/`int`/`float` on external text → `ValueError`, Pydantic `model_validate` → `ValidationError`, `uuid.UUID`, `ipaddress.ip_address`, `re.compile`).

Use explicit conditionals—not `try/except`—for local values, because built-in exceptions can fire anywhere in the call stack and silently mask bugs (**by-catch**):

| Avoid catching | Prefer |
|---|---|
| `KeyError` on `d[k]` | `if k in d:` / `d.get(k)` / `d.setdefault(...)` |
| `AttributeError` on `x.y` | `if hasattr(x, "y"):` or type/`Protocol` check |
| `IndexError` on `seq[i]` | `if i < len(seq):` |
| `TypeError` as type switch | `isinstance(...)` |
| `ValueError` on *internal* data | Fix upstream bug instead of returning a fallback |

## Audit Checklist (Per Block)

1. **Right mechanism?** Does the call interact with external state or parse untrusted input, or is it masking a local/upstream bug?
2. **Minimal `try` scope?** Move setup code *above* `try` and post-processing into `else:` (or after the block). Split unrelated risky operations into separate `try/except` blocks.
   ```python
   # Good: only external I/O inside try; processing in else
   query = prepare_query(params)
   try:
       rows = db.connect(host).execute(query)
   except ConnectionError:
       result = default_result()
   else:
       result = process_rows(rows)
   ```
3. **Specific `except`?**
   - Never bare `except:` (catches `SystemExit`, `KeyboardInterrupt`, `GeneratorExit`).
   - `except Exception:` is valid **only** at top-level boundaries (CLI main, request handlers, worker loops, plugin loaders) that log and isolate failures—preserve those.
   - Justify every exception in a tuple against a specific line inside `try`.
4. **Honest handler?** Check `pass` (silent swallow), fallback returns (can callers tell failure from data?), logging (enough context?), re-raises (preserve chain with `raise NewError(...) from e`), and retries (bounded attempts + backoff + retryable error only).
5. **Nested `try/except`?** Often indicates an overly wide outer block—flatten if possible.

## Workflow & Rules

1. Grep `try:` in scope; read full surrounding context **and trace callees** before proposing changes.
2. Present per-file summaries explaining each tightening and **explicitly flag catches that may be hiding an existing bug** (narrowing them changes behavior and may surface latent errors). Ask before changing ambiguous catches.
3. Apply approved edits and run tests + type checker to verify control-flow changes.
